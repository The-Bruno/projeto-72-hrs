"""Rotas do s1_consentimento."""
from fastapi import APIRouter, Request
from app import models as m
from app.http import response


def build_router(operations, transport, client, changed, client_ip):
    router = APIRouter()

    @router.get('/api/v1/clientes/{id_cliente}/preferencias-ofertas',response_model=m.Envelope,tags=['Preferências de Ofertas'])
    async def get_offer_preferences(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.get_offer_preferences(id_cliente))
    @router.post('/api/v1/clientes/{id_cliente}/preferencias-ofertas',response_model=m.Envelope,tags=['Preferências de Ofertas'])
    async def save_offer_preferences(request:Request,id_cliente:m.Id,body:m.OfferPreferencesInput):
        client(request,id_cliente)
        return changed(request,operations.record_offer_preferences(id_cliente,body.escolhas,request.state.correlation,client_ip(request),request.headers.get('User-Agent','')),200)
    @router.get('/api/v1/clientes/{id_cliente}/autorizacoes-externas',response_model=m.Envelope,tags=['Autorizações Externas'])
    async def list_authorizations(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.list_external_authorizations(id_cliente))
    @router.post('/api/v1/clientes/{id_cliente}/autorizacoes-externas',response_model=m.Envelope,status_code=201,tags=['Autorizações Externas'])
    async def grant_authorization(request:Request,id_cliente:m.Id,body:m.ExternalAuthorizationInput):
        client(request,id_cliente)
        return changed(request,operations.record_external_authorization(id_cliente,body.servico_externo,'CONCEDIDA',request.state.correlation,client_ip(request),request.headers.get('User-Agent','')),201)
    @router.post('/api/v1/clientes/{id_cliente}/autorizacoes-externas/{servico_externo}/revogar',response_model=m.Envelope,tags=['Autorizações Externas'])
    async def revoke_authorization(request:Request,id_cliente:m.Id,servico_externo:str):
        client(request,id_cliente)
        return changed(request,operations.record_external_authorization(id_cliente,servico_externo,'REVOGADA',request.state.correlation,client_ip(request),request.headers.get('User-Agent','')),200)

    return router
