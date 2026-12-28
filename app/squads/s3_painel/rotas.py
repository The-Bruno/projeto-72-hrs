"""Rotas do s3_painel."""
from typing import Annotated
from fastapi import APIRouter, Query, Request
from app import models as m
from app.http import response


def build_router(operations, transport, client, changed, client_ip):
    router = APIRouter()

    @router.get('/external/open-finance/v1/obrigacoes/{id_cliente}',response_model=m.Envelope,tags=['Integrações Externas'])
    async def external_open_finance(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.external_open_finance(id_cliente))
    @router.get('/external/scr/v1/carteira/{id_cliente}',response_model=m.Envelope,tags=['Integrações Externas'])
    async def external_scr(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.external_scr(id_cliente))
    @router.get('/api/v1/capacidades/painel-dividas/{id_cliente}',response_model=m.Envelope,tags=['Painel de Dívidas'])
    async def painel_dividas(
        request:Request,
        id_cliente:m.Id,
        consumidor:Annotated[str,Query(min_length=2,max_length=40)]='APP_PF_BANESTES',
        modalidade:Annotated[str|None,Query(max_length=40)]=None,
        instituicao:Annotated[str|None,Query(max_length=40)]=None,
    ):
        client(request,id_cliente)
        status=operations.painel_dividas_sources_status(id_cliente)
        of_payload=await transport.call(request,'GET',f'/external/open-finance/v1/obrigacoes/{id_cliente}') if status['open_finance_autorizado'] else None
        scr_payload=await transport.call(request,'GET',f'/external/scr/v1/carteira/{id_cliente}') if status['scr_autorizado'] else None
        return changed(request,operations.build_painel_dividas(id_cliente,request.state.correlation,consumidor,of_payload,scr_payload,modalidade,instituicao),200)
    @router.get('/api/v1/capacidades/painel-dividas/{id_cliente}/evolucao',response_model=m.Envelope,tags=['Painel de Dívidas'])
    async def painel_dividas_evolucao(
        request:Request,
        id_cliente:m.Id,
        consumidor:Annotated[str,Query(min_length=2,max_length=40)]='APP_PF_BANESTES',
    ):
        client(request,id_cliente)
        if operations.has_painel_gold_snapshot(id_cliente):
            of_payload=scr_payload=None
        else:
            status=operations.painel_dividas_sources_status(id_cliente)
            of_payload=await transport.call(request,'GET',f'/external/open-finance/v1/obrigacoes/{id_cliente}') if status['open_finance_autorizado'] else None
            scr_payload=await transport.call(request,'GET',f'/external/scr/v1/carteira/{id_cliente}') if status['scr_autorizado'] else None
        return changed(request,operations.painel_dividas_evolucao(id_cliente,request.state.correlation,consumidor,of_payload,scr_payload),200)
    @router.post('/api/v1/capacidades/painel-dividas/{id_cliente}/simular',response_model=m.Envelope,tags=['Painel de Dívidas'])
    async def painel_dividas_simular(request:Request,id_cliente:m.Id,body:m.PainelSimulationInput):
        client(request,id_cliente)
        if operations.has_painel_gold_snapshot(id_cliente):
            of_payload=scr_payload=None
        else:
            status=operations.painel_dividas_sources_status(id_cliente)
            of_payload=await transport.call(request,'GET',f'/external/open-finance/v1/obrigacoes/{id_cliente}') if status['open_finance_autorizado'] else None
            scr_payload=await transport.call(request,'GET',f'/external/scr/v1/carteira/{id_cliente}') if status['scr_autorizado'] else None
        return changed(request,operations.simulate_painel_dividas(id_cliente,body,request.state.correlation,of_payload,scr_payload),200)

    return router
