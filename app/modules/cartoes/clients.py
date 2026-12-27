"""Portas HTTP do cartão; as fontes nunca são lidas por SQL local."""
from app.infrastructure.http.client import ClienteHTTP
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import require


class ClienteCartoes(ClienteHTTP):
    async def evaluate(self,ctx,cotacao):
        auth=await self.post(ctx,'/api/v1/consentimentos/avaliar',dict(conta_id=ctx.account,modalidade=None,canal='PIX',finalidade='CARTAO_PIX'))
        reasons=auth['dados']['motivos']
        require(auth['dados']['autorizada'],403,reasons[0]['codigo'] if reasons else 'CONSENTIMENTO_OF_AUSENTE',reasons[0]['mensagem'] if reasons else 'Autorização necessária.')
        account=await self.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contexto')
        panel=await self.get(ctx,f'/api/v1/capacidades/painel-dividas/{ctx.account}?consumidor=MOTOR_CREDITO_RISCO')
        card=await self.get(ctx,f'/api/v1/cartoes/{ctx.account}/contexto')
        result=await self.post(ctx,'/api/v1/motor/avaliacoes/cartao-pix',dict(conta_id=ctx.account,
            autorizacao=comprovado(auth),contexto_conta=comprovado(account),painel=comprovado(panel),cartao=comprovado(card),cotacao=cotacao))
        ctx.motor=result['document']['motor_decisao'];ctx.arch=panel['document']['arquitetura_dados']
        return result
