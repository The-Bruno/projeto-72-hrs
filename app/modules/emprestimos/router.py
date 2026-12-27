"""Transporte HTTP das operações de empréstimos."""
from app.modules.emprestimos import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses, simulation_responses, contract_responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.post('/api/v1/emprestimos/simular', response_model=m.RespostaSimulacao, responses=simulation_responses, name='simulate')
async def simular_emprestimo(request: Request, body: m.Simulation):
    return await execute(
        request,
        lambda ctx: get_services(request).emprestimos.simular_emprestimo(ctx, body),
        body, action='CREDITO_SIMULADO', success_model=m.RespostaSimulacao,
    )

@router.post('/api/v1/emprestimos/contratar', response_model=m.Envelope, status_code=201, responses=contract_responses, name='contract')
async def contratar_emprestimo(request: Request, body: m.Contract):
    return await execute(request, lambda ctx: get_services(request).emprestimos.contratar_emprestimo(ctx, body), body, action='CREDITO_CONTRATADO', idempotent=True)

@router.get('/api/v1/emprestimos/contratos/{contrato_id}/parcelas', response_model=m.Envelope, responses=responses, name='installments')
async def listar_parcelas_do_contrato(request: Request, contrato_id: str):
    return await execute(request, lambda ctx: get_services(request).emprestimos.listar_parcelas_do_contrato(ctx, contrato_id))

@router.get('/api/v1/emprestimos/{conta_id}', response_model=m.Envelope, responses=responses, name='contracts')
async def listar_contratos_da_conta(request: Request, conta_id: m.Account, instituicao: str='TODAS'):
    return await execute(request, lambda ctx: get_services(request).emprestimos.listar_contratos_da_conta(ctx, conta_id, instituicao))
