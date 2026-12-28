"""Rotas do s2_perfil."""
from fastapi import APIRouter, Request
from app import models as m
from app.http import response
from app.operations import BusinessError


def build_router(operations, transport, client, changed, client_ip):
    router = APIRouter()

    @router.get('/api/v1/modalidades-emprestimo',response_model=m.Envelope,tags=['Empréstimos'])
    async def list_loan_modalities(request:Request):
        client(request)
        return response(request,operations.catalog_loan_modalities())
    @router.get('/api/v1/clientes/{id_cliente}/modalidades-emprestimo/{codigo}/elegibilidade',response_model=m.Envelope,tags=['Empréstimos'])
    async def loan_modality_eligibility(request:Request,id_cliente:m.Id,codigo:str):
        client(request,id_cliente)
        operations.get_modality(codigo)
        if codigo=='SAQUE_FGTS':
            operations.require_external_authorization(id_cliente,'CAIXA_FGTS')
            fgts_data=await transport.call(request,'GET',f'/api/v1/clientes/{id_cliente}/fgts')
            return response(request,operations.loan_modality_eligibility(codigo,fgts_data=fgts_data))
        if codigo=='ANTECIPACAO_CREDITO':
            operations.require_external_authorization(id_cliente,'RECEITA_IRPF')
            try:prof=await transport.call(request,'GET',f'/api/v1/clientes/{id_cliente}/dados-profissionais')
            except BusinessError as exc:
                if exc.code=='DADOS_PROFISSIONAIS_AUSENTES':prof=None
                else:raise
            ir_data=await transport.call(request,'GET',f'/api/v1/clientes/{id_cliente}/restituicao-ir')
            return response(request,operations.loan_modality_eligibility(codigo,prof=prof,ir_data=ir_data))
        try:prof=await transport.call(request,'GET',f'/api/v1/clientes/{id_cliente}/dados-profissionais')
        except BusinessError as exc:
            if exc.code=='DADOS_PROFISSIONAIS_AUSENTES':prof=None
            else:raise
        return response(request,operations.loan_modality_eligibility(codigo,prof=prof))

    @router.get('/api/v1/capacidades/avaliacao/{id_cliente}',response_model=m.Envelope,tags=['Perfil do cliente'])
    async def avaliacao(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return changed(request,operations.avaliar_cliente(id_cliente),200)

    return router
