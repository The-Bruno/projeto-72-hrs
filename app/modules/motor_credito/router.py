"""Transporte HTTP · motor."""
from app.modules.motor_credito import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Request, APIRouter
router = APIRouter()

@router.post('/api/v1/motor/avaliacoes/cartao-pix',response_model=m.Envelope,tags=['Serviço — Motor de Crédito'])
async def avaliar_cartao(request:Request,body:m.AvaliarCartao):
    return await execute(request,lambda ctx:get_services(request).motor.evaluate_card(ctx,body),body,
        action='CARTAO_RISCO_AVALIADO',internal=True,callers=('cartoes','pix'))

@router.post('/api/v1/motor/capacidade/reservas',response_model=m.Envelope,tags=['Serviço — Motor de Crédito'])
async def reservar_capacidade(request:Request,body:m.ReservarCapacidade):
    return await execute(request,lambda ctx:get_services(request).motor.reserve_capacity(ctx,body),body,
        action='CAPACIDADE_RESERVADA',internal=True,callers=('emprestimos','cartoes','pix'))

@router.post('/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/efetivar',response_model=m.Envelope,tags=['Serviço — Motor de Crédito'])
async def efetivar_capacidade(request:Request,reserva_capacidade_id:m.Uid,body:m.TransicaoCapacidade):
    return await execute(request,lambda ctx:get_services(request).motor.transition_capacity(ctx,reserva_capacidade_id,body,True),body,
        action='CAPACIDADE_EFETIVADA',internal=True,callers=('emprestimos','cartoes','pix'))

@router.post('/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/cancelar',response_model=m.Envelope,tags=['Serviço — Motor de Crédito'])
async def cancelar_capacidade(request:Request,reserva_capacidade_id:m.Uid,body:m.TransicaoCapacidade):
    return await execute(request,lambda ctx:get_services(request).motor.transition_capacity(ctx,reserva_capacidade_id,body,False),body,
        action='CAPACIDADE_CANCELADA',internal=True,callers=('emprestimos','cartoes','pix'))


@router.post('/api/v1/motor/cenarios/avaliar', response_model=m.RespostaAvaliacaoCenario, tags=['Documentação didática'],name='motor_cenario_didatico')
async def avaliar_cenario(request: Request, body: m.AvaliarCenario):
    return await execute(request,lambda ctx:get_services(request).motor.avaliar_cenario(ctx,body),body,
        action='CENARIO_DIDATICO',technical=True,internal=True,callers=('documentacao',))

from app.modules.motor_credito.schemas import AvaliarMotor

@router.post('/api/v1/motor/avaliacoes', response_model=m.Envelope, tags=['Serviço — Motor de Crédito'])
async def avaliar(request: Request, body: AvaliarMotor):
    return await execute(request, lambda ctx: get_services(request).motor.avaliar(ctx, body), body,
        action='MOTOR_AVALIADO', internal=True, callers=('emprestimos','ofertas','pix'))

@router.get('/api/v1/motor/regras', response_model=m.Envelope, responses=responses, name='rules')
async def listar_regras(request: Request, versao: str | None=None):
    return await execute(request, lambda ctx: get_services(request).motor.listar_regras(ctx, versao))
