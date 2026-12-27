"""Execução HTTP: exclusão raiz, unidade de trabalho, auditoria e replay."""
import asyncio, hashlib, json, sqlite3, time
from uuid import UUID
from fastapi.responses import JSONResponse
from app.shared.contracts import Envelope
from app.api.audit_policy import is_technical_operation
from app.infrastructure.idempotency import repository as idem
from app.infrastructure.demo import repository as sessions
from app.infrastructure.http.context import Context, Outcome
from app.infrastructure.http.runtime import current, publico, uuid_valido, origem_api
from app.shared.errors import DomainError, require
from app.shared.finance import stamp
from app.infrastructure.persistence.database import canonical, uid


def sane(body):
    from app.modules.pix.catalog import DEFAULT_CNPJ
    value=dict(body or {})
    if 'chave_pix' in value and value['chave_pix'] not in (DEFAULT_CNPJ,'destino.demo@example.invalid','amigo.demo@example.invalid'):
        value['chave_pix']='[CHAVE_NAO_CADASTRADA]'
    return publico(value)


def sane_path(request):
    return request.url.path if request.scope.get('route') else '[ROTA_NAO_CADASTRADA]'


def salvar_recibo(db, metadata, status, response):
    if metadata['idempotent']:
        idem.registrar_requisicao_idempotente(db,dict(sessao_id=metadata['session'],chave=metadata['key'],
            metodo=metadata['method'],rota=metadata['path'],request_hash=metadata['fingerprint'],
            response_status=status,response_json=canonical(response),criada_em=stamp()))


async def execute(request,handler,body=None,action='CONSULTA_DOMINIO',technical=False,
                  external=False,idempotent=False,success_model=None,internal=False,callers=(),financial=False):
    app=request.app;store=app.state.store;transport=app.state.transport
    frame=current.get() or request.state.call;execution=frame.execution
    payload=body.model_dump() if hasattr(body,'model_dump') else body or {}
    account=request.path_params.get('conta_id') or payload.get('conta_id') or request.headers.get('X-Conta-ID')
    session=request.headers.get('X-Demo-Session-ID')
    technical=technical or is_technical_operation(request.method,getattr(request.scope.get('route'),'name',None))
    origin=origem_api(request.url.path)
    ctx=Context(store,session if uuid_valido(session) else None,
        account if account in ('ACC-01','ACC-02','ACC-03') else None,execution.correlation,origin,resolve_session=False)
    ctx.execution=execution
    key=request.headers.get('Idempotency-Key')
    fingerprint=hashlib.sha256(canonical(dict(metodo=request.method,rota=request.url.path,conta=account,body=payload)).encode()).hexdigest()
    metadata=dict(session=session,key=key,fingerprint=fingerprint,method=request.method,path=request.url.path,
                  action=action,idempotent=idempotent,payload=sane(payload),model=success_model)

    def answer(status,document,replayed=False):
        request.state.document=document
        if frame.internal and status<400:
            request.state.receipt=transport.recibo(document)
        headers={'Cache-Control':'no-store','X-Correlation-ID':ctx.correlation}
        if replayed:headers['Idempotency-Replayed']='true'
        return JSONResponse(document,status_code=status,headers=headers)

    async def work():
        nonlocal session
        try:
            require(not internal or (frame.internal and frame.caller in callers),403,'ORIGEM_NAO_AUTORIZADA','Endpoint exclusivo de serviços autorizados.')
            require(not getattr(request.state,'invalid_context',False),422,'VALIDACAO','Sessão, interação e correlação devem ser UUID válidos.')
            if not session:
                session=ctx.session=store.active()['sessao_id']
            for value in (session,execution.correlation,execution.interaction):
                try:UUID(value)
                except (ValueError,TypeError):raise DomainError(422,'VALIDACAO','Sessão, interação e correlação devem ser UUID válidos.')
            metadata['session']=session
            execution.session=session
            if not frame.internal:execution.account=ctx.account
            with store.connect() as db:
                saved=sessions.buscar_sessao_por_id(db,(session,))
                require(saved,404,'RECURSO_NAO_ENCONTRADO','Sessão não encontrada.')
                if idempotent:
                    require(key and 1<=len(key)<=128,422,'VALIDACAO','Informe Idempotency-Key de 1 a 128 caracteres.')
                    replay=idem.buscar_requisicao_idempotente_por_sessao_e_chave(db,(session,key))
                    if replay:
                        require(replay['request_hash']==fingerprint,409,'IDEMPOTENCIA_CONFLITANTE','Esta chave foi usada com outro pedido.')
                        if replay['response_status'] != 202:
                            return answer(replay['response_status'],json.loads(replay['response_json']),True)
                require(saved['ativa'] or technical or request.url.path=='/api/v1/auditoria/evidencias',409,'SESSAO_ENCERRADA','A demonstração foi reiniciada. Atualize a sessão.')
                if account:
                    require(account in ('ACC-01','ACC-02','ACC-03'),404,'RECURSO_NAO_ENCONTRADO','Conta fictícia inválida.')
                    require(not request.headers.get('X-Conta-ID') or request.headers['X-Conta-ID']==account,409,'CONTEXTO_DIVERGENTE','Conta do cabeçalho difere do pedido.')
            ctx.interaction=execution.interaction;ctx.call_id=frame.id;ctx.parent_call_id=frame.parent
            ctx.caller=frame.caller;ctx.target=frame.target
            if not frame.internal and not technical:
                execution.root_context=ctx;execution.root_request=metadata
            call=transport.calls.get(frame.id)
            if call:call[1]['request']=publico(sane(payload))
            result=await handler(ctx)
            # O comando financeiro já confirmou a resposta pública e seu recibo junto com os saldos.
            if not frame.internal and execution.final_response:
                return answer(*execution.final_response)
            with store.transaction() as db:
                require(not execution.closed,503,'DEPENDENCIA_INDISPONIVEL','Execução encerrada.')
                if financial:
                    require(execution.locked and time.monotonic()<execution.deadline,503,
                        'DEPENDENCIA_INDISPONIVEL','A execução financeira perdeu seu prazo/exclusão.')
                if callable(result):result=result(db)
                if financial:
                    root_ctx=execution.root_context;root_meta=execution.root_request
                    require(root_ctx is not None and execution.locked,403,'CONTEXTO_INTERNO_INVALIDO','Comando financeiro sem execução raiz exclusiva.')
                    root_ctx.motor=ctx.motor;root_ctx.arch=ctx.arch
                    status,root_document=root_ctx.finish(db,root_meta['action'],result,root_meta['payload'])
                    if root_meta['model'] and status<400:root_meta['model'].model_validate(root_document)
                    salvar_recibo(db,root_meta,status,root_document)
                    _,document=ctx.finish(None,action,Outcome(root_document['dados'],status),technical=True)
                else:
                    completed_action='PIX_CONCLUSAO_PENDENTE' if isinstance(result,Outcome) and result.status==202 and frame.target=='pix' else action
                    status,document=ctx.finish(db,completed_action,result,sane(payload),technical)
                    if success_model and status<400:success_model.model_validate(document)
                    if idempotent:salvar_recibo(db,metadata,status,document)
            if financial:
                execution.final_response=(status,root_document)
            if not technical:store.backup()
            Envelope.model_validate(document)
            return answer(status,document)
        except DomainError as exc:
            # Uma falha de entrega depois do commit não pode substituir o recibo confirmado.
            if not frame.internal and not execution.final_response:
                execution.final_response=transport.recuperar_recibo(execution)
            if execution.final_response and not frame.internal:
                return answer(*execution.final_response)
            # O erro de execução não reescreve uma avaliação já concluída pelo Motor.
            error=Outcome(exc.data or {},exc.status,exc.code,exc.message)
            if technical or internal:
                return answer(*ctx.finish(None,action+'_NEGADO',error,technical=True))
            try:
                with store.transaction() as db:
                    status,document=ctx.finish(db,action+'_NEGADO',error,sane(payload))
                    if exc.status<500 and idempotent and key and len(key)<=128 and sessions.buscar_identificador_da_sessao(db,(session,)) and not idem.buscar_chave_idempotente_da_sessao(db,(session,key)):
                        salvar_recibo(db,metadata,status,document)
            except (sqlite3.Error,OSError):
                status,document=ctx.finish(None,action,Outcome({},503,'AUDITORIA_INDISPONIVEL','A persistência da operação falhou; tente novamente.'),technical=True)
                document['auditoria']['aplicavel']=bool(getattr(ctx,'audit_required',False) or getattr(execution.root_context,'audit_required',False))
            store.backup()
            return answer(status,document)
        except (sqlite3.Error,OSError):
            if execution.final_response and not frame.internal:
                return answer(*execution.final_response)
            status,document=ctx.finish(None,action,Outcome({},503,'ARMAZENAMENTO_INDISPONIVEL' if technical else 'AUDITORIA_INDISPONIVEL','A persistência da operação falhou; tente novamente.'),technical=True)
            document['auditoria']['aplicavel']=bool(getattr(ctx,'audit_required',False) or getattr(execution.root_context,'audit_required',False))
            return answer(status,document)

    # Só o ticket efêmero emitido pelo transporte pode herdar a exclusão da raiz.
    if frame.internal or technical:
        return await work()
    try:
        await asyncio.wait_for(app.state.gate.acquire(),max(.001,execution.deadline-time.monotonic()))
    except asyncio.TimeoutError:
        return answer(*ctx.finish(None,action,Outcome({},503,'DEPENDENCIA_INDISPONIVEL','Prazo de espera da operação esgotado.'),technical=True))
    execution.locked=True
    try:return await work()
    finally:
        execution.locked=False;execution.closed=True;execution.receipts.clear();app.state.gate.release()
