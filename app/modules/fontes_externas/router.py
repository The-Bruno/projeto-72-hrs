"""Transporte HTTP · externas."""
from app.modules.fontes_externas import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.get('/external/fontes/v1/contas/{conta_id}/historico', response_model=m.Envelope, tags=['Externa — Snapshots fictícios'])
async def historico(request: Request, conta_id: m.Account, fonte: str):
    return await execute(request, lambda ctx: get_services(request).externas.historico(ctx, fonte),
        technical=True, internal=True, callers=('painel_dividas',))

@router.get('/external/open-finance/v1/contas/{conta_id}/contratos', response_model=m.Envelope, responses=responses, tags=['Externa — Open Finance'], name='open_finance')
async def consultar_contratos_open_finance(request: Request, conta_id: m.Account):
    return await execute(request, lambda ctx: get_services(request).externas.consultar_fonte_externa(ctx, 'OPEN_FINANCE', request.headers.get('X-Consentimento-ID')), action='CONSULTA_OPEN_FINANCE', external=True)

@router.get('/external/scr/v1/clientes/{conta_id}/operacoes', response_model=m.Envelope, responses=responses, tags=['Externa — SCR'], name='scr')
async def consultar_operacoes_scr(request: Request, conta_id: m.Account):
    return await execute(request, lambda ctx: get_services(request).externas.consultar_fonte_externa(ctx, 'SCR_BACEN', request.headers.get('X-Consentimento-ID')), action='CONSULTA_SCR_BACEN', external=True)

@router.post('/external/banco-externo/v1/emprestimos/contratar', response_model=m.Envelope, status_code=201, responses=responses, tags=['Externa — Banco Sicoob'], name='external_loan')
async def contratar_emprestimo_externo(request: Request, body: m.ExternalLoan):
    return await execute(request, lambda ctx: get_services(request).externas.contratar_emprestimo_externo(ctx, body), body, action='EMPRESTIMO_EXTERNO_CONTRATADO', external=True, idempotent=True)
