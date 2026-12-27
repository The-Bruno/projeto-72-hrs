"""Dependências HTTP explícitas deste módulo; nenhum acesso a serviços ou SQL vizinhos."""
from app.infrastructure.http.client import ClienteHTTP
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import require

class ClienteServicos(ClienteHTTP):
    pass
