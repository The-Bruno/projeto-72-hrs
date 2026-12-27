"""Serviços de aplicação e domínio · context."""
import time
from app.infrastructure.tracing import repository as observabilidade_repo
from app.infrastructure.demo import repository as demo_repo
from app.infrastructure.audit.evidencias import registrar_evidencia, registrar_consulta_scr, sem_evidencia
from app.shared.finance import stamp
from app.infrastructure.persistence.database import canonical, uid
from dataclasses import dataclass

def no_motor():
    return dict(aplicavel=False, resultado='NAO_APLICAVEL', regras_versao=None, fit_versao=None, produto_versao=None, canal=None, flag_vulnerabilidade=None, fit_produto=None, trilha_arvore=[], prospectiva={'aplicavel': False})

def no_arch():
    return dict(aplicavel=False, capacidade=None, execucao_id=None, semantica_versao=None, revisao_dados=None, completude='NAO_APLICAVEL', atualizado_em=None, fontes=[], bronze={}, silver={}, gold={}, qualidade={})

@dataclass
class Outcome:
    data: dict
    status: int = 200
    code: str | None = None
    message: str = ''

class Context:

    def revisao(self, db):
        return demo_repo.consultar_revisao_dos_dados_da_sessao(db, (self.session,))['revisao_dados']

    def incrementar_revisao(self, db):
        demo_repo.incrementar_revisao_dos_dados(db, (self.session,))

    def request_auditado(self, db, correlation, action, simulation):
        import json
        from app.infrastructure.audit import repository as repo
        # Correlação pode ser repetida pelo cliente; a evidência precisa ser desta simulação.
        saved = repo.buscar_documento_da_simulacao_auditada(db, (self.session, self.account, correlation, action, simulation))
        return json.loads(saved['documento_canonico_json'])['request'] if saved else None

    def __init__(self, store, session=None, account=None, correlation=None, origin='INTERNA', *, resolve_session=True):
        self.store, self.session, self.account = (store, session or (store.active()['sessao_id'] if resolve_session else None), account)
        self.correlation, self.origin = (correlation or uid(), origin)
        self.motor, self.arch, self.external = (no_motor(), no_arch(), [])
        self.started = time.perf_counter()

    def event(self, stage, state='CONCLUIDO', details=None, db=None):

        def write(connection):
            sequence = observabilidade_repo.obter_proxima_sequencia_da_correlacao(connection, (self.correlation,))
            event = dict(evento_id=uid(), sessao_id=self.session, conta_id=self.account, correlation_id=self.correlation, sequencia=sequence, etapa=stage, estado=state, origem_api=self.origin, timestamp_utc=stamp(), detalhes_json=canonical(details or {}))
            observabilidade_repo.registrar_evento_de_rastreamento(connection, event)
            return sequence
        # Reutilizar a conexão mantém o evento na transação da operação que o gerou.
        if db is not None:
            return write(db)
        with self.store.transaction() as connection:
            return write(connection)

    def finish(self, db, action, result, request=None, technical=False):
        if isinstance(result, dict):
            result = Outcome(result)
        audit = sem_evidencia(self.correlation)
        # Auditoria é independente da classificação técnica e da exclusão financeira.
        if db is not None and not technical:
            if action == 'CONSULTA_SCR_BACEN' and result.status < 400 and hasattr(self, 'scr_autorizacao_id'):
                self.audit_required = True
                audit = registrar_consulta_scr(db, self)
            else:
                audit = registrar_evidencia(db, self, action, result.status, request or {}, result.data)
        session = demo_repo.buscar_sessao_por_id(db, (self.session,)) if db is not None else None
        mode = session['modo'] if session else self.store.mode
        response = dict(meta=dict(versao_contrato='1.0.0', correlation_id=self.correlation, sessao_id=self.session, conta_id=self.account, origem_api=self.origin, timestamp_utc=stamp(), duracao_ms=max(0, round((time.perf_counter() - self.started) * 1000)), consumidor=getattr(self, 'consumer', None), modo=mode, simplificacoes=['DADOS_FICTICIOS', 'INTEGRACOES_SIMULADAS'] + (['CARENCIA_PIX_ABREVIADA'] if mode == 'DEMONSTRACAO' else [])), dados=result.data, erro={'codigo': result.code, 'mensagem': result.message, 'detalhes': {}, 'recuperavel': result.status != 500} if result.code else None, auditoria=audit, motor_decisao=self.motor, arquitetura_dados=self.arch, chamadas_externas=self.external, trace=dict(correlation_id=self.correlation, ultimo_cursor=0, eventos_url=f'api/v1/observabilidade/eventos?correlation_id={self.correlation}'))
        if hasattr(self, 'interaction'):
            response['meta'].update(interacao_id=self.interaction, call_id=self.call_id, parent_call_id=self.parent_call_id)
            response['meta'].update(servico_origem=self.caller, servico_destino=self.target)
            response['trace'].update(formato='HTTP_CALL_V1', interacao_id=self.interaction, call_id=self.call_id,
                parent_call_id=self.parent_call_id, chamadas_url=f'api/v1/observabilidade/interacoes/{self.interaction}/chamadas')
        if audit['registrada']:
            cursor = self.event('AUDITORIA', 'CONCLUIDO', {'evidencia_id': audit['evidencia_id']}, db) if demo_repo.buscar_identificador_da_sessao(db, (self.session,)) else 0
            response['trace']['ultimo_cursor'] = cursor
        return (result.status, response)
