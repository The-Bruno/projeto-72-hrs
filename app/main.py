"""Simulador Banestes: vinte e sete operações internas, cinco externas simuladas e três técnicas, em uma porta."""
import os
import sqlite3
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Request, Query
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from starlette.exceptions import HTTPException
from starlette.middleware.gzip import GZipMiddleware
from app import models as m
from app.database import Database
from app.operations import Operations, BusinessError, require
from app.http import LocalHTTP, Trace, install_capture, response
from app.modalidades import register_modalidades
from app.nucleo.cenarios import CENARIOS
from app.squads import register_squads
from app.web.rendering import render_page

def create_app(db_path=None,backup_path=None,internal_base_url=None,cenarios=None):
    if cenarios is None:cenarios=os.getenv('BANESTES_CENARIOS')=='1'
    database=Database(db_path or os.getenv('BANESTES_DB_PATH','runtime/simulador.db'),backup_path or os.getenv('BANESTES_BACKUP_PATH'),cenarios)
    operations=Operations(database)
    transport=LocalHTTP(internal_base_url or os.getenv('BANESTES_INTERNAL_BASE_URL','http://127.0.0.1:8000'))
    @asynccontextmanager
    async def lifespan(app):
        await transport.open()
        try:yield
        finally:await transport.close()
    errors={status:{'model':m.Envelope,'description':'Erro do núcleo bancário simples'} for status in (403,404,405,409,422,500,503)}
    app=FastAPI(title='Banestes • Núcleo bancário simples',version='2.0.0',docs_url=None,redoc_url=None,lifespan=lifespan,responses=errors)
    app.state.database=database;app.state.operations=operations;app.state.trace=Trace();app.state.transport=transport
    install_capture(app)
    app.add_middleware(GZipMiddleware,minimum_size=1000)

    def client(request,target=None):
        raw=request.headers.get('X-Cliente-ID')
        require(raw and raw.isdigit() and 0<int(raw)<=2147483647,403,'CONTEXTO_AUSENTE','Selecione um cliente demonstrativo.')
        value=int(raw);require(target is None or target==value,403,'TITULAR_DIVERGENTE','O recurso não pertence ao cliente selecionado.')
        request.state.client=value
        return value

    def changed(request,data,status=201):
        try:database.backup()
        except (OSError,sqlite3.Error):request.app.state.backup_status='FALHOU'
        return response(request,data,status)

    def client_ip(request):
        forwarded=request.headers.get('X-Forwarded-For')
        if forwarded:return forwarded.split(',')[0].strip()
        return request.client.host if request.client else '127.0.0.1'

    @app.exception_handler(BusinessError)
    async def domain_error(request,exc):return response(request,status=exc.status,error={'codigo':exc.code,'mensagem':exc.message})
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):return response(request,status=422,error={'codigo':'VALIDACAO','mensagem':'Revise tipos, campos obrigatórios e valores. Use reais com duas casas decimais.'})
    @app.exception_handler(HTTPException)
    async def http_error(request,exc):return response(request,status=exc.status_code,error={'codigo':'HTTP','mensagem':'Recurso ausente ou método não disponível nesta base.'})
    @app.exception_handler(sqlite3.Error)
    async def persistence_error(request,exc):return response(request,status=503,error={'codigo':'PERSISTENCIA_INDISPONIVEL','mensagem':'Falha de persistência; nenhuma movimentação parcial foi confirmada.'})

    @app.get('/',include_in_schema=False)
    async def index():return render_page()
    @app.get('/docs',include_in_schema=False)
    async def docs():return get_swagger_ui_html(openapi_url='openapi.json',title=app.title)

    @app.get('/api/v1/clientes',response_model=m.Envelope,tags=['Clientes'])
    async def clients(request:Request):return response(request,operations.clients())
    @app.get('/api/v1/clientes/{id_cliente}',response_model=m.Envelope,tags=['Clientes'])
    async def client_details(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.client_details(id_cliente))
    @app.get('/api/v1/clientes/{id_cliente}/dados-profissionais',response_model=m.Envelope,tags=['Clientes'])
    async def professional_data(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.professional_data(id_cliente))
    @app.get('/api/v1/clientes/{id_cliente}/restituicao-ir',response_model=m.Envelope,tags=['Clientes'])
    async def tax_refund(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        operations.require_external_authorization(id_cliente,'RECEITA_IRPF')
        return response(request,await transport.call(request,'GET',f'/external/receita/v1/irpf/{id_cliente}'))
    @app.get('/external/receita/v1/irpf/{id_cliente}',response_model=m.Envelope,tags=['Integrações Externas'])
    async def external_receita_irpf(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.tax_refund(id_cliente))
    @app.get('/api/v1/clientes/{id_cliente}/contas',response_model=m.Envelope,tags=['Contas'])
    async def accounts(request:Request,id_cliente:m.Id):
        client(request,id_cliente)
        return response(request,operations.accounts(id_cliente))
    @app.post('/api/v1/sessao/entrar',response_model=m.Envelope,tags=['Entrada'])
    async def enter(request:Request,body:m.Enter):
        request.state.client=body.id_cliente
        person=await transport.call(request,'GET',f'/api/v1/clientes/{body.id_cliente}')
        require(person['status_cadastro']=='ATIVO',409,'CLIENTE_INATIVO','O cadastro não está ativo.')
        prefs=await transport.call(request,'GET',f'/api/v1/clientes/{body.id_cliente}/preferencias-ofertas')
        selected=operations.default_account(body.id_cliente,body.id_conta)
        return response(request,{
            'cliente':person,
            'contas':[selected] if selected else [],
            'conta_selecionada':selected,
            'id_conta_selecionada':selected['id_conta'] if selected else None,
            'preferencias_ofertas_pendentes':prefs['pendente_configuracao_inicial'],
            'credito_no_pix_autorizado':prefs['credito_no_pix_autorizado'],
        })
    @app.get('/api/v1/contas/{id_conta}',response_model=m.Envelope,tags=['Contas'])
    async def account_details(request:Request,id_conta:m.Id):return response(request,operations.account_details(id_conta,client(request)))
    @app.get('/api/v1/contas/{id_conta}/extrato',response_model=m.Envelope,tags=['Contas'])
    async def statement(request:Request,id_conta:m.Id,limite:Annotated[int,Query(ge=1,le=100)]=50):return response(request,operations.statement(id_conta,client(request),limite))
    @app.get('/api/v1/contas/{id_conta}/chaves-pix',response_model=m.Envelope,tags=['Pix'])
    async def keys(request:Request,id_conta:m.Id):return response(request,operations.keys(id_conta,client(request)))
    register_squads(app,operations,transport,client,changed,client_ip)
    register_modalidades(app,operations,transport,client,changed)
    @app.get('/api/v1/saude',response_model=m.Envelope,tags=['Demo'])
    async def health(request:Request):return response(request,{'status':'ok','versao':'1.0'})
    @app.get('/api/v1/demo/relogio',response_model=m.Envelope,tags=['Demo'])
    async def demo_clock(request:Request):return response(request,operations.demo_clock())
    @app.post('/api/v1/demo/relogio/avancar',response_model=m.Envelope,tags=['Demo'])
    async def advance_demo_clock(request:Request,body:m.AdvanceClockInput):return response(request,operations.advance_demo_clock(body.horas))
    @app.get('/api/v1/demo/regras',response_model=m.Envelope,tags=['Demo'])
    async def rules(request:Request):return response(request,operations.rules())
    @app.get('/api/v1/demo/cenarios',response_model=m.Envelope,tags=['Demo'])
    async def scenarios(request:Request):return response(request,{'ativos':database.cenarios,'itens':CENARIOS})
    @app.post('/api/v1/demo/reset',response_model=m.Envelope,tags=['Demo'])
    async def reset(request:Request,body:m.Reset):
        require(body.confirmar,422,'CONFIRMACAO_NECESSARIA','Confirme o reinício da demonstração.')
        database.reset();app.state.trace.clear()
        try:database.backup()
        except (OSError,sqlite3.Error):app.state.backup_status='FALHOU'
        return response(request,{'reiniciado':True,'relogio':operations.demo_clock()})
    @app.get('/api/v1/observabilidade/interacoes/{interacao_id}/chamadas',response_model=m.Envelope,tags=['Observabilidade'])
    async def trace(request:Request,interacao_id:str,apos_cursor:Annotated[int,Query(ge=0)]=0):return response(request,app.state.trace.read(interacao_id,apos_cursor))

    def openapi():
        if app.openapi_schema:return app.openapi_schema
        schema=get_openapi(title=app.title,version=app.version,openapi_version='3.0.3',routes=app.routes)
        def convert(value):
            if isinstance(value,list):return [convert(v) for v in value]
            if not isinstance(value,dict):return value
            value={k:convert(v) for k,v in value.items()}
            for boundary,base in [('exclusiveMinimum','minimum'),('exclusiveMaximum','maximum')]:
                if boundary in value and type(value[boundary]) is not bool:value[base]=value[boundary];value[boundary]=True
            if 'const' in value:value['enum']=[value.pop('const')]
            if 'anyOf' in value:
                alternatives=[v for v in value['anyOf'] if v.get('type')!='null']
                if len(alternatives)!=len(value['anyOf']):
                    value.pop('anyOf');value['nullable']=True
                    if len(alternatives)==1:value.update(alternatives[0])
                    else:value['anyOf']=alternatives
            return value
        app.openapi_schema=convert(schema)
        return app.openapi_schema
    app.openapi=openapi
    return app
