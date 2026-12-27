"""Dependências técnicas da documentação via HTTP, sem acesso a repositories."""
from app.infrastructure.http.client import ClienteHTTP


class ClienteDocumentacao(ClienteHTTP):
    async def avaliar(self,ctx,scenario,product,policy=None):
        return (await self.post(ctx,'/api/v1/motor/cenarios/avaliar',
            dict(cenario_id=scenario,modalidade=product,versao_politica=policy)))['dados']

    async def contratos(self,ctx):
        return (await self.get(ctx,'/api/v1/documentacao/contratos'))['dados']['operacoes']
