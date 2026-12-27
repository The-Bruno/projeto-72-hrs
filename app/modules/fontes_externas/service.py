"""Fixtures externas: snapshots próprios, registros financeiros por HTTP."""
from app.infrastructure.service import UseCases
from app.modules.fontes_externas import repository as repo
from app.modules.fontes_externas.clients import ClienteServicos
from app.shared.errors import DomainError, require
from app.shared.finance import brl, stamp


class ServicoExternas(UseCases):
    async def contratar_emprestimo_externo(self, ctx, body):
        return (await ClienteServicos(self.http).post(ctx,'/api/v1/operacoes/emprestimos/efetivar',
            dict(body.model_dump(),comando='SICOOB')))['dados']

    async def historico(self, ctx, source):
        require(source in ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN'),422,'VALIDACAO','Fonte inválida.')
        with self.store.connect() as db:
            return {'itens':repo.historico(db,(ctx.session,ctx.account,source,self.store.clock().strftime('%Y-%m')))}

    async def consultar_fonte_externa(self, ctx, source, consentimento_id):
        client=ClienteServicos(self.http)
        authorization=(await client.consultar_autorizacao(ctx,channel='FONTES'))['dados']
        require(consentimento_id==authorization['consentimento_id'],403,'CONSENTIMENTO_OF_AUSENTE','Identificador de consentimento inválido.')
        if source in getattr(self.store,'failed_sources',set()):
            raise DomainError(503,'FONTE_INDISPONIVEL','Fonte simulada indisponível.')
        core=(await client.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contratos?instituicao=SICOOB'))['dados']
        current=self.store.clock().strftime('%Y-%m')
        with self.store.connect() as db:
            history=repo.historico(db,(ctx.session,ctx.account,source,current))
        lookup={c['contrato_origem_id']:c for c in core['registros']}
        normalized=core['registros']+[dict(r,contrato_id=lookup[r['contrato_origem_id']]['contrato_id'],produto_id=lookup[r['contrato_origem_id']]['produto_id']) for r in history]
        if source=='OPEN_FINANCE':
            converted=[dict(institutionId=r['instituicao_id'],contractId=r['contrato_origem_id'],internalId=r['contrato_id'],productCode=r['produto_id'],outstandingBalance=brl(r['saldo_centavos']),monthlyInstallment=brl(r['parcela_centavos']),currency='BRL',competence=r['competencia'],updatedAt=r['atualizado_em']) for r in normalized]
            return dict(provider=source,revisao_dados=core['revisao_dados'],atualizado_em=stamp(),contratos=[r for r in converted if r['competence']==current],historico=[r for r in converted if r['competence']!=current],projecoes=core['projecoes'])
        converted=[dict(instituicao_id=r['instituicao_id'],numero_contrato=r['contrato_origem_id'],contrato_id=r['contrato_id'],modalidade=r['produto_id'],saldo_devedor_centavos=r['saldo_centavos'],prestacao_mensal_centavos=r['parcela_centavos'],dias_atraso=r['atraso_dias'],competencia=r['competencia'],data_atualizacao=r['atualizado_em']) for r in normalized]
        ctx.scr_autorizacao_id = consentimento_id
        return dict(provider=source,revisao_dados=core['revisao_dados'],data_base=current,operacoes=[r for r in converted if r['competencia']==current],historico=[r for r in converted if r['competencia']!=current])
