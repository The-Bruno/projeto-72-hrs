"""Rotas do Squad 4 · Ofertas."""
from fastapi import APIRouter, Request
from app import models as m


def build_router(operations, transport, client, changed, client_ip):
    router = APIRouter(tags=['Ofertas'])

    @router.post('/api/v1/capacidades/ofertas/{id_cliente}/decidir', response_model=m.Envelope)
    async def decidir(request: Request, id_cliente: m.Id, body: m.OfferDecisionInput):
        client(request, id_cliente)
        return changed(request, operations.decidir_oferta(id_cliente, body), 200)

    return router
