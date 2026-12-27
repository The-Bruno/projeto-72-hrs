"""Transporte HTTP · consentimentos."""
from typing import Annotated
from app.modules.consentimentos import schemas as m
from app.api.dependencies import get_services
from app.infrastructure.http.execution import execute
from app.api.responses import responses
from fastapi import Query, Request, APIRouter
router = APIRouter()

from app.modules.consentimentos.schemas import AvaliarConsentimento

@router.post('/api/v1/consentimentos/avaliar', response_model=m.Envelope, tags=['Serviço — Consentimentos'])
async def avaliar(request: Request, body: AvaliarConsentimento):
    return await execute(request, lambda ctx: get_services(request).consentimentos.avaliar(ctx, body), body,
        technical=True, internal=True, callers=('emprestimos','ofertas','pix','painel_dividas','fontes_externas','cartoes'))

@router.get('/api/v1/consentimentos/ofertas/{conta_id}', response_model=m.Envelope, responses=responses, name='preferences')
async def consultar_preferencias(request: Request, conta_id: m.Account):
    return await execute(request, lambda ctx: get_services(request).consentimentos.consultar_preferencias(ctx, conta_id))

@router.put('/api/v1/consentimentos/ofertas/{conta_id}', response_model=m.Envelope, responses=responses, name='save_preferences')
async def salvar_preferencias(request: Request, conta_id: m.Account, body: m.Preferences):
    return await execute(request, lambda ctx: get_services(request).consentimentos.salvar_preferencias(ctx, conta_id, body), body, action='CONSENTIMENTO_OFERTAS_SALVO')

@router.get('/api/v1/consentimentos/open-finance/{conta_id}', response_model=m.Envelope, responses=responses, name='of_consent')
async def consultar_consentimento_open_finance(request: Request, conta_id: m.Account):
    return await execute(request, lambda ctx: get_services(request).consentimentos.consultar_consentimento_open_finance(ctx, conta_id))

@router.post('/api/v1/consentimentos/open-finance/{conta_id}', response_model=m.Envelope, responses=responses, name='save_of')
async def salvar_consentimento_open_finance(request: Request, conta_id: m.Account, body: m.Consent):
    return await execute(request, lambda ctx: get_services(request).consentimentos.salvar_consentimento_open_finance(ctx, conta_id, body), body, action='CONSENTIMENTO_OF_AUTORIZADO' if body.autorizar else 'CONSENTIMENTO_OF_RECUSADO')

@router.delete('/api/v1/consentimentos/open-finance/{conta_id}', response_model=m.Envelope, responses=responses, name='revoke_of')
async def revogar_consentimento_open_finance(request: Request, conta_id: m.Account, versao_esperada: Annotated[int, Query(ge=0)]):
    return await execute(request, lambda ctx: get_services(request).consentimentos.revogar_consentimento_open_finance(ctx, conta_id, versao_esperada), action='CONSENTIMENTO_OF_REVOGADO')
