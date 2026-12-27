"""Resolução dos componentes associados à aplicação que recebeu a requisição."""
from app.bootstrap import ApplicationServices
from fastapi import Request

def get_services(request: Request) -> ApplicationServices:
    return request.app.state.services
