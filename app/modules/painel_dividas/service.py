"""Capacidade Medallion obtém dados e políticas somente pelas APIs proprietárias."""
from app.infrastructure.service import UseCases
from app.modules.painel_dividas.clients import ClienteServicos
from app.modules.painel_dividas.pipeline import Pipeline
from app.modules.painel_dividas.catalog import semantic_catalog
from app.shared.errors import DomainError, require


class ServicoCapacidades(UseCases):
    async def consultar_catalogo_semantico(self, ctx, versao):
        require(versao=='SEM-1',404,'RECURSO_NAO_ENCONTRADO','Versão semântica não encontrada.')
        return semantic_catalog()

    async def consultar_painel_dividas(self, ctx, conta_id, consumidor, reprocessar):
        client=ClienteServicos(self.http)
        ctx.consumer=consumidor
        ctx.autorizacao=(await client.consultar_autorizacao(ctx,channel='FONTES'))['dados']
        ctx.contexto_conta=(await client.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contexto'))['dados']
        ctx.instituicoes=ctx.contexto_conta['instituicoes']
        policy=(await client.get(ctx,'/api/v1/motor/regras'))['dados']
        ctx.regras_versao,ctx.regras=policy['versao'],policy['parametros']
        pipeline=Pipeline(self.store)
        with self.store.connect() as db:
            cached=pipeline.cached_panel(db,ctx)
        if cached and not reprocessar:
            return cached
        core=(await client.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contratos?instituicao=BANESTES'))['dados']
        cards=(await client.get(ctx,f'/api/v1/cartoes/{ctx.account}/exposicoes'))['dados']
        history=(await client.get(ctx,f'/external/fontes/v1/contas/{ctx.account}/historico?fonte=CORE_BANESTES'))['dados']['itens']
        lookup={r['contrato_origem_id']:r for r in core['registros']}
        history=[dict(r,contrato_id=lookup[r['contrato_origem_id']]['contrato_id'],produto_id=lookup[r['contrato_origem_id']]['produto_id']) for r in history]
        require(cards['revisao_dados']==core['revisao_dados'],409,'VERSAO_CONCORRENTE','Exposições de cartão mudaram durante a consolidação.')
        sources={'CORE_BANESTES':dict(provider='CORE_BANESTES',revisao_dados=core['revisao_dados'],registros=core['registros']+cards['registros']+history)}
        ctx.projecoes=core['projecoes']
        for month,items in cards['projecoes'].items():ctx.projecoes.setdefault(month,[]).extend(items)
        for source,path in [('OPEN_FINANCE',f'/external/open-finance/v1/contas/{ctx.account}/contratos'),('SCR_BACEN',f'/external/scr/v1/clientes/{ctx.account}/operacoes')]:
            try:
                result=await client.get(ctx,path,headers={'X-Consentimento-ID':ctx.autorizacao['consentimento_id']})
                document=result['document']
                ctx.external.append(dict(correlation_id=ctx.correlation,origem_api=document['meta']['origem_api'],
                    metodo='GET',endpoint=path,status_http=result['status'],duracao_ms=document['meta']['duracao_ms'],
                    evidencia_id=document['auditoria']['evidencia_id']))
                sources[source]=result['dados']
                # Projeções de parcelas externas também chegam pela API, sem JOIN operacional.
                if source=='OPEN_FINANCE':
                    for month,items in result['dados']['projecoes'].items():
                        ctx.projecoes.setdefault(month,[]).extend(items)
            except DomainError as exc:
                pipeline.record_pipeline_failure(ctx,sources,exc)
                raise
        return pipeline.pipeline(ctx,sources)
