"""Coordenação de empréstimos: toda capacidade vizinha é acessada por HTTP."""
from app.infrastructure.service import UseCases
from app.modules.emprestimos.clients import ClienteServicos
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import require, DomainError
from app.shared.finance import brl


class ServicoEmprestimos(UseCases):
    async def simular_emprestimo(self, ctx, body):
        client=ClienteServicos(self.http)
        if body.canal=='PIX':
            query=await client.get(ctx,f'/api/v1/pix/consultas/{body.consulta_pix_id}/contexto')
            require(query['dados']['valor_centavos']==round(body.valor_brl*100) and body.modalidade=='CREDITO_PESSOAL',422,'VALIDACAO','Simulação Pix deve corresponder ao valor confirmado e Crédito pessoal.')
        quote=await client.solicitar_avaliacao_credito(ctx,body.modalidade,body.canal,body.valor_brl,body.prazo_meses)
        result=await client.post(ctx,'/api/v1/operacoes/simulacoes/registrar',dict(conta_id=ctx.account,cotacao=comprovado(quote)))
        return result['dados']

    async def contratar_emprestimo(self, ctx, body):
        client=ClienteServicos(self.http)
        saved=(await client.get(ctx,f'/api/v1/operacoes/simulacoes/{body.simulacao_id}/contexto'))['dados']
        quote=await client.solicitar_avaliacao_credito(ctx,saved['produto_id'],saved['canal'],brl(saved['valor_centavos']),saved['prazo_meses'],body.simulacao_id)
        reserve=None
        if quote['dados']['aprovada']:
            reserve=await client.post(ctx,'/api/v1/motor/capacidade/reservas',dict(conta_id=ctx.account,instrumento='EMPRESTIMO',referencia_simulacao_id=body.simulacao_id,avaliacao=comprovado(quote)))
        try:
            result=await client.post(ctx,'/api/v1/operacoes/emprestimos/efetivar',dict(body.model_dump(),avaliacao=comprovado(quote)))
        except DomainError as exc:
            if reserve and exc.status<500:
                proof=await client.get(ctx,f'/api/v1/operacoes/simulacoes/{body.simulacao_id}/contexto')
                await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{reserve['dados']['reserva_capacidade_id']}/cancelar",dict(conta_id=ctx.account,instrumento='EMPRESTIMO',resultado=comprovado(proof)))
            raise
        if reserve and result.get('comprovante'):
            await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{reserve['dados']['reserva_capacidade_id']}/efetivar",dict(conta_id=ctx.account,instrumento='EMPRESTIMO',resultado=comprovado(result)))
        return result['dados']

    async def listar_parcelas_do_contrato(self, ctx, contrato_id):
        return (await ClienteServicos(self.http).get(ctx,f'/api/v1/operacoes/contratos/{contrato_id}/parcelas'))['dados']

    async def listar_contratos_da_conta(self, ctx, conta_id, instituicao):
        result=await ClienteServicos(self.http).get(ctx,f'/api/v1/operacoes/contas/{conta_id}/contratos?instituicao={instituicao}')
        return {'itens':result['dados']['itens']}
