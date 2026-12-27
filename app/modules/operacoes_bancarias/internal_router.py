"""Contratos internos do proprietário financeiro; chamadas públicas são recusadas."""
from fastapi import APIRouter, Request, Query
from app.modules.operacoes_bancarias import schemas as m
from app.infrastructure.http.execution import execute
from app.modules.operacoes_bancarias.schemas import RegistrarSimulacao, EfetivarEmprestimo, EfetivarPix

router=APIRouter(tags=['Serviço — Operações Bancárias'])
READERS=('entrada','emprestimos','painel_dividas','fontes_externas','pix','ofertas','consentimentos','cartoes')

@router.get('/api/v1/operacoes/contas/{conta_id}/contexto',response_model=m.Envelope)
async def contexto(request:Request,conta_id:m.Account):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.contexto(ctx),technical=True,internal=True,callers=READERS)

@router.get('/api/v1/operacoes/contas/{conta_id}/contratos',response_model=m.Envelope)
async def contratos(request:Request,conta_id:m.Account,instituicao:str='TODAS'):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.dados_contratos(ctx,instituicao),technical=True,internal=True,callers=READERS)

@router.get('/api/v1/operacoes/simulacoes/{simulacao_id}/contexto',response_model=m.Envelope)
async def simulacao(request:Request,simulacao_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.simulacao_contexto(ctx,simulacao_id),technical=True,internal=True,callers=('emprestimos','pix'))

@router.get('/api/v1/operacoes/contratos/{contrato_id}/parcelas',response_model=m.Envelope)
async def parcelas(request:Request,contrato_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.parcelas(ctx,contrato_id),technical=True,internal=True,callers=('emprestimos',))

@router.post('/api/v1/operacoes/simulacoes/registrar',response_model=m.Envelope)
async def registrar(request:Request,body:RegistrarSimulacao):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.registrar_simulacao(ctx,body),body,internal=True,callers=('emprestimos',),financial=True)

@router.post('/api/v1/operacoes/emprestimos/efetivar',response_model=m.Envelope,status_code=201)
async def efetivar(request:Request,body:EfetivarEmprestimo):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.efetivar(ctx,body),body,internal=True,callers=('emprestimos','fontes_externas'),financial=True)

@router.post('/api/v1/operacoes/pix/efetivar',response_model=m.Envelope,status_code=201)
async def pix(request:Request,body:EfetivarPix):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.efetivar_pix(ctx,body),body,internal=True,callers=('pix',),financial=body.forma_pagamento!='CARTAO',action='PIX_CARTAO_EFETIVADO' if body.forma_pagamento=='CARTAO' else 'PIX_CONFIRMADO')

@router.get('/api/v1/operacoes/pix/consultas/{consulta_id}/resultado',response_model=m.Envelope)
async def resultado_pix(request:Request,consulta_id:m.Uid):
    return await execute(request,lambda ctx:request.app.state.services.operacoes.resultado_pix(ctx,consulta_id),technical=True,internal=True,callers=('pix',))
