"""Transporte HTTP · demo."""
from app import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.get('/api/v1/saude', response_model=m.Envelope, name='health')
async def verificar_saude(request: Request):
    return await execute(request, lambda ctx: get_services(request).demo.verificar_saude(ctx), technical=True)

@router.get('/api/v1/demo/estado', response_model=m.Envelope, name='state')
async def consultar_estado(request: Request):
    return await execute(request, lambda ctx: get_services(request).demo.consultar_estado(ctx), technical=True)

@router.post('/api/v1/demo/reset', response_model=m.Envelope, responses=responses, name='reset')
async def resetar_demo(request: Request, body: m.Reset):
    return await execute(request, lambda ctx: get_services(request).demo.resetar_demo(ctx, body), body, action='DEMO_RESET', idempotent=True)
