"""API de cartões; reserva e limite são exclusivos de coordenação interna."""
from fastapi import APIRouter, Request
from app.modules.cartoes import schemas as m
from app.infrastructure.http.execution import execute

router=APIRouter(prefix='/api/v1/cartoes',tags=['Cartões Pix'])


@router.get('/regras/pix',response_model=m.Envelope)
async def regras(request:Request):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.regras(ctx),technical=True)


@router.post('/pix/simular',response_model=m.Envelope)
async def simular(request:Request,body:m.SimularCartao):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.simular(ctx,body),body,action='CARTAO_PIX_SIMULADO')


@router.get('/pix/simulacoes/{simulacao_cartao_id}/contexto',response_model=m.Envelope)
async def simulacao_contexto(request:Request,simulacao_cartao_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.simulacao_contexto(ctx,simulacao_cartao_id),
        internal=True,callers=('pix',),action='CARTAO_PIX_REAVALIADO')


@router.post('/pix/reservas',response_model=m.Envelope)
async def reservar(request:Request,body:m.ReservarCartao):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.reservar(ctx,body),body,
        internal=True,callers=('pix',),action='CARTAO_LIMITE_RESERVADO')


@router.get('/pix/reservas/{reserva_id}',response_model=m.Envelope)
async def reserva(request:Request,reserva_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.reserva(ctx,reserva_id),technical=True,internal=True,callers=('pix',))


@router.post('/pix/reservas/{reserva_id}/confirmar',response_model=m.Envelope)
async def confirmar(request:Request,reserva_id:m.Uid,body:m.ResultadoCartao):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.concluir(ctx,reserva_id,body,True),body,
        internal=True,callers=('pix',),action='CARTAO_PIX_CONFIRMADO')


@router.post('/pix/reservas/{reserva_id}/cancelar',response_model=m.Envelope)
async def cancelar(request:Request,reserva_id:m.Uid,body:m.ResultadoCartao):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.concluir(ctx,reserva_id,body,False),body,
        internal=True,callers=('pix',),action='CARTAO_PIX_CANCELADO')


@router.get('/operacoes-pix/{operacao_cartao_id}/parcelas',response_model=m.Envelope)
async def parcelas(request:Request,operacao_cartao_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.parcelas(ctx,operacao_cartao_id),action='CARTAO_PARCELAS_CONSULTADAS')


@router.get('/{conta_id}/contexto',response_model=m.Envelope)
async def contexto(request:Request,conta_id:m.Account):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.contexto(ctx),technical=True,internal=True,callers=('pix','cartoes','motor_credito'))


@router.get('/{conta_id}/operacoes-pix',response_model=m.Envelope)
async def operacoes(request:Request,conta_id:m.Account):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.operacoes(ctx),action='CARTAO_OPERACOES_CONSULTADAS')


@router.get('/{conta_id}/exposicoes',response_model=m.Envelope)
async def exposicoes(request:Request,conta_id:m.Account):
    return await execute(request,lambda ctx:request.app.state.services.cartoes.exposicoes(ctx),technical=True,internal=True,callers=('painel_dividas',))
