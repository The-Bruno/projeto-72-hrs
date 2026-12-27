"""Transporte HTTP · auditoria."""
from typing import Annotated
from app import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Query, Request, APIRouter
router = APIRouter()

@router.get('/api/v1/auditoria/evidencias', response_model=m.Envelope, responses=responses, name='audit')
async def consultar_evidencias(request: Request, sessao_id: str | None=None, conta_id: str | None=None, correlation_id: str | None=None, acao: str | None=None, apos_sequencia: Annotated[int, Query(ge=0)] = 0, limite: Annotated[int, Query(ge=1, le=100)] = 20):
    return await execute(request, lambda ctx: get_services(request).auditoria.consultar_evidencias(ctx, sessao_id, conta_id, correlation_id, acao, apos_sequencia, limite), action='AUDITORIA_CONSULTADA')
