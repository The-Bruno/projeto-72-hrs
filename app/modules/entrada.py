"""Fachada de entrada: compõe conta e preferências sem persistência própria."""
from app.infrastructure.service import UseCases
from app.infrastructure.http.client import ClienteHTTP
from app.shared.finance import brl

class ServicoEntrada(UseCases):
    async def entrar_na_conta(self,ctx,body):
        client=ClienteHTTP(self.http)
        account=(await client.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contexto'))['dados']
        preferences=(await client.get(ctx,f'/api/v1/consentimentos/ofertas/{ctx.account}'))['dados']
        summary=dict(conta_id=account['conta_id'],nome_ficticio=account['nome_ficticio'],
            iniciais=''.join(x[0] for x in account['nome_ficticio'].split()[:2]),perfil=account['perfil'],
            agencia_mascarada='9**',conta_mascarada=account['numero_ficticio'][:2]+'****-0',
            saldo_brl=brl(account['saldo_centavos']),reserva_brl=brl(account['reserva_centavos']),renda_mensal_brl=brl(account['renda_mensal_centavos']))
        return dict(conta=summary,preferencias_pendentes=preferences['versao']==0)
