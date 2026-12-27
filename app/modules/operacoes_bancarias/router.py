"""Transporte HTTP · contas."""
from app.modules.operacoes_bancarias import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.get('/api/v1/contas', response_model=m.Envelope, responses=responses, name='accounts')
async def listar_contas_da_sessao(request: Request):
    return await execute(request, lambda ctx: get_services(request).operacoes.listar_contas_da_sessao(ctx))

@router.post('/api/v1/sessao/entrar', response_model=m.Envelope, responses=responses, name='enter')
async def entrar_na_conta(request: Request, body: m.Enter):
    return await execute(request, lambda ctx: get_services(request).entrada.entrar_na_conta(ctx, body), body, action='SESSAO_ENTRADA')
