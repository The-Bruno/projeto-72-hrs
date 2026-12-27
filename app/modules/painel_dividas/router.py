"""Transporte HTTP · capacidades."""
from app.modules.painel_dividas import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.get('/api/v1/capacidades/painel-dividas/catalogo/semantico', response_model=m.Envelope, responses=responses, name='catalog')
async def consultar_catalogo_semantico(request: Request, versao: str='SEM-1'):
    return await execute(request, lambda ctx: get_services(request).capacidades.consultar_catalogo_semantico(ctx, versao))

@router.get('/api/v1/capacidades/painel-dividas/{conta_id}', response_model=m.Envelope, responses=responses, name='debt_panel')
async def consultar_painel_dividas(request: Request, conta_id: m.Account, consumidor: m.Consumer, reprocessar: bool=False):
    return await execute(request, lambda ctx: get_services(request).capacidades.consultar_painel_dividas(ctx, conta_id, consumidor, reprocessar), action='PAINEL_CONSULTADO')
