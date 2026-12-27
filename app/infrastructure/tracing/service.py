"""Serviços de aplicação e domínio · observabilidade."""
import json
from app.infrastructure.tracing import repository as observabilidade_repo
from app.infrastructure.service import UseCases

class ServicoObservabilidade(UseCases):

    async def listar_chamadas(self, ctx, interaction, cursor):
        with self.store.connect() as db:
            saved = observabilidade_repo.listar_chamadas_da_conta(db, (ctx.session, ctx.account, 'HTTP_CALL'))
        calls = {}
        changed=set()
        next_cursor=cursor
        for row in saved:
            item = json.loads(row['detalhes_json'])
            if item.get('interacao_id') == interaction:
                calls[item['call_id']] = item
                next_cursor=max(next_cursor,row['cursor'])
                if row['cursor']>cursor:changed.add(item['call_id'])
        for call, data in self.http.calls.values():
            if call.execution.session == ctx.session and call.execution.account == ctx.account and call.execution.interaction == interaction:
                calls[call.id] = {k:v for k,v in data.items() if not k.startswith('_')}
                if data.get('_cursor') is None or data['_cursor']>cursor:changed.add(call.id)
        items = sorted(calls.values(), key=lambda item: item['ordem_inicio'])
        roots = [item for item in items if item['parent_call_id'] is None]
        return dict(itens=[item for item in items if cursor==0 or item['call_id'] in changed], proximo_cursor=next_cursor,
            finalizado=bool(roots) and all(item['estado'] != 'INICIADO' for item in roots),
            formato='HTTP_CALL_V1', interacao_id=interaction)

    async def listar_eventos_da_correlacao(self, ctx, correlation_id, apos_sequencia, limite):
        store = self.store
        with store.connect() as db:
            items = observabilidade_repo.listar_eventos_da_correlacao_apos_cursor(db, (ctx.session, correlation_id, apos_sequencia, limite))
            for item in items:
                item['detalhes'] = json.loads(item.pop('detalhes_json'))
                item['formato'] = item['detalhes'].get('formato', 'LEGADO_ETAPA_V1')
            final = observabilidade_repo.buscar_ultimo_evento_http_raiz_da_correlacao(db, (ctx.session, correlation_id))
            return dict(itens=items, proximo_cursor=items[-1]['sequencia'] if items else apos_sequencia, finalizado=bool(final))
