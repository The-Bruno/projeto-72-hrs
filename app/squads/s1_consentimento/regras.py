"""Squad 1 · Preferências de ofertas (602), crédito no Pix (603) e autorizações externas."""
from uuid import uuid4
from app.database import one, many, stamp
from app.nucleo import relogio
from app.nucleo.comum import authorization_hash, five_years_later, hours_later, require

EXTERNAL_TERMS = {
    'CAIXA_FGTS': {
        'entidade': 'Caixa',
        'titulo': 'Consulta de Saldo FGTS (Caixa)',
        'versao_termo': 'TERMO_CAIXA_FGTS_V1',
        'finalidade': 'Autorizo o Banestes a consultar meu saldo disponível do FGTS e adesão ao Saque-Aniversário junto à Caixa para avaliar elegibilidade ao Saque FGTS.',
    },
    'RECEITA_IRPF': {
        'entidade': 'Receita Federal',
        'titulo': 'Consulta de Restituição IRPF (Receita Federal)',
        'versao_termo': 'TERMO_RECEITA_IRPF_V1',
        'finalidade': 'Autorizo o Banestes a consultar a situação e o valor da minha restituição de Imposto de Renda junto à Receita Federal para avaliar elegibilidade à Antecipação de Crédito.',
    },
    'OPEN_FINANCE': {
        'entidade': 'Bacen',
        'titulo': 'Compartilhamento Open Finance',
        'versao_termo': 'TERMO_OPEN_FINANCE_V1',
        'finalidade': 'Autorizo o Banestes a consultar minhas obrigações financeiras via Open Finance para composição do Painel de Dívidas.',
    },
    'SCR': {
        'entidade': 'Bacen',
        'titulo': 'Consulta ao SCR (Banco Central)',
        'versao_termo': 'TERMO_SCR_BACEN_V1',
        'finalidade': 'Autorizo o Banestes a consultar minha carteira de crédito no Sistema de Informações de Crédito (SCR) do Banco Central.',
    },
}

OFFER_CATALOG = (
    ('CONSIGNADO', 'Consignado', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Empréstimo Consignado (Res. BCB nº 602).'),
    ('EMPRESTIMO_CLT', 'Empréstimo CLT', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Empréstimo CLT (Res. BCB nº 602).'),
    ('CREDITO_PESSOAL', 'Crédito Pessoal', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Crédito Pessoal (Res. BCB nº 602).'),
    ('ANTECIPACAO_CREDITO', 'Antecipação de Crédito', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Antecipação de Crédito (13º / IR) (Res. BCB nº 602).'),
    ('CREDITO_IMOBILIARIO', 'Crédito Imobiliário', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Crédito Imobiliário (Res. BCB nº 602).'),
    ('FINANCIAMENTO_VEICULOS_BENS', 'Financiamento de Veículos/Bens', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Financiamento de Veículos/Bens (Res. BCB nº 602).'),
    ('SAQUE_FGTS', 'Saque FGTS', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Saque FGTS (Res. BCB nº 602).'),
    ('CREDITO_NO_PIX', 'Ofertas de crédito no Pix (Cartão de crédito)', 'BCB_603', 'TERMO_OFERTAS_603_PIX_V1', 'Manifestação específica e individual sobre ofertas de crédito na iniciação do Pix (Res. BCB nº 603).'),
)

OFFER_BY_CODE = {
    code: {'tipo_oferta': code, 'nome': name, 'norma_referencia': norm, 'versao_termo': term, 'finalidade': purpose}
    for code, name, norm, term, purpose in OFFER_CATALOG
}


class Consentimento:
    def has_active_authorization(self,db,client,servico):
        latest=one(db,'SELECT acao FROM autorizacoes_servicos_externos WHERE id_cliente=? AND servico_externo=? ORDER BY id_autorizacao DESC LIMIT 1',(client,servico))
        return bool(latest and latest['acao']=='CONCEDIDA')

    def _offer_consent_state(self,db,client):
        rows=many(db,'SELECT * FROM consentimentos_ofertas WHERE id_cliente=? ORDER BY id_consentimento DESC',(client,))
        latest={}
        for row in rows:
            if row['tipo_oferta'] not in latest:
                latest[row['tipo_oferta']]=row
        return rows,latest

    def has_offer_authorization(self,db,client,tipo_oferta):
        latest=one(db,'SELECT acao FROM consentimentos_ofertas WHERE id_cliente=? AND tipo_oferta=? ORDER BY id_consentimento DESC LIMIT 1',(client,tipo_oferta))
        return bool(latest and latest['acao']=='AUTORIZADA')

    def pix_credit_consent_status(self,db,client):
        row=one(db,"SELECT acao,carencia_ate FROM consentimentos_ofertas WHERE id_cliente=? AND tipo_oferta='CREDITO_NO_PIX' ORDER BY id_consentimento DESC LIMIT 1",(client,))
        authorized=bool(row and row['acao']=='AUTORIZADA')
        carencia_ate=row['carencia_ate'] if authorized else None
        clock=self.demo_clock()
        in_grace=bool(authorized and carencia_ate and clock['agora_simulado']<carencia_ate)
        return {
            'autorizado':authorized,
            'em_carencia':in_grace,
            'liberado':bool(authorized and not in_grace),
            'carencia_ate':carencia_ate,
            'data_referencia':clock['data_referencia'],
            'agora_simulado':clock['agora_simulado'],
        }

    def offer_preferences_flags(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows,_=self._offer_consent_state(db,client)
            pix_state=self.pix_credit_consent_status(db,client)
            return {
                'preferencias_ofertas_pendentes':len(rows)==0,
                'credito_no_pix_autorizado':pix_state['autorizado'],
                'credito_no_pix_em_carencia':pix_state['em_carencia'],
                'credito_no_pix_liberado':pix_state['liberado'],
            }

    def get_offer_preferences(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows,latest=self._offer_consent_state(db,client)
            pix_state=self.pix_credit_consent_status(db,client)
        itens=[]
        for code,name,norm,term,purpose in OFFER_CATALOG:
            row=latest.get(code)
            status=row['acao'] if row else 'NAO_CONFIGURADA'
            itens.append({
                'tipo_oferta':code,'nome':name,'norma_referencia':norm,'versao_termo':term,'finalidade':purpose,
                'status_atual':status,'autorizada':status=='AUTORIZADA',
                'atualizado_em':row['ocorrido_em'] if row else None,
                'carencia_ate':row['carencia_ate'] if row and status=='AUTORIZADA' else None,
                'em_carencia':pix_state['em_carencia'] if code=='CREDITO_NO_PIX' else False,
                'evidencia_id':row['evidencia_id'] if row else None,
            })
        historico=[{**row,'nome':OFFER_BY_CODE.get(row['tipo_oferta'],{'nome':row['tipo_oferta'].replace('_',' ').title()})['nome']} for row in rows]
        return {
            'data_referencia':pix_state['data_referencia'],
            'vigencia_resolucoes':{'bcb_602':'2027-03-31','bcb_603':'2027-07-01','em_vigor':True},
            'pendente_configuracao_inicial':len(rows)==0,
            'credito_no_pix_autorizado':pix_state['autorizado'],
            'credito_no_pix_em_carencia':pix_state['em_carencia'],
            'credito_no_pix_liberado':pix_state['liberado'],
            'carencia_ate':pix_state['carencia_ate'],
            'caminho_alteracao':'Menu → Preferências de Ofertas',
            'itens':itens,
            'historico':historico,
        }

    def record_offer_preferences(self,client,escolhas,correlation_id,ip_origem,user_agent):
        ip=(ip_origem or '127.0.0.1')[:64];ua=(user_agent or 'desconhecido')[:180]
        canal='APP_BANESTES';metodo='SESSAO_APP_DEMO'
        recorded=[]
        with self.db.transaction() as db:
            self.client(db,client)
            _,latest=self._offer_consent_state(db,client)
            for item in escolhas:
                code=item.tipo_oferta;meta=OFFER_BY_CODE.get(code)
                require(meta,422,'TIPO_OFERTA_INVALIDO','Modalidade de oferta inválida.')
                prev=latest.get(code)
                prev_action=prev['acao'] if prev else None
                if prev_action is None:
                    acao='AUTORIZADA' if item.autorizada else 'RECUSADA'
                elif prev_action=='AUTORIZADA' and not item.autorizada:
                    acao='REVOGADA'
                elif prev_action!='AUTORIZADA' and item.autorizada:
                    acao='AUTORIZADA'
                else:
                    continue
                evidencia_id=str(uuid4());ocorrido_em=stamp();registrado_em=relogio.agora_real();retencao_ate=five_years_later(ocorrido_em)
                carencia_ate=hours_later(ocorrido_em,self.regra(db,'CARENCIA_PIX')) if code=='CREDITO_NO_PIX' and acao=='AUTORIZADA' else None
                digest=authorization_hash({
                    'evidencia_id':evidencia_id,'correlation_id':correlation_id,'id_cliente':client,
                    'tipo_oferta':code,'norma_referencia':meta['norma_referencia'],'acao':acao,
                    'carencia_ate':carencia_ate,'versao_termo':meta['versao_termo'],'finalidade':meta['finalidade'],
                    'canal':canal,'metodo_autenticacao':metodo,'ip_origem':ip,'user_agent':ua,
                    'ocorrido_em':ocorrido_em,'registrado_em':registrado_em,'retencao_ate':retencao_ate,
                })
                cursor=db.execute(
                    """INSERT INTO consentimentos_ofertas
                       (evidencia_id,correlation_id,id_cliente,tipo_oferta,norma_referencia,acao,carencia_ate,versao_termo,finalidade,canal,metodo_autenticacao,ip_origem,user_agent,ocorrido_em,registrado_em,retencao_ate,hash_sha256)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (evidencia_id,correlation_id,client,code,meta['norma_referencia'],acao,carencia_ate,meta['versao_termo'],meta['finalidade'],canal,metodo,ip,ua,ocorrido_em,registrado_em,retencao_ate,digest),
                )
                saved=one(db,'SELECT * FROM consentimentos_ofertas WHERE id_consentimento=?',(cursor.lastrowid,))
                recorded.append({**saved,'nome':meta['nome']})
        state_data=self.get_offer_preferences(client)
        state_data['eventos_registrados']=recorded
        return state_data

    def require_external_authorization(self,client,servico):
        term=EXTERNAL_TERMS.get(servico)
        require(term,422,'SERVICO_EXTERNO_INVALIDO','Serviço externo inválido.')
        with self.db.connect() as db:
            self.client(db,client)
            require(self.has_active_authorization(db,client,servico),403,'AUTORIZACAO_EXTERNA_NECESSARIA',f"É necessária sua autorização prévia para consultar {term['titulo']}.")

    def list_external_authorizations(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows=many(db,'SELECT * FROM autorizacoes_servicos_externos WHERE id_cliente=? ORDER BY id_autorizacao DESC',(client,))
        latest_by_service={}
        for row in rows:
            if row['servico_externo'] not in latest_by_service:
                latest_by_service[row['servico_externo']]=row
        ativas=[]
        for servico,row in latest_by_service.items():
            if row['acao']=='CONCEDIDA':
                term=EXTERNAL_TERMS[servico]
                ativas.append({**row,'entidade':term['entidade'],'titulo':term['titulo']})
        historico=[{**row,'entidade':EXTERNAL_TERMS[row['servico_externo']]['entidade'],'titulo':EXTERNAL_TERMS[row['servico_externo']]['titulo']} for row in rows]
        catalogo=[{'servico_externo':k,'entidade':v['entidade'],'titulo':v['titulo'],'versao_termo':v['versao_termo'],'finalidade':v['finalidade'],'ativa':k in latest_by_service and latest_by_service[k]['acao']=='CONCEDIDA'} for k,v in EXTERNAL_TERMS.items()]
        return {'ativas':ativas,'historico':historico,'catalogo':catalogo}

    def record_external_authorization(self,client,servico,acao,correlation_id,ip_origem,user_agent):
        term=EXTERNAL_TERMS.get(servico)
        require(term,422,'SERVICO_EXTERNO_INVALIDO','Serviço externo inválido.')
        evidencia_id=str(uuid4());ocorrido_em=stamp();registrado_em=relogio.agora_real();retencao_ate=five_years_later(ocorrido_em)
        ip=(ip_origem or '127.0.0.1')[:64];ua=(user_agent or 'desconhecido')[:180]
        canal='APP_BANESTES';metodo='SESSAO_APP_DEMO'
        digest=authorization_hash({
            'evidencia_id':evidencia_id,'correlation_id':correlation_id,'id_cliente':client,
            'servico_externo':servico,'acao':acao,'versao_termo':term['versao_termo'],
            'finalidade':term['finalidade'],'canal':canal,'metodo_autenticacao':metodo,
            'ip_origem':ip,'user_agent':ua,'ocorrido_em':ocorrido_em,'registrado_em':registrado_em,'retencao_ate':retencao_ate,
        })
        with self.db.transaction() as db:
            self.client(db,client)
            active=self.has_active_authorization(db,client,servico)
            if acao=='CONCEDIDA':
                require(not active,409,'AUTORIZACAO_JA_ATIVA','Este serviço externo já está autorizado para o cliente.')
            else:
                require(active,409,'AUTORIZACAO_INATIVA','Não há autorização ativa deste serviço para revogar.')
            cursor=db.execute(
                """INSERT INTO autorizacoes_servicos_externos
                   (evidencia_id,correlation_id,id_cliente,servico_externo,acao,versao_termo,finalidade,canal,metodo_autenticacao,ip_origem,user_agent,ocorrido_em,registrado_em,retencao_ate,hash_sha256)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (evidencia_id,correlation_id,client,servico,acao,term['versao_termo'],term['finalidade'],canal,metodo,ip,ua,ocorrido_em,registrado_em,retencao_ate,digest),
            )
            saved=one(db,'SELECT * FROM autorizacoes_servicos_externos WHERE id_autorizacao=?',(cursor.lastrowid,))
        return {**saved,'entidade':term['entidade'],'titulo':term['titulo']}
