"""Transporte HTTP · observabilidade."""
from typing import Annotated
from app import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Query, Request, APIRouter
router = APIRouter()

@router.get('/api/v1/observabilidade/interacoes/{interacao_id}/chamadas', response_model=m.Envelope, tags=['Observabilidade'])
async def chamadas(request: Request, interacao_id: m.Uid, apos_cursor: Annotated[int, Query(ge=0)] = 0):
    return await execute(request, lambda ctx: get_services(request).observabilidade.listar_chamadas(ctx, interacao_id, apos_cursor), technical=True)

@router.get('/api/v1/observabilidade/eventos', response_model=m.Envelope, responses=responses, name='events')
async def listar_eventos_da_correlacao(request: Request, correlation_id: str, apos_sequencia: Annotated[int, Query(ge=0)] = 0, limite: Annotated[int, Query(ge=1, le=500)] = 100):
    return await execute(request, lambda ctx: get_services(request).observabilidade.listar_eventos_da_correlacao(ctx, correlation_id, apos_sequencia, limite), technical=True)
