"""FastAPI: APIs internas, provedores simulados e frontend inline no proxy Colab."""
import asyncio
import base64
import hashlib
import json
import os
import sqlite3
from datetime import timedelta
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException

from app import models as m
from app.core import Context, Core, DomainError, Outcome, require, semantic_catalog
from app.finance import brl, cents, parse_stamp, schedule, stamp
from app.storage.database import PRODUCTS, Store, canonical, insert, row, rows, uid

STATIC=Path(__file__).with_name('static')


def create_app(db_path=None, mode='DEMONSTRACAO', clock=None, backup_path=None):
    arguments=dict(mode=mode,backup_path=backup_path or os.getenv('BANESTES_BACKUP_PATH'))
    if clock:
        arguments['clock']=clock
    store=Store(db_path or os.getenv('BANESTES_DB_PATH','runtime/simulador.db'),**arguments)
    core=Core(store)
    app=FastAPI(title='Banestes Demo • BCB 601, 602 e 603',version='1.0.0',docs_url=None,redoc_url=None)
    app.state.store=store
    app.state.core=core
    app.state.gate=asyncio.Lock()
    responses={status:{'model':m.Envelope,'description':description} for status,description in [(403,'Política/consentimento'),(404,'Recurso ausente'),(409,'Conflito'),(422,'Validação/pro-forma'),(503,'Dados/auditoria indisponíveis')]}

    def sane(body):
        value=dict(body or {})
        if 'chave_pix' in value and value['chave_pix'] not in ('destino.demo@example.invalid','amigo.demo@example.invalid'):
            value['chave_pix']='[CHAVE_NAO_CADASTRADA]'
        return value

    def sane_path(request):
        route=getattr(request.scope.get('route'),'path',None)
        if not route:
            return '[ROTA_NAO_CADASTRADA]'
        for key,value in request.path_params.items():
            if key=='conta_id':
                safe=value if value in ('ACC-01','ACC-02','ACC-03') else '[CONTA_INVALIDA]'
            else:
                try:
                    UUID(str(value));safe=str(value)
                except ValueError:
                    safe='[ID_INVALIDO]'
            route=route.replace('{'+key+'}',safe)
        return route

    async def execute(request, handler, body=None, action='CONSULTA_DOMINIO', technical=False, external=False, idempotent=False):
        payload=body.model_dump() if hasattr(body,'model_dump') else (body or {})
        path_account=request.path_params.get('conta_id')
        account=path_account or payload.get('conta_id') or request.headers.get('X-Conta-ID')
        session=request.headers.get('X-Demo-Session-ID') or store.active()['sessao_id']
        correlation=request.headers.get('X-Correlation-ID') or uid()
        origin='INTERNA'
        if request.url.path.startswith('/external/'):
            origin='EXTERNA_OPEN_FINANCE' if '/open-finance/' in request.url.path else ('EXTERNA_SCR' if '/scr/' in request.url.path else 'EXTERNA_BANCO_SICOOB')
        ctx=Context(store,session,account if account in ('ACC-01','ACC-02','ACC-03') else None,correlation,origin)
        key=request.headers.get('Idempotency-Key')
        fingerprint=hashlib.sha256(canonical(dict(metodo=request.method,rota=request.url.path,conta=account,body=payload)).encode()).hexdigest()

        async def work():
            try:
                try:
                    UUID(session);UUID(correlation)
                except ValueError:
                    ctx.correlation=uid()
                    ctx.session=None
                    raise DomainError(422,'VALIDACAO','Sessão/correlação devem ser UUID válidos.')
                with store.connect() as db:
                    saved_session=row(db,'SELECT * FROM demo_sessoes WHERE sessao_id=?',(session,))
                    require(saved_session,404,'RECURSO_NAO_ENCONTRADO','Sessão não encontrada.')
                    if idempotent:
                        require(key and 1<=len(key)<=128,422,'VALIDACAO','Informe Idempotency-Key de 1 a 128 caracteres.')
                        replay=row(db,'SELECT * FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?',(session,key))
                        if replay:
                            require(replay['request_hash']==fingerprint,409,'IDEMPOTENCIA_CONFLITANTE','Esta chave foi usada com outro pedido.')
                            return JSONResponse(json.loads(replay['response_json']),status_code=replay['response_status'],headers={'Idempotency-Replayed':'true','Cache-Control':'no-store'})
                    require(saved_session['ativa'] or technical or request.url.path=='/api/v1/auditoria/evidencias',409,'SESSAO_ENCERRADA','A demonstração foi reiniciada. Atualize a sessão.')
                    if account:
                        require(account in ('ACC-01','ACC-02','ACC-03'),404,'RECURSO_NAO_ENCONTRADO','Conta fictícia inválida.')
                        require(not request.headers.get('X-Conta-ID') or request.headers['X-Conta-ID']==account,409,'CONTEXTO_DIVERGENTE','Conta do cabeçalho difere do pedido.')
                        core.account(db,ctx)
                if not technical:
                    ctx.event('API_EXTERNA' if external else 'API_INTERNA','INICIADO',{'metodo':request.method,'endpoint':sane_path(request),'request':sane(payload)})
                result=await handler(ctx)
                with store.transaction() as db:
                    if callable(result):
                        result=result(db)
                    status,response=ctx.finish(db,action,result,sane(payload),technical)
                    if not technical:
                        for node in ctx.motor['trilha_arvore']:
                            ctx.event(node['no'],details=node,db=db)
                        cursor=ctx.event('HTTP','FALHOU' if status>=400 else 'CONCLUIDO',{'metodo':request.method,'endpoint':sane_path(request),'status_http':status,'request':sane(payload),'response':response,'evidencia_id':response['auditoria']['evidencia_id'],'raiz':not external or request.method!='GET'},db)
                        response['trace']['ultimo_cursor']=cursor
                    if idempotent:
                        insert(db,'idempotencia_requisicoes',dict(sessao_id=session,chave=key,metodo=request.method,rota=request.url.path,request_hash=fingerprint,response_status=status,response_json=canonical(response),criada_em=stamp()))
                if not technical:
                    store.backup()
                m.Envelope.model_validate(response)
                return JSONResponse(response,status_code=status,headers={'Cache-Control':'no-store','X-Correlation-ID':ctx.correlation})
            except DomainError as exc:
                if ctx.motor['aplicavel']:
                    ctx.motor['resultado']='NEGADO'
                with store.transaction() as db:
                    status,response=ctx.finish(db,action+'_NEGADO',Outcome(exc.data or {},exc.status,exc.code,exc.message),sane(payload))
                    # Sessões inválidas não recebem trace com FK inexistente.
                    if row(db,'SELECT sessao_id FROM demo_sessoes WHERE sessao_id=?',(session,)):
                        ctx.event('HTTP','FALHOU',{'metodo':request.method,'endpoint':sane_path(request),'status_http':status,'request':sane(payload),'response':response,'raiz':not external or request.method!='GET'},db)
                        if idempotent and key and len(key)<=128 and not row(db,'SELECT chave FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?',(session,key)):
                            insert(db,'idempotencia_requisicoes',dict(sessao_id=session,chave=key,metodo=request.method,rota=request.url.path,request_hash=fingerprint,response_status=status,response_json=canonical(response),criada_em=stamp()))
                store.backup()
                return JSONResponse(response,status_code=status,headers={'Cache-Control':'no-store','X-Correlation-ID':ctx.correlation})
            except (sqlite3.Error,OSError):
                with store.connect() as db:
                    status,response=ctx.finish(db,action,Outcome({},503,'AUDITORIA_INDISPONIVEL','A persistência da operação falhou; tente novamente.'),technical=True)
                    response['auditoria']['aplicavel']=True
                return JSONResponse(response,status_code=status,headers={'Cache-Control':'no-store'})
        # Fontes GET não adquirem o lock da operação que as consulta por HTTP ASGI.
        if external and request.method=='GET' or technical:
            return await work()
        async with app.state.gate:
            return await work()

    async def panel(ctx,consumer='APP_PF_BANESTES',refresh=False):
        ctx.consumer=consumer
        with store.connect() as db:
            consent=core.consent(db,ctx,True)
            cached=core.cached_panel(db,ctx)
            if cached and not refresh:
                return cached
            internal=core.source(db,ctx,'CORE_BANESTES')
        sources={'CORE_BANESTES':internal}
        headers={'X-Demo-Session-ID':ctx.session,'X-Conta-ID':ctx.account,'X-Correlation-ID':ctx.correlation,'X-Consentimento-ID':consent['consentimento_id']}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://simulador') as client:
            for source,path in [('OPEN_FINANCE',f'/external/open-finance/v1/contas/{ctx.account}/contratos'),('SCR_BACEN',f'/external/scr/v1/clientes/{ctx.account}/operacoes')]:
                response=await client.get(path,headers=headers)
                document=response.json()
                with store.connect() as db:
                    event=row(db,"SELECT evento_id FROM trace_eventos WHERE correlation_id=? AND origem_api=? AND etapa='HTTP' ORDER BY sequencia DESC LIMIT 1",(ctx.correlation,document['meta']['origem_api']))
                ctx.external.append(dict(evento_id=event['evento_id'] if event else None,correlation_id=ctx.correlation,origem_api=document['meta']['origem_api'],metodo='GET',endpoint=path,status_http=response.status_code,duracao_ms=document['meta']['duracao_ms'],evidencia_id=document['auditoria']['evidencia_id']))
                if response.status_code!=200:
                    failure=DomainError(503,'FONTE_INDISPONIVEL','Não foi possível consolidar todas as fontes. Nenhum crédito será aprovado.')
                    sources[source]={'_http_status':response.status_code,'resposta':document}
                    core.record_pipeline_failure(ctx,sources,failure)
                    raise failure
                sources[source]=document['dados']
        return core.pipeline(ctx,sources)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        async def rejected(ctx):
            raise DomainError(422,'VALIDACAO','Revise os campos obrigatórios, tipos e valores do pedido.')
        # Não guardar input/extra arbitrário presente no erro Pydantic.
        return await execute(request,rejected,action='VALIDACAO')

    @app.exception_handler(HTTPException)
    async def http_error(request,exc):
        async def rejected(ctx):
            raise DomainError(exc.status_code,'RECURSO_NAO_ENCONTRADO','Recurso não encontrado ou método não permitido.')
        return await execute(request,rejected,action='HTTP')

    @app.exception_handler(Exception)
    async def internal_error(request,exc):
        async def rejected(ctx):
            raise DomainError(500,'ERRO_INTERNO','Falha inesperada. Use a correlação para diagnóstico.')
        return await execute(request,rejected,action='ERRO_INTERNO')

    @app.get('/',response_class=HTMLResponse,include_in_schema=False)
    async def index():
        html=(STATIC/'index.html').read_text(encoding='utf-8')
        for name,mime in [('fundo-desktop.jpg','image/jpeg'),('fundo-app-menina.png','image/png'),('logo-app.png','image/png'),('logo-app-banestes.png','image/png'),('logo-sicoob.png','image/png')]:
            html=html.replace('{{'+name+'}}','data:'+mime+';base64,'+base64.b64encode((STATIC/name).read_bytes()).decode())
        css=(STATIC/'style.css').read_text(encoding='utf-8')
        css=css.replace('{{NUNITO_FONT}}','data:font/ttf;base64,'+base64.b64encode((STATIC/'nunito.ttf').read_bytes()).decode())
        html=html.replace('{{CSS}}',css)
        chart=(STATIC/'chart.umd.js').read_text(encoding='utf-8') if (STATIC/'chart.umd.js').exists() else ''
        html=html.replace('{{CHART}}',chart.replace('</script','<\\/script')).replace('{{JS}}',(STATIC/'app.js').read_text(encoding='utf-8'))
        return HTMLResponse(html,headers={'Cache-Control':'no-store'})

    @app.get('/docs',include_in_schema=False)
    async def docs():
        return get_swagger_ui_html(openapi_url='openapi.json',title=app.title)

    @app.get('/api/v1/saude',response_model=m.Envelope)
    async def health(request:Request):
        async def run(ctx):return {'status':'ok','schema_versao':1,'contrato_versao':'1.0.0'}
        return await execute(request,run,technical=True)

    @app.get('/api/v1/demo/estado',response_model=m.Envelope)
    async def state(request:Request):
        async def run(ctx):
            return store.active() | dict(conta_padrao='ACC-01',ultimo_backup_em=store.last_backup,backup_status=store.backup_status)
        return await execute(request,run,technical=True)

    @app.get('/api/v1/contas',response_model=m.Envelope,responses=responses)
    async def accounts(request:Request):
        async def run(ctx):
            return lambda db:{'itens':[core.summary(a) for a in rows(db,'SELECT * FROM contas WHERE sessao_id=? ORDER BY conta_id',(ctx.session,))]}
        return await execute(request,run)

    @app.post('/api/v1/sessao/entrar',response_model=m.Envelope,responses=responses)
    async def enter(request:Request,body:m.Enter):
        async def run(ctx):return lambda db:dict(conta=core.summary(core.account(db,ctx)),preferencias_pendentes=core.preferences(db,ctx)['versao']==0)
        return await execute(request,run,body,action='SESSAO_ENTRADA')

    @app.get('/api/v1/consentimentos/ofertas/{conta_id}',response_model=m.Envelope,responses=responses)
    async def preferences(request:Request,conta_id:m.Account):
        async def run(ctx):return lambda db:core.preferences(db,ctx)
        return await execute(request,run)

    @app.put('/api/v1/consentimentos/ofertas/{conta_id}',response_model=m.Envelope,responses=responses)
    async def save_preferences(request:Request,conta_id:m.Account,body:m.Preferences):
        async def run(ctx):return lambda db:core.save_preferences(db,ctx,body.model_dump())
        return await execute(request,run,body,action='CONSENTIMENTO_OFERTAS_SALVO')

    @app.get('/api/v1/consentimentos/open-finance/{conta_id}',response_model=m.Envelope,responses=responses)
    async def of_consent(request:Request,conta_id:m.Account):
        async def run(ctx):return lambda db:core.consent(db,ctx)
        return await execute(request,run)

    @app.post('/api/v1/consentimentos/open-finance/{conta_id}',response_model=m.Envelope,responses=responses)
    async def save_of(request:Request,conta_id:m.Account,body:m.Consent):
        async def run(ctx):return lambda db:core.save_consent(db,ctx,body.autorizar,body.versao_esperada)
        return await execute(request,run,body,action='CONSENTIMENTO_OF_AUTORIZADO' if body.autorizar else 'CONSENTIMENTO_OF_RECUSADO')

    @app.delete('/api/v1/consentimentos/open-finance/{conta_id}',response_model=m.Envelope,responses=responses)
    async def revoke_of(request:Request,conta_id:m.Account,versao_esperada:int=Query(ge=0)):
        async def run(ctx):return lambda db:core.save_consent(db,ctx,False,versao_esperada,True)
        return await execute(request,run,action='CONSENTIMENTO_OF_REVOGADO')

    @app.get('/api/v1/capacidades/painel-dividas/catalogo/semantico',response_model=m.Envelope,responses=responses)
    async def catalog(request:Request,versao:str='SEM-1'):
        async def run(ctx):
            require(versao=='SEM-1',404,'RECURSO_NAO_ENCONTRADO','Versão semântica não encontrada.')
            return semantic_catalog()
        return await execute(request,run)

    @app.get('/api/v1/capacidades/painel-dividas/{conta_id}',response_model=m.Envelope,responses=responses)
    async def debt_panel(request:Request,conta_id:m.Account,consumidor:m.Consumer,reprocessar:bool=False):
        async def run(ctx):return await panel(ctx,consumidor,reprocessar)
        return await execute(request,run,action='PAINEL_CONSULTADO')

    @app.get('/api/v1/motor/regras',response_model=m.Envelope,responses=responses)
    async def rules(request:Request,versao:str|None=None):
        async def run(ctx):
            def get(db):
                version,values=store.rules(db)
                require(not versao or versao==version,404,'RECURSO_NAO_ENCONTRADO','Versão de regras não encontrada.')
                return dict(versao=version,parametros=values,produtos=rows(db,'SELECT * FROM produtos_credito'),matriz_fit=rows(db,'SELECT * FROM matriz_fit_produto'),carencia_pix_referencia_horas=24,carencia_pix_efetiva_horas=0 if store.mode=='DEMONSTRACAO' else 24,simplificacoes=['POLITICA_DEMONSTRATIVA'])
            return get
        return await execute(request,run)

    @app.post('/api/v1/emprestimos/simular',response_model=m.Envelope,responses=responses)
    async def simulate(request:Request,body:m.Simulation):
        async def run(ctx):
            with store.connect() as db:core.governance(db,ctx,body.modalidade,body.canal)
            consolidated=await panel(ctx,'MOTOR_CREDITO_RISCO')
            return lambda db:core.simulation(db,ctx,body.model_dump(),consolidated)
        return await execute(request,run,body,action='CREDITO_SIMULADO')

    @app.post('/api/v1/emprestimos/contratar',response_model=m.Envelope,status_code=201,responses=responses)
    async def contract(request:Request,body:m.Contract):
        async def run(ctx):
            with store.connect() as db:
                saved=core.get_simulation(db,ctx,body.simulacao_id)
                core.governance(db,ctx,saved['produto_id'],saved['canal'])
            consolidated=await panel(ctx,'MOTOR_CREDITO_RISCO')
            return lambda db:Outcome(core.contract(db,ctx,body.model_dump(),consolidated),201)
        return await execute(request,run,body,action='CREDITO_CONTRATADO',idempotent=True)

    @app.get('/api/v1/emprestimos/contratos/{contrato_id}/parcelas',response_model=m.Envelope,responses=responses)
    async def installments(request:Request,contrato_id:str):
        async def run(ctx):
            def get(db):
                saved=row(db,'SELECT * FROM contratos_credito WHERE contrato_id=? AND sessao_id=? AND conta_id=?',(contrato_id,ctx.session,ctx.account))
                require(saved,404,'RECURSO_NAO_ENCONTRADO','Contrato não encontrado para esta conta.')
                return dict(contrato_id=contrato_id,parcelas=[core.parcel_dto(r) for r in rows(db,'SELECT * FROM parcelas_credito WHERE contrato_id=? ORDER BY numero',(contrato_id,))],custo_total_simulado_brl=brl(saved['custo_total_centavos']))
            return get
        return await execute(request,run)

    @app.get('/api/v1/emprestimos/{conta_id}',response_model=m.Envelope,responses=responses)
    async def contracts(request:Request,conta_id:m.Account,instituicao:str='TODAS'):
        async def run(ctx):
            require(instituicao in ('TODAS','BANESTES','SICOOB'),422,'VALIDACAO','Instituição inválida.')
            return lambda db:{'itens':[core.contract_dto(c) for c in rows(db,'SELECT * FROM contratos_credito WHERE sessao_id=? AND conta_id=?',(ctx.session,ctx.account)) if instituicao=='TODAS' or c['instituicao_id']==instituicao]}
        return await execute(request,run)

    @app.post('/api/v1/ofertas/disparar',response_model=m.Envelope,responses=responses)
    async def offer(request:Request,body:m.Offer):
        async def run(ctx):
            with store.connect() as db:core.governance(db,ctx,body.modalidade,'OFERTA_ATIVA')
            consolidated=await panel(ctx,'CRM_OFERTAS_602')
            def send(db):
                if body.valor_brl is not None:
                    result=core.simulation(db,ctx,dict(body.model_dump(),canal='OFERTA_ATIVA'),consolidated)
                    failure=(result.code,result.message,result.status) if result.code else None
                else:failure=core.evaluate(db,ctx,body.modalidade,consolidated)
                offer_id=uid();created=stamp()
                insert(db,'ofertas_eventos',dict(oferta_id=offer_id,sessao_id=ctx.session,conta_id=ctx.account,produto_id=body.modalidade,produto_versao='PROD-1',resultado='BLOQUEADA' if failure else 'PERMITIDA',motivo=failure[1] if failure else 'Oferta autorizada; crédito sujeito à simulação.',motor_json=canonical(ctx.motor),criada_em=created,correlation_id=ctx.correlation))
                if failure:return Outcome({'oferta_id':offer_id,'permitida':False},failure[2],failure[0],failure[1])
                return dict(oferta_id=offer_id,permitida=True,notificacao=dict(oferta_id=offer_id,modalidade=body.modalidade,titulo=PRODUCTS[body.modalidade][0],mensagem='Oferta autorizada. Crédito sujeito à avaliação e simulação.',criada_em=created,lida_em=None))
            return send
        return await execute(request,run,body,action='OFERTA_AVALIADA')

    @app.get('/api/v1/notificacoes/{conta_id}',response_model=m.Envelope,responses=responses)
    async def notifications(request:Request,conta_id:m.Account,limite:int=Query(20,ge=1,le=100)):
        async def run(ctx):return lambda db:{'itens':[dict(oferta_id=r['oferta_id'],modalidade=r['produto_id'],titulo=PRODUCTS[r['produto_id']][0],mensagem=r['motivo'],criada_em=r['criada_em'],lida_em=r['lida_em']) for r in rows(db,'SELECT * FROM ofertas_eventos WHERE sessao_id=? AND conta_id=? AND resultado=? ORDER BY criada_em DESC LIMIT ?',(ctx.session,ctx.account,'PERMITIDA',limite))]}
        return await execute(request,run)

    @app.patch('/api/v1/notificacoes/{conta_id}/{oferta_id}/lida',response_model=m.Envelope,responses=responses)
    async def read_notification(request:Request,conta_id:m.Account,oferta_id:str):
        async def run(ctx):
            def read(db):
                require(row(db,'SELECT * FROM ofertas_eventos WHERE oferta_id=? AND sessao_id=? AND conta_id=?',(oferta_id,ctx.session,ctx.account)),404,'RECURSO_NAO_ENCONTRADO','Notificação não encontrada.')
                db.execute('UPDATE ofertas_eventos SET lida_em=COALESCE(lida_em,?) WHERE oferta_id=?',(stamp(),oferta_id))
                return row(db,'SELECT oferta_id,lida_em FROM ofertas_eventos WHERE oferta_id=?',(oferta_id,))
            return read
        return await execute(request,run)

    @app.post('/api/v1/pix/destinatarios/consultar',response_model=m.Envelope,responses=responses)
    async def pix_query(request:Request,body:m.PixQuery):
        async def run(ctx):
            def query(db):
                recipient=row(db,'SELECT * FROM pix_destinatarios WHERE chave_ficticia=?',(body.chave_pix,))
                require(recipient,404,'RECURSO_NAO_ENCONTRADO','Chave fictícia não cadastrada. Use os exemplos da tela.')
                key=uid();expiry=stamp(store.clock()+timedelta(minutes=10))
                insert(db,'pix_consultas',dict(consulta_id=key,sessao_id=ctx.session,conta_id=ctx.account,destinatario_id=recipient['destinatario_id'],valor_centavos=cents(body.valor_brl),criada_em=stamp(),expira_em=expiry,correlation_id=ctx.correlation))
                return dict(consulta_id=key,destinatario=recipient,valor_brl=float(body.valor_brl),confirmado=False,expira_em=expiry)
            return query
        return await execute(request,run,body,action='PIX_CONSULTADO')

    @app.post('/api/v1/pix/destinatarios/confirmar',response_model=m.Envelope,responses=responses)
    async def pix_recipient(request:Request,body:m.PixRecipient):
        async def run(ctx):
            def confirm(db):
                core.pix_consultation(db,ctx,body.consulta_id)
                db.execute('UPDATE pix_consultas SET confirmada_em=COALESCE(confirmada_em,?) WHERE consulta_id=?',(stamp(),body.consulta_id))
                return dict(consulta_id=body.consulta_id,confirmado=True)
            return confirm
        return await execute(request,run,body,action='PIX_DESTINATARIO_CONFIRMADO')

    @app.get('/api/v1/pix/{consulta_id}/formas-pagamento',response_model=m.Envelope,responses=responses)
    async def pix_forms(request:Request,consulta_id:str):
        async def run(ctx):
            with store.connect() as db:
                core.pix_consultation(db,ctx,consulta_id,True)
                account=core.account(db,ctx);preferences=core.preferences(db,ctx)
                eligible=preferences['ofertas_credito_pix'] and preferences['modalidades']['CREDITO_PESSOAL'] and bool(preferences['pix_eficaz_em']) and parse_stamp(preferences['pix_eficaz_em'])<=store.clock()
            forms=[dict(tipo='SALDO',disponivel=True,saldo_brl=brl(account['saldo_centavos']))]
            reason='Sem autorização específica eficaz ou dados para crédito.'
            if eligible:
                try:
                    with store.connect() as db:core.governance(db,ctx,'CREDITO_PESSOAL','PIX')
                    consolidated=await panel(ctx,'MOTOR_CREDITO_RISCO')
                    with store.connect() as db:failure=core.evaluate(db,ctx,'CREDITO_PESSOAL',consolidated)
                    if not failure:forms.append(dict(tipo='CREDITO',disponivel=True,exige_simulacao=True));reason=None
                    else:reason=failure[1]
                except DomainError as exc:reason=exc.message
            return dict(consulta_id=consulta_id,destinatario_confirmado=True,formas=forms,credito_omitido_motivo=reason,carencia_efetiva_horas=preferences['carencia_efetiva_horas'],carencia_referencia_horas=24,modo=store.mode)
        return await execute(request,run,action='PIX_FORMAS_CONSULTADAS')

    @app.post('/api/v1/pix/confirmar',response_model=m.Envelope,status_code=201,responses=responses)
    async def pix_payment(request:Request,body:m.PixPayment):
        async def run(ctx):
            consolidated=None
            if body.forma_pagamento=='CREDITO':
                with store.connect() as db:core.governance(db,ctx,'CREDITO_PESSOAL','PIX')
                consolidated=await panel(ctx,'MOTOR_CREDITO_RISCO')
            return lambda db:core.pix_pay(db,ctx,body.model_dump(),consolidated)
        return await execute(request,run,body,action='PIX_CONFIRMADO',idempotent=True)

    async def external_source(request,source):
        async def run(ctx):
            def read(db):
                consent=core.consent(db,ctx,True)
                require(request.headers.get('X-Consentimento-ID')==consent['consentimento_id'],403,'CONSENTIMENTO_OF_AUSENTE','Identificador de consentimento inválido.')
                return core.source(db,ctx,source)
            return read
        return await execute(request,run,action='CONSULTA_'+source,external=True)

    @app.get('/external/open-finance/v1/contas/{conta_id}/contratos',response_model=m.Envelope,responses=responses,tags=['Externa — Open Finance'])
    async def open_finance(request:Request,conta_id:m.Account):return await external_source(request,'OPEN_FINANCE')

    @app.get('/external/scr/v1/clientes/{conta_id}/operacoes',response_model=m.Envelope,responses=responses,tags=['Externa — SCR'])
    async def scr(request:Request,conta_id:m.Account):return await external_source(request,'SCR_BACEN')

    @app.post('/external/banco-externo/v1/emprestimos/contratar',response_model=m.Envelope,status_code=201,responses=responses,tags=['Externa — Banco Sicoob'])
    async def external_loan(request:Request,body:m.ExternalLoan):
        async def run(ctx):
            def create(db):
                core.account(db,ctx)
                cron=schedule(cents(body.valor_brl),'0',body.prazo_meses,store.clock())
                contract=core.create_contract(db,ctx,'CREDITO_PESSOAL',cents(body.valor_brl),cron,'0','SICOOB')
                revision=row(db,'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?',(ctx.session,))['revisao_dados']
                return Outcome(dict(contrato=contract,parcela_mensal_brl=contract['parcela_mensal_brl'],revisao_dados=revision,refletido_em=['OPEN_FINANCE','SCR_BACEN'],politica='SIMULADOR_EXTERNO_SEM_MOTOR_BANESTES'),201)
            return create
        return await execute(request,run,body,action='EMPRESTIMO_EXTERNO_CONTRATADO',external=True,idempotent=True)

    @app.get('/api/v1/auditoria/evidencias',response_model=m.Envelope,responses=responses)
    async def audit(request:Request,sessao_id:str|None=None,conta_id:str|None=None,correlation_id:str|None=None,acao:str|None=None,apos_sequencia:int=Query(0,ge=0),limite:int=Query(20,ge=1,le=100)):
        async def run(ctx):
            def get(db):
                watermark=db.execute('SELECT COALESCE(MAX(sequencia),0) FROM audit_evidencias').fetchone()[0]
                filters=['sequencia>?','sequencia<=?'];args=[apos_sequencia,watermark]
                for field,value in [('sessao_id',sessao_id),('conta_id',conta_id),('correlation_id',correlation_id),('acao',acao)]:
                    if value:filters.append(field+'=?');args.append(value)
                items=rows(db,'SELECT * FROM audit_evidencias WHERE '+' AND '.join(filters)+' ORDER BY sequencia LIMIT ?',(*args,limite))
                return dict(itens=items,proximo_cursor=items[-1]['sequencia'] if items else apos_sequencia,watermark=watermark)
            return get
        return await execute(request,run,action='AUDITORIA_CONSULTADA')

    @app.get('/api/v1/observabilidade/eventos',response_model=m.Envelope,responses=responses)
    async def events(request:Request,correlation_id:str,apos_sequencia:int=Query(0,ge=0),limite:int=Query(100,ge=1,le=500)):
        async def run(ctx):
            with store.connect() as db:
                items=rows(db,'SELECT * FROM trace_eventos WHERE sessao_id=? AND correlation_id=? AND sequencia>? ORDER BY sequencia LIMIT ?',(ctx.session,correlation_id,apos_sequencia,limite))
                for item in items:item['detalhes']=json.loads(item.pop('detalhes_json'))
                final=row(db,"SELECT evento_id FROM trace_eventos WHERE sessao_id=? AND correlation_id=? AND etapa='HTTP' AND json_extract(detalhes_json,'$.raiz')=1 ORDER BY sequencia DESC LIMIT 1",(ctx.session,correlation_id))
                return dict(itens=items,proximo_cursor=items[-1]['sequencia'] if items else apos_sequencia,finalizado=bool(final))
        return await execute(request,run,technical=True)

    @app.post('/api/v1/demo/reset',response_model=m.Envelope,responses=responses)
    async def reset(request:Request,body:m.Reset):
        async def run(ctx):
            def restart(db):
                db.execute('UPDATE demo_sessoes SET ativa=0,encerrada_em=? WHERE sessao_id=?',(stamp(),ctx.session))
                new=store.seed_session(db)
                return dict(sessao_anterior_id=ctx.session,nova_sessao_id=new,preservou_evidencias=True)
            return restart
        return await execute(request,run,body,action='DEMO_RESET',idempotent=True)

    def openapi_30():
        if app.openapi_schema:return app.openapi_schema
        schema=get_openapi(title=app.title,version=app.version,openapi_version='3.0.3',routes=app.routes)
        def convert(value):
            if isinstance(value,list):return [convert(v) for v in value]
            if not isinstance(value,dict):return value
            value={k:convert(v) for k,v in value.items()}
            # OpenAPI 3.0 has no propertyNames keyword; retain the enum-keyed
            # map contract as explicit properties instead of dropping validation.
            if 'propertyNames' in value:
                names=value.pop('propertyNames')['enum']
                item_schema=value.get('additionalProperties',{})
                value['properties']={name:dict(item_schema) for name in names}
                value['additionalProperties']=False
            for boundary,base in [('exclusiveMinimum','minimum'),('exclusiveMaximum','maximum')]:
                if boundary in value and not isinstance(value[boundary],bool):
                    value[base]=value[boundary]
                    value[boundary]=True
            if 'const' in value:value['enum']=[value.pop('const')]
            if 'anyOf' in value:
                alternatives=value['anyOf'];non_null=[v for v in alternatives if v.get('type')!='null']
                if len(non_null)!=len(alternatives):
                    value['nullable']=True
                    value.pop('anyOf')
                    if len(non_null)==1:value.update(non_null[0])
                    else:value['anyOf']=non_null
            return value
        from app.api_documentation import enrich_openapi
        app.openapi_schema=enrich_openapi(convert(schema),app.routes)
        return app.openapi_schema
    app.openapi=openapi_30
    return app
