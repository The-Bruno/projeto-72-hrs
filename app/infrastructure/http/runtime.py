"""HTTP/TCP entre módulos, com contexto efêmero restrito à execução raiz."""
import asyncio
import contextvars
import json
import secrets
import time
from uuid import UUID
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import httpx2
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.routing import iter_route_contexts
from starlette.responses import JSONResponse

from app.shared.errors import DomainError, require
from app.shared.finance import stamp
from app.infrastructure.persistence.database import uid, canonical


def uuid_valido(value):
    from uuid import UUID
    try:
        UUID(value)
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def publico(value):
    """Trace não publica credenciais/recibos nem preserva Decimal como tipo de transporte."""
    from decimal import Decimal
    if isinstance(value, dict):
        return {key: publico(item) for key,item in value.items() if key not in ('comprovante','X-Internal-Context')}
    if isinstance(value, (list,tuple)):
        return [publico(item) for item in value]
    if isinstance(value, Decimal):
        return float(value)
    return value


def caminho_publico(app, path):
    """Identificadores fora do catálogo/UUID não entram no histórico persistido."""
    from uuid import UUID
    # O contexto conserva o caminho efetivo mesmo em routers incluídos com prefixos.
    for route in iter_route_contexts(app.routes):
        pattern=getattr(route,'path_regex',None)
        match=pattern.fullmatch(path) if pattern else None
        if not match:
            continue
        result=route.path
        for key,value in match.groupdict().items():
            if key=='conta_id':
                safe=value if value in ('ACC-01','ACC-02','ACC-03') else '[CONTA_INVALIDA]'
            else:
                try:UUID(value);safe=value
                except (ValueError,TypeError):safe='[ID_INVALIDO]'
            result=result.replace('{'+key+'}',safe)
        return result
    return '[ROTA_NAO_CADASTRADA]'


def servico(path):
    for prefix, name in (
        ('/external/', 'fontes_externas'), ('/api/v1/operacoes/', 'operacoes_bancarias'),
        ('/api/v1/contas', 'operacoes_bancarias'), ('/api/v1/sessao/', 'entrada'),
        ('/api/v1/consentimentos/', 'consentimentos'), ('/api/v1/motor/', 'motor_credito'),
        ('/api/v1/capacidades/', 'painel_dividas'), ('/api/v1/emprestimos', 'emprestimos'),
        ('/api/v1/ofertas/', 'ofertas'), ('/api/v1/notificacoes/', 'ofertas'),
        ('/api/v1/pix/', 'pix'),
        ('/api/v1/cartoes/', 'cartoes'),
        ('/api/v1/documentacao/', 'documentacao'),
    ):
        if path.startswith(prefix):
            return name
    return 'infraestrutura'


def origem_api(path):
    if not path.startswith('/external/'):
        return 'INTERNA'
    if '/open-finance/' in path:
        return 'EXTERNA_OPEN_FINANCE'
    if '/scr/' in path:
        return 'EXTERNA_SCR'
    if '/banco-externo/' in path:
        return 'EXTERNA_BANCO_SICOOB'
    return 'EXTERNA_FONTES_SIMULADAS'


@dataclass
class Execucao:
    id: str
    interaction: str
    correlation: str
    session: str | None
    account: str | None
    deadline: float
    receipts: dict = field(default_factory=dict)
    root_context: object = None
    root_request: dict = field(default_factory=dict)
    final_response: tuple | None = None
    locked: bool = False
    closed: bool = False


@dataclass
class Chamada:
    execution: Execucao
    id: str
    parent: str | None
    caller: str
    target: str
    method: str
    path: str
    chain: tuple
    internal: bool = False


current = contextvars.ContextVar('chamada_http', default=None)


class Transporte:
    def __init__(self, store, base_url):
        parsed = urlsplit(base_url)
        if (parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost', '::1')
                or parsed.username or parsed.password or parsed.path not in ('', '/')
                or parsed.query or parsed.fragment or not parsed.port):
            raise ValueError('BANESTES_INTERNAL_BASE_URL exige HTTP loopback com porta explícita.')
        self.store, self.base_url = store, base_url.rstrip('/')
        self.client = None
        self.tickets = {}
        self.calls = {}
        self.sequence = 0
        self.active_mutations = {}

    async def abrir(self):
        # trust_env=False impede que um proxy do computador intercepte o loopback.
        self.client = httpx2.AsyncClient(base_url=self.base_url, trust_env=False,
            follow_redirects=False, timeout=httpx2.Timeout(5, connect=1, write=1, pool=1))

    async def fechar(self):
        if self.client:
            await self.client.aclose()
        self.tickets.clear()

    def recibo(self, document):
        frame = current.get()
        token = uid()
        purpose='EDUCACIONAL' if frame.path=='/api/v1/motor/cenarios/avaliar' else 'OPERACIONAL'
        frame.execution.receipts[token] = (frame.target, json.loads(canonical(document)), purpose)
        return token

    def conferir(self, ctx, token, owner):
        frame = current.get()
        saved = frame.execution.receipts.get(token)
        require(saved and saved[0] == owner and saved[2]=='OPERACIONAL', 403,
                'COMPROVANTE_INVALIDO', 'Contexto de serviço ou finalidade do comprovante inválidos.')
        value = saved[1]
        require(value['meta']['conta_id'] == ctx.account and value['meta']['sessao_id'] == ctx.session,
                409, 'CONTEXTO_DIVERGENTE', 'Comprovante pertence a outro contexto.')
        return json.loads(canonical(value))

    def recuperar_recibo(self, execution):
        """A confirmação durável prevalece mesmo se a resposta em memória foi perdida."""
        metadata=execution.root_request
        if not metadata.get('idempotent'):
            return None
        try:
            with self.store.connect() as db:
                saved=db.execute('SELECT request_hash,response_status,response_json FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?',
                    (metadata['session'],metadata['key'])).fetchone()
            if saved and saved['response_status']!=202 and saved['request_hash']==metadata['fingerprint']:
                return saved['response_status'],json.loads(saved['response_json'])
        except Exception:
            return None

    def registrar(self, call, *, status=None, document=None, error=None, started=False):
        if started:
            self.sequence += 1
            data = dict(formato='HTTP_CALL_V1', call_id=call.id, parent_call_id=call.parent,
                interacao_id=call.execution.interaction, correlation_id=call.execution.correlation,
                servico_origem=call.caller, servico_destino=call.target, metodo=call.method,
                endpoint=call.path, iniciado_em=stamp(), status_http=None, duracao_ms=None,
                estado='INICIADO', ordem_inicio=self.sequence, erro_transporte=None,
                request=None, response=None, _started=time.perf_counter())
            self.calls[call.id] = (call, data)
        else:
            item = self.calls.get(call.id)
            if not item:
                return
            data = item[1]
            data.update(status_http=status, duracao_ms=round((time.perf_counter()-data['_started'])*1000),
                estado='FALHOU' if error or (status is not None and status >= 400) else 'CONCLUIDO',
                erro_transporte=error, response=publico(document))
        # O trace é diagnóstico: falha nele não desfaz nem esconde um commit financeiro.
        try:
            with self.store.transaction() as db:
                session = call.execution.session
                if not session or not db.execute('SELECT 1 FROM demo_sessoes WHERE sessao_id=?', (session,)).fetchone():
                    return
                sequence = db.execute('SELECT COALESCE(MAX(sequencia),0)+1 FROM trace_eventos WHERE correlation_id=?', (call.execution.correlation,)).fetchone()[0]
                inserted=db.execute('INSERT INTO trace_eventos(evento_id,sessao_id,conta_id,correlation_id,sequencia,etapa,estado,origem_api,timestamp_utc,detalhes_json) VALUES(?,?,?,?,?,?,?,?,?,?)',
                    (uid(), session, call.execution.account, call.execution.correlation, sequence,
                     'HTTP_CALL', data['estado'], origem_api(call.path), stamp(), canonical({k:v for k,v in data.items() if not k.startswith('_')})))
                persisted_cursor=inserted.lastrowid
            data['_cursor']=persisted_cursor
        except Exception:
            data['_cursor']=None
        # Limitar memória sem descartar chamadas de uma execução ainda em andamento.
        if len(self.calls) > 10000:
            expired = [key for key, (c, _) in self.calls.items() if c.execution.deadline < time.monotonic()-60]
            for key in expired[:2000]:
                self.calls.pop(key, None)

    async def chamar(self, ctx, method, path, body=None, *, allow_error=False, headers=None):
        parent = current.get()
        require(parent is not None, 503, 'CONTEXTO_INDISPONIVEL', 'Execução HTTP não iniciada.')
        operation = (method, path.split('?')[0])
        require(path.startswith('/') and not path.startswith('//') and '://' not in path,
                503, 'DESTINO_INVALIDO', 'Destino interno inválido.')
        require(operation not in parent.chain and len(parent.chain) < 8,
                503, 'CICLO_DE_DEPENDENCIA', 'Ciclo ou profundidade de dependências excedida.')
        remaining = parent.execution.deadline - time.monotonic()
        require(remaining > 0 and not parent.execution.closed, 503, 'DEPENDENCIA_INDISPONIVEL', 'Prazo da operação esgotado.')
        child = Chamada(parent.execution, uid(), parent.id, parent.target, servico(path), method,
                        path.split('?')[0], parent.chain+(operation,), True)
        ticket = secrets.token_urlsafe(32)
        self.tickets[ticket] = child
        request_headers = {'X-Internal-Context': ticket, 'X-Demo-Session-ID': ctx.session,
                           'X-Conta-ID': ctx.account or '', 'X-Correlation-ID': ctx.correlation}
        request_headers.update(headers or {})
        self.registrar(child, started=True)
        self.calls[child.id][1]['request'] = publico(body)
        received_status=None
        try:
            response = await asyncio.wait_for(self.client.request(method, path,
                content=json.dumps(body, ensure_ascii=False, allow_nan=False, default=float) if body is not None else None,
                headers=request_headers | {'Content-Type': 'application/json'},
                timeout=httpx2.Timeout(min(5, remaining), connect=min(1, remaining),
                                      write=min(1, remaining), pool=min(1, remaining))), remaining)
            received_status=response.status_code
            document = response.json()
            from app.shared.contracts import Envelope
            Envelope.model_validate(document)
            self.registrar(child, status=response.status_code, document=document)
            if response.status_code >= 400 and not allow_error:
                error = document.get('erro') or {}
                raise DomainError(response.status_code, error.get('codigo', 'DEPENDENCIA_INDISPONIVEL'),
                                  error.get('mensagem', 'Dependência recusou a operação.'), document.get('dados'))
            token = response.headers.get('X-Service-Receipt')
            return dict(document=document, dados=document.get('dados'), comprovante=token, status=response.status_code)
        except (httpx2.HTTPError, asyncio.TimeoutError, ValueError) as exc:
            self.registrar(child, status=received_status, error=type(exc).__name__)
            # Não repetir uma mutação cujo resultado pode já ter sido confirmado.
            if not parent.execution.final_response:
                parent.execution.final_response=self.recuperar_recibo(parent.execution)
            if parent.execution.final_response:
                return dict(document=parent.execution.final_response[1], dados=parent.execution.final_response[1]['dados'], comprovante=None, status=parent.execution.final_response[0])
            if path in ('/api/v1/operacoes/emprestimos/efetivar','/api/v1/operacoes/pix/efetivar') and not isinstance(exc,httpx2.ConnectError):
                raise DomainError(503,'RESULTADO_A_CONFIRMAR','Não foi possível confirmar a entrega. Repita o mesmo pedido com a mesma Idempotency-Key para consultar seu resultado.') from exc
            raise DomainError(503, 'DEPENDENCIA_INDISPONIVEL', 'Uma API necessária está indisponível; nenhum resultado foi presumido.') from exc
        finally:
            self.tickets.pop(ticket, None)


class ContextoHTTP(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        transport = request.app.state.transport
        path = request.url.path
        tracked = path.startswith(('/api/v1/', '/external/')) and not path.startswith('/api/v1/observabilidade/')
        supplied = request.headers.get('X-Internal-Context')
        child = transport.tickets.pop(supplied, None) if supplied else None
        if supplied and (not child or child.method != request.method or child.path != path
                or child.execution.account != (request.headers.get('X-Conta-ID') or None)
                or child.execution.session != request.headers.get('X-Demo-Session-ID')
                or child.execution.deadline < time.monotonic()):
            from app.infrastructure.http.context import Context, Outcome
            context=Context(transport.store, request.headers.get('X-Demo-Session-ID'),
                request.headers.get('X-Conta-ID'), resolve_session=False)
            _,document=context.finish(None,'CONTEXTO_INTERNO_RECUSADO',
                Outcome({},403,'CONTEXTO_INTERNO_INVALIDO','Contexto interno inválido.'),technical=True)
            return JSONResponse(document,status_code=403,headers={'Cache-Control':'no-store'})
        if child:
            frame = child
        else:
            supplied_ids=[request.headers.get(key) for key in ('X-Interacao-ID','X-Correlation-ID','X-Demo-Session-ID')]
            request.state.invalid_context=any(value is not None and not uuid_valido(value) for value in supplied_ids)
            interaction,correlation,session=supplied_ids
            account=request.headers.get('X-Conta-ID')
            execution = Execucao(uid(), str(UUID(interaction)) if uuid_valido(interaction) else uid(),
                correlation if uuid_valido(correlation) else uid(), session if uuid_valido(session) else None,
                account if account in ('ACC-01','ACC-02','ACC-03') else None, time.monotonic()+15)
            frame = Chamada(execution, uid(), None, 'app', servico(path), request.method,
                            caminho_publico(request.app,path), ((request.method,path),))
        request.state.call = frame
        marker = current.set(frame)
        monetary = child and path in ('/api/v1/operacoes/pix/efetivar','/api/v1/operacoes/emprestimos/efetivar')
        if monetary:transport.active_mutations[frame.id]=(frame.execution.session,frame.execution.account)
        if tracked and not child:
            transport.registrar(frame, started=True)
        try:
            try:
                response = await call_next(request)
            except Exception as error:
                response = await request.app.state.unexpected_error(request, error)
            if child and getattr(request.state, 'receipt', None):
                response.headers['X-Service-Receipt'] = request.state.receipt
            response.headers['X-Call-ID'] = frame.id
            if tracked and not child:
                transport.registrar(frame, status=response.status_code,
                    document=getattr(request.state, 'document', None))
            return response
        finally:
            if monetary:transport.active_mutations.pop(frame.id,None)
            current.reset(marker)
