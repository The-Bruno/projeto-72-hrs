"""Rotas técnicas: exportações não são eventos regulatórios."""
from fastapi import APIRouter, Request
from fastapi.responses import Response
from app.api.dependencies import get_services
from app.api.responses import responses
from app.infrastructure.http.execution import execute
from app.modules.documentacao.schemas import Envelope, ExportarCenarios, RespostaFluxograma
from app.modules.documentacao.grafos import inventario

router=APIRouter(tags=['Documentação didática'])


@router.get('/api/v1/documentacao/contratos',response_model=Envelope,name='documentacao_contratos')
async def contratos(request:Request):
    async def consultar(ctx):return dict(operacoes=inventario(request.app.openapi()))
    return await execute(request,consultar,technical=True,internal=True,callers=('documentacao',))


@router.get('/api/v1/documentacao/cenarios',response_model=Envelope,responses=responses,name='documentacao_catalogo')
async def cenarios(request:Request,versao_catalogo:str|None=None):
    return await execute(request,lambda ctx:get_services(request).documentacao.listar(ctx,versao_catalogo),technical=True)


@router.get('/api/v1/documentacao/cenarios/{cenario_id}/fluxograma',response_model=RespostaFluxograma,responses=responses,name='documentacao_fluxograma')
async def fluxograma(request:Request,cenario_id:str,modalidade:str|None=None,
                     versao_catalogo:str|None=None,versao_politica:str|None=None):
    return await execute(request,lambda ctx:get_services(request).documentacao.montar(ctx,cenario_id,modalidade,
        versao_catalogo,versao_politica),technical=True)


@router.post('/api/v1/documentacao/cenarios/pdf',response_class=Response,name='documentacao_pdf',
    responses={**responses,200:dict(description='PDF vetorial A3 paisagem',content={'application/pdf':{'schema':{'type':'string','format':'binary'}}})})
async def pdf(request:Request,body:ExportarCenarios):
    data=None
    async def gerar(ctx):
        nonlocal data
        data=await get_services(request).documentacao.exportar(ctx,body)
        return dict(formato_pagina='A3_PAISAGEM',cenarios=len(body.cenario_ids),bytes=len(data))
    result=await execute(request,gerar,body,technical=True)
    if result.status_code>=400:return result
    return Response(data,media_type='application/pdf',headers={'Cache-Control':'no-store',
        'Content-Disposition':'attachment; filename="fluxogramas-cenarios.pdf"'})
