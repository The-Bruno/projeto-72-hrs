"""Transporte HTTP · ofertas."""
from typing import Annotated
from app.modules.ofertas import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Query, Request, APIRouter
router = APIRouter()

@router.post('/api/v1/ofertas/disparar', response_model=m.Envelope, responses=responses, name='offer')
async def disparar_oferta(request: Request, body: m.Offer):
    return await execute(request, lambda ctx: get_services(request).ofertas.disparar_oferta(ctx, body), body, action='OFERTA_AVALIADA')

@router.get('/api/v1/notificacoes/{conta_id}', response_model=m.Envelope, responses=responses, name='notifications')
async def listar_notificacoes_da_conta(request: Request, conta_id: m.Account, limite: Annotated[int, Query(ge=1, le=100)] = 20):
    return await execute(request, lambda ctx: get_services(request).ofertas.listar_notificacoes_da_conta(ctx, conta_id, limite))

@router.patch('/api/v1/notificacoes/{conta_id}/{oferta_id}/lida', response_model=m.Envelope, responses=responses, name='read_notification')
async def marcar_notificacao_como_lida(request: Request, conta_id: m.Account, oferta_id: str):
    return await execute(request, lambda ctx: get_services(request).ofertas.marcar_notificacao_como_lida(ctx, conta_id, oferta_id))
