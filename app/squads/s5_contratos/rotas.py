"""Rotas do s5_contratos."""
from fastapi import APIRouter, Request
from app import models as m
from app.http import response


def build_router(operations, transport, client, changed, client_ip):
    router = APIRouter()

    @router.get('/api/v1/clientes/{id_cliente}/fgts',response_model=m.Envelope,tags=['Clientes'])
    async def fgts(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        operations.require_external_authorization(id_cliente,'CAIXA_FGTS')
        return response(request,await transport.call(request,'GET',f'/external/caixa/v1/fgts/{id_cliente}'))
    @router.get('/external/caixa/v1/fgts/{id_cliente}',response_model=m.Envelope,tags=['Integrações Externas'])
    async def external_caixa_fgts(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.fgts(id_cliente))
    @router.post('/external/caixa/v1/fgts/{id_cliente}/bloquear',response_model=m.Envelope,tags=['Integrações Externas'])
    async def external_caixa_fgts_block(request:Request,id_cliente:m.Id,body:m.CaixaFgtsBlockInput):
        client(request,id_cliente)
        return changed(request,operations.block_caixa_fgts(id_cliente,body.valor_bloqueio,body.referencia),200)
    @router.post('/api/v1/pix/consultas',response_model=m.Envelope,tags=['Pix'])
    async def lookup(request:Request,body:m.PixLookup):
        return response(request,operations.lookup(body.chave_pix,client(request)))
    @router.post('/api/v1/pix/transferencias',response_model=m.Envelope,status_code=201,tags=['Pix'])
    async def pix(request:Request,body:m.PixTransfer):
        who=client(request)
        identified=await transport.call(request,'POST','/api/v1/pix/consultas',{'chave_pix':body.chave_pix_destino})
        return changed(request,operations.transfer(who,body,identified))
    @router.get('/api/v1/clientes/{id_cliente}/cartoes',response_model=m.Envelope,tags=['Cartões'])
    async def cards(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.products(id_cliente,'cartoes'))
    @router.get('/api/v1/clientes/{id_cliente}/emprestimos',response_model=m.Envelope,tags=['Empréstimos'])
    async def loans(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.products(id_cliente,'emprestimos'))
    @router.get('/api/v1/emprestimos/{id_emprestimo}/parcelas',response_model=m.Envelope,tags=['Empréstimos'])
    async def installments(request:Request,id_emprestimo:m.Id):return response(request,operations.installments(id_emprestimo,client(request)))

    @router.get('/api/v1/clientes/{id_cliente}/pix-credito',response_model=m.Envelope,tags=['Pix'])
    async def pix_credit_contracts(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.pix_credit_contracts(id_cliente))
    @router.post('/api/v1/pix/devolucoes',response_model=m.Envelope,status_code=201,tags=['Pix'])
    async def pix_refund(request:Request,body:m.PixRefundInput):
        return changed(request,operations.devolver_pix(client(request),body))

    return router
