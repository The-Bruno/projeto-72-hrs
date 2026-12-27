"""Dependências HTTP explícitas deste módulo; nenhum acesso a serviços ou SQL vizinhos."""
from app.infrastructure.http.client import ClienteHTTP
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import require

class ClienteServicos(ClienteHTTP):
    async def consultar_autorizacao(self, ctx, product=None, channel='SOLICITACAO_CLIENTE', required=True):
        result = await self.post(ctx, '/api/v1/consentimentos/avaliar',
            dict(conta_id=ctx.account, modalidade=product, canal=channel, finalidade='FONTES' if channel=='FONTES' else 'CREDITO'))
        if required:
            reason = result['dados']['motivos']
            require(result['dados']['autorizada'], 403, reason[0]['codigo'] if reason else 'CONSENTIMENTO_OF_AUSENTE',
                    reason[0]['mensagem'] if reason else 'Autorização necessária.')
        return result

