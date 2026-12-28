"""Modalidade #2 (Dev 1): Antecipação de Crédito (13º Salário e Restituição do IR).

Base já pronta no backend:
- Elegibilidade (13º + Receita Federal IR, teto de 70%): GET /api/v1/clientes/{id}/modalidades-emprestimo/ANTECIPACAO_CREDITO/elegibilidade
- Consulta externa Receita Federal (com consentimento RECEITA_IRPF): GET /api/v1/clientes/{id}/restituicao-ir

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/antecipacao-credito/simular
- POST /api/v1/clientes/{id_cliente}/antecipacao-credito/contratar
"""
from fastapi import APIRouter

CODIGO = 'ANTECIPACAO_CREDITO'
NOME = 'Antecipação de Crédito'
DEV_RESPONSAVEL = 'Dev 1'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
