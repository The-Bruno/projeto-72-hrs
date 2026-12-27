"""Transporte HTTP · exceptions."""
from app.infrastructure.http.execution import execute
from app.shared.errors import DomainError
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

def install_exception_handlers(app):

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):

        async def rejected(ctx):
            raise DomainError(422, 'VALIDACAO', 'Revise os campos obrigatórios, tipos e valores do pedido.')
        return await execute(request, rejected, action='VALIDACAO')

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):

        async def rejected(ctx):
            raise DomainError(exc.status_code, 'RECURSO_NAO_ENCONTRADO', 'Recurso não encontrado ou método não permitido.')
        return await execute(request, rejected, action='HTTP')

    @app.exception_handler(Exception)
    async def internal_error(request, exc):

        async def rejected(ctx):
            raise DomainError(500, 'ERRO_INTERNO', 'Falha inesperada. Use a correlação para diagnóstico.')
        return await execute(request, rejected, action='ERRO_INTERNO')

    app.state.unexpected_error = internal_error
