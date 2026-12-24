"""Casos de uso independentes do transporte HTTP."""
import hashlib
import json
import time
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from app.audit import evidence
from app.finance import brl, calendar_add, cents, parse_stamp, percentage, policy_metrics, schedule, stamp
from app.storage.database import PRODUCTS, canonical, insert, row, rows, uid


from app.domain import DomainError, require
from app.capabilities.painel_dividas.pipeline import PainelDividasCapability
from app.engine.decision import DecisionEngine


def no_motor():
    return dict(aplicavel=False, resultado='NAO_APLICAVEL', regras_versao=None, fit_versao=None,
                produto_versao=None, canal=None, flag_vulnerabilidade=None, fit_produto=None,
                trilha_arvore=[], prospectiva={'aplicavel': False})


def no_arch():
    return dict(aplicavel=False, capacidade=None, execucao_id=None, semantica_versao=None,
                revisao_dados=None, completude='NAO_APLICAVEL', atualizado_em=None, fontes=[],
                bronze={}, silver={}, gold={}, qualidade={})


@dataclass
class Outcome:
    data: dict
    status: int = 200
    code: str | None = None
    message: str = ''


class Context:
    def __init__(self, store, session=None, account=None, correlation=None, origin='INTERNA'):
        self.store, self.session, self.account = store, session or store.active()['sessao_id'], account
        self.correlation, self.origin = correlation or uid(), origin
        self.motor, self.arch, self.external = no_motor(), no_arch(), []
        self.started = time.perf_counter()

    def event(self, stage, state='CONCLUIDO', details=None, db=None):
        def write(connection):
            sequence = connection.execute('SELECT COALESCE(MAX(sequencia),0)+1 FROM trace_eventos WHERE correlation_id=?', (self.correlation,)).fetchone()[0]
            event = dict(evento_id=uid(), sessao_id=self.session, conta_id=self.account,
                         correlation_id=self.correlation, sequencia=sequence, etapa=stage, estado=state,
                         origem_api=self.origin, timestamp_utc=stamp(), detalhes_json=canonical(details or {}))
            insert(connection, 'trace_eventos', event)
            return sequence
        if db is not None:
            return write(db)
        with self.store.transaction() as connection:
            return write(connection)

    def finish(self, db, action, result, request=None, technical=False):
        if isinstance(result, dict):
            result = Outcome(result)
        audit = dict(registrada=False, aplicavel=False, evidencia_id=None, correlation_id=self.correlation,
                     timestamp_utc=None, retencao_ate=None, politica_retencao=None, hash_sha256=None, evidencias_relacionadas=[])
        if not technical:
            audit = evidence(db, self, action, result.status, request or {}, result.data)
        session = row(db, 'SELECT * FROM demo_sessoes WHERE sessao_id=?', (self.session,))
        mode = session['modo'] if session else self.store.mode
        response = dict(meta=dict(versao_contrato='1.0.0', correlation_id=self.correlation, sessao_id=self.session,
                                 conta_id=self.account, origem_api=self.origin, timestamp_utc=stamp(),
                                 duracao_ms=max(0, round((time.perf_counter()-self.started)*1000)), consumidor=getattr(self, 'consumer', None),
                                 modo=mode, simplificacoes=['DADOS_FICTICIOS', 'INTEGRACOES_SIMULADAS'] + (['CARENCIA_PIX_ABREVIADA'] if mode == 'DEMONSTRACAO' else [])),
                        dados=result.data, erro=({'codigo': result.code, 'mensagem': result.message, 'detalhes': {}, 'recuperavel': result.status != 500} if result.code else None),
                        auditoria=audit, motor_decisao=self.motor, arquitetura_dados=self.arch,
                        chamadas_externas=self.external,
                        trace=dict(correlation_id=self.correlation, ultimo_cursor=0,
                                   eventos_url=f'api/v1/observabilidade/eventos?correlation_id={self.correlation}'))
        if not technical:
            cursor = self.event('AUDITORIA', 'CONCLUIDO', {'evidencia_id': audit['evidencia_id']}, db) if row(db,'SELECT sessao_id FROM demo_sessoes WHERE sessao_id=?',(self.session,)) else 0
            response['trace']['ultimo_cursor'] = cursor
        return result.status, response


class Core(PainelDividasCapability, DecisionEngine):
    def __init__(self, store):
        self.store = store

    def account(self, db, ctx):
        account = row(db, 'SELECT * FROM contas WHERE sessao_id=? AND conta_id=?', (ctx.session, ctx.account))
        require(account, 404, 'RECURSO_NAO_ENCONTRADO', 'Conta fictícia não encontrada nesta sessão.')
        return account

    def summary(self, account):
        return dict(conta_id=account['conta_id'], nome_ficticio=account['nome_ficticio'],
                    iniciais=''.join(x[0] for x in account['nome_ficticio'].split()[:2]), perfil=account['perfil'],
                    agencia_mascarada='9**', conta_mascarada=account['numero_ficticio'][:2]+'****-0',
                    saldo_brl=brl(account['saldo_centavos']), reserva_brl=brl(account['reserva_centavos']),
                    renda_mensal_brl=brl(account['renda_mensal_centavos']))

    def preferences(self, db, ctx):
        saved = row(db, 'SELECT * FROM consentimentos_ofertas WHERE sessao_id=? AND conta_id=? ORDER BY versao DESC LIMIT 1', (ctx.session, ctx.account))
        result = dict(consentimento_id=None, conta_id=ctx.account, versao=0, texto_versao='OFERTAS-1',
                      modalidades={key: False for key in PRODUCTS}, ofertas_credito_pix=False,
                      pix_habilitado_em=None, pix_eficaz_em=None, criado_em=None,
                      carencia_referencia_horas=24, carencia_efetiva_horas=0 if self.store.mode == 'DEMONSTRACAO' else 24,
                      caminho_alteracao='Menu → Novidades → Preferências de Ofertas')
        if saved:
            result.update({k: saved[k] for k in ['consentimento_id', 'versao', 'texto_versao', 'pix_habilitado_em', 'pix_eficaz_em', 'criado_em']})
            result['ofertas_credito_pix'] = bool(saved['pix_autorizado'])
            result['carencia_efetiva_horas'] = saved['carencia_efetiva_horas']
            result['modalidades'] = {r['produto_id']: bool(r['autorizado']) for r in rows(db, 'SELECT * FROM consentimentos_ofertas_itens WHERE consentimento_id=?', (saved['consentimento_id'],))}
        return result

    def save_preferences(self, db, ctx, body):
        self.account(db, ctx)
        old = self.preferences(db, ctx)
        require(body['versao_esperada'] == old['versao'], 409, 'VERSAO_CONCORRENTE', 'Atualize as preferências antes de salvar.')
        require(set(body['modalidades']) == set(PRODUCTS), 422, 'VALIDACAO', 'Informe exatamente as sete modalidades.')
        enabled = body['ofertas_credito_pix']
        now = stamp(self.store.clock())
        hours = old['carencia_efetiva_horas']
        started = (old['pix_habilitado_em'] if old['ofertas_credito_pix'] else now) if enabled else None
        effective = stamp(parse_stamp(started)+timedelta(hours=hours)) if started else None
        consent = uid()
        insert(db, 'consentimentos_ofertas', dict(consentimento_id=consent, sessao_id=ctx.session, conta_id=ctx.account,
               versao=old['versao']+1, pix_autorizado=int(enabled), pix_habilitado_em=started, pix_eficaz_em=effective,
               carencia_efetiva_horas=hours, texto_versao=body['texto_versao'], criado_em=stamp(), correlation_id=ctx.correlation))
        for product, authorized in body['modalidades'].items():
            insert(db, 'consentimentos_ofertas_itens', dict(consentimento_id=consent, produto_id=product, produto_versao='PROD-1', autorizado=int(authorized)))
        return self.preferences(db, ctx)

    def consent(self, db, ctx, required=False):
        value = row(db, 'SELECT * FROM consentimentos_open_finance WHERE sessao_id=? AND conta_id=? ORDER BY versao DESC LIMIT 1', (ctx.session, ctx.account))
        if required:
            require(value and value['status'] == 'AUTORIZADO', 403, 'CONSENTIMENTO_OF_AUSENTE', 'Autorize as fontes simuladas no Painel de Dívidas para avaliar sua capacidade.')
        return value or {'status': 'NAO_INFORMADO', 'versao': 0, 'consentimento_id': None, 'criado_em': None}

    def save_consent(self, db, ctx, authorize, expected, revoke=False):
        self.account(db, ctx)
        current = self.consent(db, ctx)
        require(current['versao'] == expected, 409, 'VERSAO_CONCORRENTE', 'Atualize o consentimento antes de salvar.')
        insert(db, 'consentimentos_open_finance', dict(consentimento_id=uid(), sessao_id=ctx.session, conta_id=ctx.account,
               versao=expected+1, status='REVOGADO' if revoke else ('AUTORIZADO' if authorize else 'RECUSADO'),
               escopo_json=canonical(['DIVIDAS_OPEN_FINANCE', 'CONSULTA_SCR_SIMULADA']), texto_versao='OF-1', criado_em=stamp(), correlation_id=ctx.correlation))
        return self.consent(db, ctx)

    def simulation(self, db, ctx, body, panel):
        config=row(db,'SELECT * FROM produtos_credito WHERE produto_id=? AND versao=?',(body['modalidade'],'PROD-1'))
        value=cents(body['valor_brl']); n=body['prazo_meses']
        require(config['prazo_min']<=n<=config['prazo_max'] and config['valor_min_centavos']<=value<=config['valor_max_centavos'],422,'VALIDACAO','Valor ou prazo fora da faixa demonstrativa do produto.')
        if body['canal']=='PIX':
            consultation=self.pix_consultation(db,ctx,body.get('consulta_pix_id'),True)
            require(consultation['valor_centavos']==value and body['modalidade']=='CREDITO_PESSOAL',422,'VALIDACAO','Simulação Pix deve corresponder ao valor confirmado e Crédito pessoal.')
        cron=schedule(value,config['taxa_mensal_decimal'],n,self.store.clock())
        payment=max(r['valor_centavos'] for r in cron)
        failure=self.evaluate(db,ctx,body['modalidade'],panel,payment)
        simulation=uid(); total=sum(r['valor_centavos'] for r in cron)
        # Recusas precoces não são simulações contratáveis; a evidência conserva a árvore.
        if failure and not ctx.motor['prospectiva']['aplicavel']:
            return Outcome({},failure[2],failure[0],failure[1])
        prospect=ctx.motor['prospectiva']
        expiry=stamp(self.store.clock()+timedelta(seconds=self.store.rules(db)[1]['validade_simulacao_segundos']))
        insert(db,'simulacoes_credito',dict(simulacao_id=simulation,sessao_id=ctx.session,conta_id=ctx.account,execucao_id=panel['execucao_id'],produto_id=body['modalidade'],produto_versao='PROD-1',regras_versao=ctx.motor['regras_versao'],fit_versao='FIT-DEMO-1',canal=body['canal'],valor_centavos=value,prazo_meses=n,parcela_pro_forma_centavos=payment,custo_total_centavos=total,resultado=ctx.motor['resultado'],fit=ctx.motor['fit_produto'],antes_json=canonical(prospect['antes']),depois_json=canonical(prospect['depois']),trilha_json=canonical(ctx.motor['trilha_arvore']),cronograma_json=canonical(cron),criada_em=stamp(),expira_em=expiry,correlation_id=ctx.correlation))
        data=dict(simulacao_id=simulation,conta_id=ctx.account,modalidade=body['modalidade'],valor_brl=brl(value),prazo_meses=n,taxa_mensal_pct=float(Decimal(config['taxa_mensal_decimal'])*100),parcela_brl=brl(cron[0]['valor_centavos']),parcela_pro_forma_brl=brl(payment),custo_total_simulado_brl=brl(total),total_juros_brl=brl(total-value),exclusoes_custo=['IOF','SEGUROS','TARIFAS'],expira_em=expiry,aprovada=not failure,exige_ciencia_alerta=ctx.motor['fit_produto']=='MEDIO_FIT',cronograma=[self.parcel_dto(r) for r in cron],antes=prospect['antes'],depois=prospect['depois'],parcela_maxima_segura=prospect['parcela_maxima_segura'])
        return Outcome(data,failure[2],failure[0],failure[1]) if failure else Outcome(data)

    def parcel_dto(self,item):
        return {k.replace('_centavos','_brl'):brl(v) if k.endswith('_centavos') else v for k,v in item.items() if k!='contrato_id'}

    def contract_dto(self, c):
        return dict(contrato_id=c['contrato_id'],instituicao_id=c['instituicao_id'],conta_id=c['conta_id'],modalidade=c['produto_id'],principal_brl=brl(c['principal_centavos']),saldo_devedor_brl=brl(c['saldo_devedor_centavos']),taxa_mensal_pct=float(Decimal(c['taxa_mensal_decimal'])*100),prazo_meses=c['prazo_meses'],parcela_mensal_brl=brl(c['parcela_mensal_centavos']),custo_total_simulado_brl=brl(c['custo_total_centavos']),contratado_em=c['contratado_em'],status=c['status'],parcelas_url=f"api/v1/emprestimos/contratos/{c['contrato_id']}/parcelas")

    def create_contract(self,db,ctx,product,value,cron,rate,institution='BANESTES',credit_balance=True):
        contract=uid();now=stamp(self.store.clock())
        record=dict(contrato_id=contract,sessao_id=ctx.session,conta_id=ctx.account,instituicao_id=institution,contrato_origem_id=contract,produto_id=product,produto_versao='PROD-1',origem='CORE_BANESTES' if institution=='BANESTES' else 'BANCO_SICOOB',principal_centavos=value,saldo_devedor_centavos=value,parcela_mensal_centavos=max(x['valor_centavos'] for x in cron),taxa_mensal_decimal=rate,custo_total_centavos=sum(x['valor_centavos'] for x in cron),prazo_meses=len(cron),atraso_dias_scr=0,contratado_em=now,atualizado_em=now,status='ATIVO',correlation_id=ctx.correlation)
        insert(db,'contratos_credito',record)
        for parcel in cron:
            insert(db,'parcelas_credito',dict(contrato_id=contract,**parcel))
        if institution=='BANESTES' and credit_balance:
            db.execute('UPDATE contas SET saldo_centavos=saldo_centavos+? WHERE sessao_id=? AND conta_id=?',(value,ctx.session,ctx.account))
        db.execute('UPDATE demo_sessoes SET revisao_dados=revisao_dados+1 WHERE sessao_id=?',(ctx.session,))
        return self.contract_dto(record)

    def get_simulation(self,db,ctx,simulation):
        saved=row(db,'SELECT * FROM simulacoes_credito WHERE simulacao_id=? AND sessao_id=? AND conta_id=?',(simulation,ctx.session,ctx.account))
        require(saved,404,'RECURSO_NAO_ENCONTRADO','Simulação não encontrada para esta conta.')
        require(saved['contrato_id'] is None,409,'SIMULACAO_CONSUMIDA','Esta simulação já foi contratada.')
        require(parse_stamp(saved['expira_em'])>self.store.clock(),409,'SIMULACAO_EXPIRADA','Refaça a simulação para atualizar as condições.')
        require(saved['resultado']!='NEGADO',403,'SIMULACAO_NEGADA','Esta simulação não permite contratação.')
        require(saved['regras_versao']==self.store.rules(db)[0],409,'VERSAO_CONCORRENTE','A política mudou. Refaça a simulação.')
        return saved

    def contract(self,db,ctx,body,panel,pix=False):
        saved=self.get_simulation(db,ctx,body['simulacao_id'])
        require((saved['canal']=='PIX')==pix,409,'CONTEXTO_DIVERGENTE','Use o fluxo de contratação correspondente à simulação.')
        require(body.get('aceito_condicoes') is True,422,'CIENCIA_NECESSARIA','Confirme as condições da simulação.')
        require(saved['fit']!='MEDIO_FIT' or body.get('ciencia_alerta') is True,422,'CIENCIA_NECESSARIA','Confirme a ciência do alerta de adequação.')
        failure=self.evaluate(db,ctx,saved['produto_id'],panel,saved['parcela_pro_forma_centavos'])
        if failure:
            raise DomainError(failure[2],failure[0],failure[1],ctx.motor['prospectiva'])
        config=row(db,'SELECT * FROM produtos_credito WHERE produto_id=? AND versao=?',(saved['produto_id'],saved['produto_versao']))
        data=self.create_contract(db,ctx,saved['produto_id'],saved['valor_centavos'],json.loads(saved['cronograma_json']),config['taxa_mensal_decimal'],credit_balance=not pix)
        db.execute('UPDATE simulacoes_credito SET contrato_id=? WHERE simulacao_id=?',(data['contrato_id'],saved['simulacao_id']))
        return data

    def pix_consultation(self,db,ctx,query,confirmed=False):
        item=row(db,'SELECT p.*,d.nome_ficticio,d.documento_mascarado_ficticio,d.instituicao_ficticia FROM pix_consultas p JOIN pix_destinatarios d USING(destinatario_id) WHERE consulta_id=? AND sessao_id=? AND conta_id=?',(query,ctx.session,ctx.account))
        require(item,404,'RECURSO_NAO_ENCONTRADO','Consulta Pix não encontrada.')
        require(parse_stamp(item['expira_em'])>self.store.clock(),409,'CONSULTA_EXPIRADA','Refaça a consulta Pix.')
        if confirmed:
            require(item['confirmada_em'],409,'DESTINATARIO_NAO_CONFIRMADO','Confirme primeiro o destinatário.')
        return item

    def pix_pay(self,db,ctx,body,panel=None):
        query=self.pix_consultation(db,ctx,body['consulta_id'],True)
        require(not row(db,'SELECT pix_id FROM pix_transacoes WHERE consulta_id=?',(body['consulta_id'],)),409,'CONSULTA_CONSUMIDA','Este Pix já foi confirmado.')
        account=self.account(db,ctx);contract=None
        if body['forma_pagamento']=='SALDO':
            require(not body.get('simulacao_id'),422,'VALIDACAO','Saldo não usa simulação de crédito.')
            require(account['saldo_centavos']>=query['valor_centavos'],422,'SALDO_INSUFICIENTE','Saldo insuficiente. Nenhum débito foi feito.')
            db.execute('UPDATE contas SET saldo_centavos=saldo_centavos-? WHERE sessao_id=? AND conta_id=?',(query['valor_centavos'],ctx.session,ctx.account))
        else:
            saved=self.get_simulation(db,ctx,body.get('simulacao_id'))
            require(saved['valor_centavos']==query['valor_centavos'],422,'VALIDACAO','Valor do crédito deve ser igual ao Pix.')
            # A simulação fica vinculada ao destinatário por identidade no documento de auditoria.
            original=row(db,'SELECT documento_canonico_json FROM audit_evidencias WHERE correlation_id=? AND acao=? ORDER BY sequencia DESC LIMIT 1',(saved['correlation_id'],'CREDITO_SIMULADO'))
            require(original and json.loads(original['documento_canonico_json'])['request'].get('consulta_pix_id')==body['consulta_id'],409,'CONTEXTO_DIVERGENTE','A simulação pertence a outra consulta Pix.')
            contract=self.contract(db,ctx,body,panel,pix=True)['contrato_id']
        pix=uid()
        insert(db,'pix_transacoes',dict(pix_id=pix,sessao_id=ctx.session,conta_id=ctx.account,consulta_id=body['consulta_id'],forma_pagamento=body['forma_pagamento'],valor_centavos=query['valor_centavos'],valor_recebido_centavos=query['valor_centavos'],contrato_id=contract,criada_em=stamp(),correlation_id=ctx.correlation))
        return Outcome(dict(pix_id=pix,valor_brl=brl(query['valor_centavos']),valor_recebido_brl=brl(query['valor_centavos']),forma_pagamento=body['forma_pagamento'],novo_saldo_brl=brl(self.account(db,ctx)['saldo_centavos']),contrato_id=contract),201)


def semantic_catalog():
    definitions=[('divida_total_consolidada_brl','Soma dos saldos devedores únicos','BRL'),('parcela_mensal_consolidada_brl','Soma das parcelas mensais únicas','BRL/mês'),('indice_comprometimento_renda_pct','100 * parcelas / renda','%'),('exposicao_externa_pct','100 * dívida externa / dívida total; zero se total=0','%'),('margem_segura_disponivel_brl','max(0,min(35% renda - parcelas,renda - parcelas - 600))','BRL/mês'),('flag_vulnerabilidade_semantica','ALTA: >35% ou residual<600 ou atraso>30d; MODERADA: >30%; BAIXA nos demais casos','enum')]
    return dict(versao='SEM-1',proprietario='SQUAD_DADOS',granularidade='sessão/conta/execução/competência',deduplicacao='instituicao_id:contrato_origem_id',atualizacao='Sob demanda e mudança de revisão',metricas=[dict(nome=k,descricao=k.replace('_',' '),formula=f,unidade=u,tipo='enum' if u=='enum' else 'decimal',granularidade='conta/execução/competência',fontes=['CORE_BANESTES','OPEN_FINANCE','SCR_BACEN'],proprietario='SQUAD_DADOS',versao='SEM-1',politica_nulos='Renda inválida impede publicação completa; dívida zero gera exposição zero.') for k,f,u in definitions])
