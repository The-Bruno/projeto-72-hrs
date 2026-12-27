"""Transporte HTTP · pix."""
from app.modules.pix import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses, contract_responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.post('/api/v1/pix/{consulta_id}/reconciliar',response_model=m.Envelope,responses={202:{'description':'Resultado ainda em conciliação'}},status_code=201)
async def reconciliar(request:Request,consulta_id:m.Uid):
    return await execute(request,lambda ctx:get_services(request).pix.reconcile(ctx,consulta_id),action='PIX_RECONCILIADO')

@router.get('/api/v1/pix/consultas/{consulta_id}/contexto', response_model=m.Envelope, tags=['Serviço — Pix'])
async def contexto(request: Request, consulta_id: m.Uid):
    return await execute(request, lambda ctx: get_services(request).pix.contexto(ctx, consulta_id),
        technical=True, internal=True, callers=('emprestimos','pix','cartoes'))

@router.post('/api/v1/pix/destinatarios/consultar', response_model=m.Envelope, responses=responses, name='pix_query')
async def consultar_destinatario_pix(request: Request, body: m.PixQuery):
    return await execute(request, lambda ctx: get_services(request).pix.consultar_destinatario_pix(ctx, body), body, action='PIX_CONSULTADO')

@router.post('/api/v1/pix/destinatarios/confirmar', response_model=m.Envelope, responses=responses, name='pix_recipient')
async def confirmar_destinatario_pix(request: Request, body: m.PixRecipient):
    return await execute(request, lambda ctx: get_services(request).pix.confirmar_destinatario_pix(ctx, body), body, action='PIX_DESTINATARIO_CONFIRMADO')

@router.get('/api/v1/pix/{consulta_id}/formas-pagamento', response_model=m.Envelope, responses=responses, name='pix_forms')
async def consultar_formas_de_pagamento(request: Request, consulta_id: str):
    return await execute(request, lambda ctx: get_services(request).pix.consultar_formas_de_pagamento(ctx, consulta_id), action='PIX_FORMAS_CONSULTADAS')

@router.post('/api/v1/pix/confirmar', response_model=m.Envelope, status_code=201, responses={**contract_responses,202:{'description':'Cartão com resultado pendente; consultar a reconciliação, sem novo pagamento.'}}, name='pix_payment')
async def confirmar_pix(request: Request, body: m.PixPayment):
    return await execute(request, lambda ctx: get_services(request).pix.confirmar_pix(ctx, body), body, action='PIX_CONFIRMADO', idempotent=True)
