"""Squad 3 · Painel de Dívidas, evolução e simulador (601)."""
import json
from uuid import uuid4
from app.database import one, many, stamp
from app.models import cents, reais, MAX_MONEY
from app.nucleo import relogio
from app.nucleo.calculos import FGTS_ANOS_MAX, FONTE_PAGAMENTO, bps, cronograma, inteiro, parcela_na_renda, parcela_price, pct, taxa_mensal
from app.nucleo.comum import authorization_hash, dto, five_years_later, require
from app.nucleo.dividas import contrato_de_origem, dividas_core

FONTES_EXTERNAS = {'OPEN_FINANCE': 'OPEN_FINANCE', 'SCR': 'SCR_BACEN'}


class Painel:
    def external_open_finance(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows=many(db,'SELECT * FROM obrigacoes_open_finance WHERE id_cliente=? AND ativo=1 ORDER BY id_obrigacao_of',(client,))
            return {'fonte':'OPEN_FINANCE','criterio_apuracao':'OPEN_FINANCE_DATA_APRESENTACAO','data_posicao':relogio.hoje().isoformat(),'itens':[{**dto(r),'dias_atraso':relogio.dias_desde(r['vencido_desde'])} for r in rows]}

    def external_scr(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows=many(db,'SELECT * FROM carteira_scr WHERE id_cliente=? AND ativo=1 ORDER BY id_registro_scr',(client,))
            # O atraso é contado desde `vencido_desde`; o número gravado só vale quando essa data não existe.
            return {'fonte':'SCR_BACEN','criterio_apuracao':'ULTIMO_DIA_MES_ANTERIOR','data_base':relogio.fim_do_mes_anterior(relogio.hoje()).isoformat(),'itens':[{**dto(r),'dias_atraso':relogio.dias_desde(r['vencido_desde']) if r['vencido_desde'] else r['dias_atraso']} for r in rows]}

    def painel_dividas_sources_status(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            return {
                'open_finance_autorizado':self.has_active_authorization(db,client,'OPEN_FINANCE'),
                'scr_autorizado':self.has_active_authorization(db,client,'SCR'),
            }

    def _painel_signature(self,db,client,fontes):
        """Muda quando muda o dia, uma autorização ou uma dívida no banco. Assim nenhum cálculo velho é reaproveitado."""
        return authorization_hash({'dia':relogio.hoje().isoformat(),'fontes':sorted(fontes),'dividas':dividas_core(db,client,relogio.hoje())})

    def _latest_painel(self,db,client):
        return one(db,'SELECT * FROM semantic_painel_dividas WHERE id_cliente=? ORDER BY id_semantic DESC LIMIT 1',(client,))

    def has_painel_gold_snapshot(self,client):
        """Só vale o cálculo feito hoje, com as fontes autorizadas agora e com as dívidas atuais."""
        with self.db.connect() as db:
            self.client(db,client)
            latest=self._latest_painel(db,client)
            fontes=['CORE_BANESTES']+[f for servico,f in FONTES_EXTERNAS.items() if self.has_active_authorization(db,client,servico)]
            return bool(latest and latest['assinatura_fontes']==self._painel_signature(db,client,fontes))

    def _record_painel_evidence(self,db,client,correlation_id,consumidor,acao,resumo,alertas):
        evidencia_id=str(uuid4());ocorrido_em=stamp();registrado_em=relogio.agora_real();retencao_ate=five_years_later(ocorrido_em)
        resumo_json=json.dumps(resumo,sort_keys=True,ensure_ascii=False,separators=(',',':'))
        alertas_json=json.dumps(alertas,sort_keys=True,ensure_ascii=False,separators=(',',':'))
        digest=authorization_hash({
            'evidencia_id':evidencia_id,'correlation_id':correlation_id,'id_cliente':client,
            'consumidor':consumidor,'acao':acao,'resumo_json':resumo_json,
            'alertas_json':alertas_json,'ocorrido_em':ocorrido_em,'registrado_em':registrado_em,'retencao_ate':retencao_ate,
        })
        db.execute(
            """INSERT INTO evidencias_painel_dividas
               (evidencia_id,correlation_id,id_cliente,consumidor,acao,resumo_json,alertas_json,ocorrido_em,registrado_em,retencao_ate,hash_sha256)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (evidencia_id,correlation_id,client,consumidor,acao,resumo_json,alertas_json,ocorrido_em,registrado_em,retencao_ate,digest),
        )
        return {'evidencia_id':evidencia_id,'correlation_id':correlation_id,'ocorrido_em':ocorrido_em,'retencao_ate':retencao_ate,'politica_retencao':'BCB_5_ANOS_IMUTAVEL','hash_sha256':digest}

    def build_painel_dividas(self,client,correlation_id,consumidor='APP_PF_BANESTES',open_finance_payload=None,scr_payload=None,modalidade=None,instituicao=None):
        with self.db.transaction() as db:
            self.client(db,client)
            prof=one(db,'SELECT * FROM dados_profissionais WHERE id_cliente=?',(client,))
            salario_cents=prof['salario_mensal'] if prof else 0
            # 1. Core Banestes (dívidas internas ativas)
            core_items=dividas_core(db,client,relogio.hoje())
            # 2. Camada Bronze (ingestão bruta intacta das fontes acionadas)
            bronze_entries=[('CORE_BANESTES',{'fonte':'CORE_BANESTES','itens':[{**c,'saldo_devedor_nominal':reais(c['saldo_devedor_nominal']),'valor_vincendo':reais(c['valor_vincendo']),'valor_vencido':reais(c['valor_vencido']),'parcela_mensal':reais(c['parcela_mensal'])} for c in core_items]},len(core_items))]
            if open_finance_payload is not None:
                bronze_entries.append(('OPEN_FINANCE',open_finance_payload,len(open_finance_payload.get('itens',[]))))
            if scr_payload is not None:
                bronze_entries.append(('SCR_BACEN',scr_payload,len(scr_payload.get('itens',[]))))
            for fonte,payload_obj,qty in bronze_entries:
                db.execute(
                    'INSERT INTO datalake_bronze_raw(correlation_id,id_cliente,fonte,payload_json,quantidade_registros,ingerido_em) VALUES(?,?,?,?,?,?)',
                    (correlation_id,client,fonte,json.dumps(payload_obj,ensure_ascii=False,separators=(',',':')),qty,stamp()),
                )
            bronze_total=sum(qty for _,_,qty in bronze_entries)
            # 3. Camada Silver (normalização + deduplicação por chave_contrato_canonica priorizando Open Finance)
            merged={}
            duplicatas_removidas=0
            for item in core_items:
                merged[item['chave_contrato_canonica']]={**item,'origem_principal':'CORE_BANESTES','fontes':['CORE_BANESTES'],'duplicata_removida':0}
            for item in (open_finance_payload or {}).get('itens',[]):
                key=item['chave_contrato_canonica']
                merged[key]={
                    'chave_contrato_canonica':key,'instituicao':item['instituicao'],'tipo_obrigacao':item['tipo_obrigacao'],
                    'codigo_modalidade':item['codigo_modalidade'],'origem_principal':'OPEN_FINANCE','fontes':['OPEN_FINANCE'],
                    'duplicata_removida':0,'criterio_apuracao':'OPEN_FINANCE_DATA_APRESENTACAO',
                    'data_base':item['data_posicao'],'saldo_devedor_nominal':cents(item['saldo_devedor_nominal']),
                    'valor_vincendo':cents(item['valor_vincendo']),'valor_vencido':cents(item['valor_vencido']),
                    'dias_atraso':int(item.get('dias_atraso',0)),'parcela_mensal':cents(item['parcela_mensal']),'parcelas_vincendas':item['parcelas_vincendas'],
                }
            for item in (scr_payload or {}).get('itens',[]):
                key=item['chave_contrato_canonica']
                if key in merged:
                    duplicatas_removidas+=1
                    merged[key]['duplicata_removida']=1
                    if 'SCR_BACEN' not in merged[key]['fontes']:merged[key]['fontes'].append('SCR_BACEN')
                    merged[key]['dias_atraso']=max(merged[key]['dias_atraso'],int(item.get('dias_atraso',0)))
                else:
                    merged[key]={
                        'chave_contrato_canonica':key,'instituicao':item['instituicao'],'tipo_obrigacao':item['tipo_obrigacao'],
                        'codigo_modalidade':item['codigo_modalidade'],'origem_principal':'SCR_BACEN','fontes':['SCR_BACEN'],
                        'duplicata_removida':0,'criterio_apuracao':'ULTIMO_DIA_MES_ANTERIOR',
                        'data_base':item['data_base'],'saldo_devedor_nominal':cents(item['saldo_devedor_nominal']),
                        'valor_vincendo':cents(item['valor_vincendo']),'valor_vencido':cents(item['valor_vencido']),
                        'dias_atraso':int(item.get('dias_atraso',0)),'parcela_mensal':cents(item['parcela_mensal']),
                        'parcelas_vincendas':item['parcelas_vincendas'],
                    }
            silver_rows=[]
            for rec in merged.values():
                fontes_txt='+'.join(rec['fontes'])
                cursor=db.execute(
                    """INSERT INTO datalake_silver_dividas
                       (correlation_id,id_cliente,chave_contrato_canonica,instituicao,tipo_obrigacao,codigo_modalidade,origem_principal,fontes_encontradas,duplicata_removida,criterio_apuracao,data_base,saldo_devedor_nominal,valor_vincendo,valor_vencido,dias_atraso,parcela_mensal,parcelas_vincendas,processado_em)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (correlation_id,client,rec['chave_contrato_canonica'],rec['instituicao'],rec['tipo_obrigacao'],rec['codigo_modalidade'],rec['origem_principal'],fontes_txt,rec['duplicata_removida'],rec['criterio_apuracao'],rec['data_base'],rec['saldo_devedor_nominal'],rec['valor_vincendo'],rec['valor_vencido'],rec['dias_atraso'],rec['parcela_mensal'],rec['parcelas_vincendas'],stamp()),
                )
                silver_rows.append(one(db,'SELECT * FROM datalake_silver_dividas WHERE id_silver=?',(cursor.lastrowid,)))
            # 4. Camada Gold / Semântica
            divida_total=sum(r['saldo_devedor_nominal'] for r in silver_rows)
            total_vincendo=sum(r['valor_vincendo'] for r in silver_rows)
            total_vencido=sum(r['valor_vencido'] for r in silver_rows)
            parcela_total=sum(r['parcela_mensal'] for r in silver_rows)
            maior_atraso=max((r['dias_atraso'] for r in silver_rows),default=0)
            comprometimento_bps=bps(parcela_total,salario_cents)
            limite_alerta=self.regra(db,'ALERTA_COMPROMETIMENTO');minimo=self.regra(db,'MINIMO_EXISTENCIAL')
            capacidade_residual=salario_cents-parcela_total
            alerta_40=1 if comprometimento_bps>=limite_alerta else 0
            possui_atraso=1 if (total_vencido>0 or maior_atraso>0) else 0
            # Nível de risco do Painel. Não é o "cliente vulnerável" da 602, que o Squad 2 avalia pelos 4 critérios.
            if comprometimento_bps>3500 or (salario_cents>0 and capacidade_residual<minimo) or maior_atraso>30:
                flag_vuln='ALTA'
            elif comprometimento_bps>3000 or possui_atraso:
                flag_vuln='MODERADA'
            else:
                flag_vuln='BAIXA'
            fontes_consultadas=[f for f,_,_ in bronze_entries]
            cursor=db.execute(
                """INSERT INTO semantic_painel_dividas
                   (correlation_id,id_cliente,consumidor,fontes_consultadas,salario_mensal,divida_total_consolidada,total_vincendo,total_vencido,parcela_mensal_consolidada,comprometimento_renda_bps,capacidade_mensal_residual,alerta_40_pct,possui_atraso,maior_atraso_dias,flag_vulnerabilidade,duplicatas_removidas,assinatura_fontes,calculado_em)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (correlation_id,client,consumidor,','.join(fontes_consultadas),salario_cents,divida_total,total_vincendo,total_vencido,parcela_total,comprometimento_bps,capacidade_residual,alerta_40,possui_atraso,maior_atraso,flag_vuln,duplicatas_removidas,self._painel_signature(db,client,fontes_consultadas),stamp()),
            )
            gold=one(db,'SELECT * FROM semantic_painel_dividas WHERE id_semantic=?',(cursor.lastrowid,))
            alertas=[]
            if alerta_40:
                alertas.append({'codigo':'COMPROMETIMENTO_40_PCT','artigo':'Res. BCB 601, Art. 7º, IV','severidade':'ALTA','mensagem':f"Comprometimento da capacidade mensal ({pct(comprometimento_bps)}%) atingiu ou superou 40%."})
            if possui_atraso:
                alertas.append({'codigo':'OBRIGACOES_VENCIDAS','artigo':'Res. BCB 601, Art. 7º, III','severidade':'ALTA' if maior_atraso>30 else 'MODERADA','mensagem':f"Existem valores vencidos em aberto (R$ {reais(total_vencido)}; maior atraso {maior_atraso} dias)."})
            if flag_vuln=='ALTA':
                alertas.append({'codigo':'ENDIVIDAMENTO_DESPROPORCIONAL','artigo':'Res. BCB 601, Art. 7º, II e III','severidade':'ALTA','mensagem':'Indício de endividamento elevado; novas ofertas/contratações sujeitas a proteção contra superendividamento.'})
            resumo_gold={
                'salario_mensal':reais(gold['salario_mensal']),
                'divida_total_consolidada':reais(gold['divida_total_consolidada']),
                'total_vincendo':reais(gold['total_vincendo']),
                'total_vencido':reais(gold['total_vencido']),
                'parcela_mensal_consolidada':reais(gold['parcela_mensal_consolidada']),
                'comprometimento_renda_pct':pct(gold['comprometimento_renda_bps']),
                'capacidade_mensal_residual':reais(gold['capacidade_mensal_residual']),
                'alerta_40_pct':bool(gold['alerta_40_pct']),
                'possui_atraso':bool(gold['possui_atraso']),
                'maior_atraso_dias':gold['maior_atraso_dias'],
                'flag_vulnerabilidade':gold['flag_vulnerabilidade'],
            }
            auditoria=self._record_painel_evidence(db,client,correlation_id,consumidor,'CONSULTA_PAINEL',resumo_gold,alertas)
        all_obrigacoes=[dto(r) for r in silver_rows]
        inst_filter=instituicao.strip().upper() if instituicao else None
        mod_filter=modalidade.strip().upper() if modalidade else None
        filtered=[o for o in all_obrigacoes if (not inst_filter or o['instituicao'].upper()==inst_filter) and (not mod_filter or o['codigo_modalidade'].upper()==mod_filter or o['tipo_obrigacao'].upper()==mod_filter)]
        return {
            'consumidor':consumidor,
            'fontes':{
                'core_banestes':True,
                'open_finance_autorizado':open_finance_payload is not None,
                'scr_autorizado':scr_payload is not None,
                'consultadas':fontes_consultadas,
            },
            'resumo_gold':resumo_gold,
            'alertas_risco':alertas,
            'obrigacoes':filtered,
            'filtros_disponiveis':{
                'instituicoes':sorted({o['instituicao'] for o in all_obrigacoes}),
                'modalidades':sorted({o['codigo_modalidade'] for o in all_obrigacoes}),
            },
            'arquitetura_dados':{
                'camada_bronze':'datalake_bronze_raw',
                'bronze_registros_ingeridos':bronze_total,
                'camada_silver':'datalake_silver_dividas',
                'silver_contratos_unicos':len(all_obrigacoes),
                'duplicatas_removidas':duplicatas_removidas,
                'camada_gold':'semantic_painel_dividas',
            },
            'auditoria':auditoria,
        }

    def _painel_atual(self,client,correlation_id,consumidor,open_finance_payload,scr_payload):
        if not self.has_painel_gold_snapshot(client):
            self.build_painel_dividas(client,correlation_id,consumidor,open_finance_payload,scr_payload)
        with self.db.connect() as db:return self._latest_painel(db,client)

    def painel_dividas_evolucao(self,client,correlation_id,consumidor='APP_PF_BANESTES',open_finance_payload=None,scr_payload=None):
        latest=self._painel_atual(client,correlation_id,consumidor,open_finance_payload,scr_payload)
        salario=latest['salario_mensal'];fontes=latest['fontes_consultadas'].split(',')
        meses=[]
        with self.db.connect() as db:
            limite_alerta=self.regra(db,'ALERTA_COMPROMETIMENTO')
            dias=[];dia=relogio.hoje()
            for _ in range(5):
                dia=relogio.fim_do_mes_anterior(dia);dias.insert(0,dia)
            for dia in dias:
                # Mês fechado: valores gravados em posicoes_divida, só das fontes que o cliente autoriza hoje.
                por_contrato={}
                for linha in many(db,'SELECT * FROM posicoes_divida WHERE id_cliente=? AND data_base=? ORDER BY fonte',(client,dia.isoformat())):
                    if linha['fonte'] in fontes:por_contrato.setdefault(linha['chave_contrato_canonica'],linha)
                parcela=sum(l['parcela_mensal'] for l in por_contrato.values())
                meses.append({
                    'competencia':dia.isoformat()[:7],
                    'divida_total':reais(sum(l['saldo_devedor_nominal'] for l in por_contrato.values())),
                    'parcela_mensal':reais(parcela),
                    'comprometimento_pct':pct(bps(parcela,salario)),
                })
        meses.append({
            'competencia':relogio.hoje().isoformat()[:7],
            'divida_total':reais(latest['divida_total_consolidada']),
            'parcela_mensal':reais(latest['parcela_mensal_consolidada']),
            'comprometimento_pct':pct(latest['comprometimento_renda_bps']),
        })
        with self.db.transaction() as db:
            auditoria=self._record_painel_evidence(db,client,correlation_id,consumidor,'EVOLUCAO_PAINEL',{'competencias':len(meses),'ultimo_comprometimento_pct':meses[-1]['comprometimento_pct']},[])
        return {
            'consumidor':consumidor,
            'limite_alerta_pct':pct(limite_alerta),
            'meses':meses,
            'auditoria':auditoria,
        }

    def simulate_painel_dividas(self,client,body,correlation_id,open_finance_payload=None,scr_payload=None):
        valor_cents=cents(body.valor_solicitado)
        require(0<valor_cents<=MAX_MONEY,422,'VALOR_INVALIDO','Informe um valor positivo dentro do limite permitido.')
        n=body.quantidade_parcelas
        codigo=body.codigo_modalidade
        require(codigo!='SAQUE_FGTS' or n<=FGTS_ANOS_MAX,422,'PRAZO_INVALIDO',f'No Saque FGTS o prazo é em anos: informe de 1 a {FGTS_ANOS_MAX}.')
        latest=self._painel_atual(client,correlation_id,body.consumidor,open_finance_payload,scr_payload)
        with self.db.connect() as db:
            prof=one(db,'SELECT * FROM dados_profissionais WHERE id_cliente=?',(client,))
            mod=one(db,'SELECT * FROM modalidades_emprestimo WHERE codigo=?',(codigo,))
            savings_row=one(db,"SELECT COALESCE(SUM(c.saldo_atual),0) AS total FROM contas c JOIN tipos_contas t USING(id_tipo_conta) WHERE c.id_cliente=? AND c.status_conta='ATIVA' AND t.codigo='POUPANCA'",(client,))
            limite_alerta=self.regra(db,'ALERTA_COMPROMETIMENTO');minimo=self.regra(db,'MINIMO_EXISTENCIAL')
            origem=contrato_de_origem(db,client,body.id_contrato_origem) if body.id_contrato_origem else None
        parcela_trocada=parcela_na_renda(origem['valor_parcela'],origem['periodicidade'],origem['fonte_pagamento']) if origem else 0
        vinculo=prof['tipo_vinculo'] if prof else None
        poupanca_total=savings_row['total'] if savings_row else 0
        rate=taxa_mensal(codigo,vinculo)
        # Mesmo cálculo da contratação: FGTS tem parcela anual; as demais, parcela fixa mensal.
        parcelas=cronograma(codigo,valor_cents,rate,n)
        total_pagar=sum(p['valor_total'] for p in parcelas)
        total_juros=total_pagar-valor_cents
        pmt_cents=parcelas[0]['valor_total'] if codigo=='SAQUE_FGTS' else parcela_price(valor_cents,rate,n)
        cet_anual=pct(inteiro(((1+rate)**12-1)*10000))
        salario=latest['salario_mensal']
        parcela_atual=latest['parcela_mensal_consolidada']
        fonte_pagamento=FONTE_PAGAMENTO.get(codigo,'RENDA')
        impacto_mensal=parcela_na_renda(pmt_cents,fonte=fonte_pagamento)
        parcela_proj=parcela_atual-parcela_trocada+impacto_mensal
        peso_nova_bps=bps(impacto_mensal,salario)
        comp_atual_bps=latest['comprometimento_renda_bps']
        comp_proj_bps=bps(parcela_proj,salario)
        capacidade_residual=salario-parcela_proj
        alerta_40=comp_proj_bps>=limite_alerta
        max_40=max(0,salario*(limite_alerta-1)//10000-parcela_atual) if salario>0 else 0
        max_min_ex=max(0,salario-minimo-parcela_atual) if salario>0 else 0
        parcela_max_segura=min(max_40,max_min_ex)
        fontes=latest['fontes_consultadas'].split(',')
        faltam=[servico for servico,f in FONTES_EXTERNAS.items() if f not in fontes]

        alertas=[]
        if body.codigo_modalidade=='EMPRESTIMO_CLT' and vinculo not in ('CLT_PRIVADO','CLT_PUBLICO'):
            alertas.append({'codigo':'SUITABILITY','artigo':'Res. BCB 601, Art. 7º, I','severidade':'MODERADA','mensagem':'Modalidade Empréstimo CLT inadequada ao seu vínculo profissional atual.'})
        elif body.codigo_modalidade=='CONSIGNADO' and vinculo not in ('CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS'):
            alertas.append({'codigo':'SUITABILITY','artigo':'Res. BCB 601, Art. 7º, I','severidade':'MODERADA','mensagem':'Modalidade Consignado inadequada ao seu vínculo profissional atual.'})
        elif body.codigo_modalidade=='CREDITO_PESSOAL' and poupanca_total>=1_000_000:
            alertas.append({'codigo':'SUITABILITY','artigo':'Res. BCB 601, Art. 7º, I','severidade':'MODERADA','mensagem':'Você possui reserva em poupança relevante; o Crédito Pessoal tem juros mais altos que alternativas com garantia ou uso parcial da reserva.'})
        if salario>0 and capacidade_residual<minimo:
            alertas.append({'codigo':'AFFORDABILITY','artigo':'Res. BCB 601, Art. 7º, II','severidade':'ALTA','mensagem':f'A renda mensal livre após parcelas (R$ {reais(capacidade_residual)}) fica abaixo do mínimo existencial de R$ {reais(minimo)}.'})
        if latest['possui_atraso'] or latest['flag_vulnerabilidade']=='ALTA':
            alertas.append({'codigo':'ENDIVIDAMENTO_DESPROPORCIONAL','artigo':'Res. BCB 601, Art. 7º, III','severidade':'ALTA','mensagem':'Há indícios de endividamento elevado ou parcelas em atraso na consolidação atual.'})
        if alerta_40:
            alertas.append({'codigo':'COMPROMETIMENTO_40_PCT','artigo':'Res. BCB 601, Art. 7º, IV','severidade':'ALTA','mensagem':f"O comprometimento mensal projetado ({pct(comp_proj_bps)}%) atinge ou supera o alerta de 40%."})

        if alerta_40 or (salario>0 and capacidade_residual<minimo) or latest['flag_vulnerabilidade']=='ALTA' or latest['maior_atraso_dias']>30:
            # A 601 pede alerta, não bloqueio: a contratação segue possível com a ciência do cliente.
            recomendacao='ALERTA_RISCO'
        elif alertas:
            recomendacao='ALERTA_SUITABILITY'
        else:
            recomendacao='APROVAVEL'

        evolucao_futura=[]
        for idx in range(1,7):
            mes=relogio.somar_meses(relogio.hoje().replace(day=1),idx)
            fim=relogio.fim_do_mes(mes).isoformat()
            div_sem=max(0,latest['divida_total_consolidada']-parcela_atual*idx)
            div_com=max(0,div_sem-(valor_cents if origem else 0))+sum(p['valor_total'] for p in parcelas if p['data_vencimento']>fim)
            parc_m=parcela_atual-parcela_trocada+(impacto_mensal if idx<=n else 0)
            evolucao_futura.append({
                'competencia':mes.isoformat()[:7],
                'divida_sem_operacao':reais(div_sem),
                'divida_com_operacao':reais(div_com),
                'comprometimento_sem_operacao_pct':pct(comp_atual_bps),
                'comprometimento_com_operacao_pct':pct(bps(parc_m,salario)),
            })

        resumo={
            'codigo_modalidade':body.codigo_modalidade,
            'nome_modalidade':mod['nome'] if mod else body.codigo_modalidade,
            'condicao_diferenciada':vinculo=='CLT_PUBLICO' and body.codigo_modalidade in ('CONSIGNADO','EMPRESTIMO_CLT'),
            'valor_solicitado':reais(valor_cents),
            'quantidade_parcelas':n,
            'id_contrato_origem':body.id_contrato_origem,
            'taxa_juros_mensal':format(rate,'.4f'),
            'cet_anual_estimado_pct':cet_anual,
            'valor_parcela':reais(pmt_cents),
            'total_juros':reais(total_juros),
            'valor_total_pagar':reais(total_pagar),
            'desconto_direto_fgts':body.codigo_modalidade=='SAQUE_FGTS',
            'fonte_pagamento':fonte_pagamento,
            'painel_parcial':bool(faltam),
            'fontes_nao_autorizadas':faltam,
            'percentual_nova_parcela_pct':pct(peso_nova_bps),
            'comprometimento_atual_pct':pct(comp_atual_bps),
            'comprometimento_projetado_pct':pct(comp_proj_bps),
            'capacidade_mensal_residual':reais(capacidade_residual),
            'parcela_maxima_segura':reais(parcela_max_segura),
            'alerta_40_pct_projetado':alerta_40,
            'recomendacao':recomendacao,
        }
        with self.db.transaction() as db:
            auditoria=self._record_painel_evidence(db,client,correlation_id,body.consumidor,'SIMULACAO_CREDITO',resumo,alertas)
        return {
            'id_simulacao':auditoria['evidencia_id'],
            'consumidor':body.consumidor,
            'simulacao':resumo,
            'alertas_risco':alertas,
            'limite_alerta_pct':pct(limite_alerta),
            'evolucao_futura':evolucao_futura,
            'ciencia_formal_obrigatoria':True,
            'auditoria':auditoria,
        }
