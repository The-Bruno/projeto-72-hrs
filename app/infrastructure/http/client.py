"""Portas HTTP comuns; não contém regras nem objetos dos serviços vizinhos."""


class ClienteHTTP:
    def __init__(self, transport):
        self.transport = transport

    async def get(self, ctx, path, **kwargs):
        return await self.transport.chamar(ctx, 'GET', path, **kwargs)

    async def post(self, ctx, path, body, **kwargs):
        return await self.transport.chamar(ctx, 'POST', path, body, **kwargs)

