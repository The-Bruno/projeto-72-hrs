"""Uma aplicação/porta/SQLite; dependências de negócio trafegam por HTTP/TCP."""
import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.exceptions import install_exception_handlers
from app.api.openapi import configure_openapi
from app.api.routers import web
from app.infrastructure.demo import router as demo
from app.infrastructure.audit import router as auditoria
from app.infrastructure.tracing import router as observabilidade
from app.modules.operacoes_bancarias import router as contas, internal_router
from app.modules.consentimentos import router as consentimentos
from app.modules.emprestimos import router as emprestimos
from app.modules.painel_dividas import router as capacidades
from app.modules.motor_credito import router as motor
from app.modules.ofertas import router as ofertas
from app.modules.pix import router as pix
from app.modules.cartoes import router as cartoes
from app.modules.fontes_externas import router as externas
from app.modules.documentacao import router as documentacao
from app.bootstrap import ApplicationServices
from app.infrastructure.http.runtime import Transporte,ContextoHTTP
from app.infrastructure.persistence.database import Store

def create_app(db_path=None,mode='DEMONSTRACAO',clock=None,backup_path=None,internal_base_url=None):
    arguments=dict(mode=mode,backup_path=backup_path or os.getenv('BANESTES_BACKUP_PATH'))
    if clock:arguments['clock']=clock
    store=Store(db_path or os.getenv('BANESTES_DB_PATH','runtime/simulador.db'),**arguments)
    transport=Transporte(store,internal_base_url or os.getenv('BANESTES_INTERNAL_BASE_URL','http://127.0.0.1:8000'))
    @asynccontextmanager
    async def lifespan(app):
        await transport.abrir()
        try:yield
        finally:await transport.fechar()
    app=FastAPI(title='Banestes Demo • BCB 601, 602 e 603',version='1.0.0',docs_url=None,redoc_url=None,lifespan=lifespan)
    app.state.store=store;app.state.transport=transport;app.state.gate=asyncio.Lock()
    app.state.services=ApplicationServices(store,transport)
    app.add_middleware(ContextoHTTP)
    install_exception_handlers(app)
    for routes in (web,demo,contas,consentimentos,capacidades,motor,emprestimos,ofertas,pix,cartoes,externas,auditoria,observabilidade,internal_router,documentacao):
        app.include_router(routes.router)
    configure_openapi(app)
    return app
