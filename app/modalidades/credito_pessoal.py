"""Modalidade #5 (Dev 2): Crédito Pessoal.

Base já pronta no backend:
- Elegibilidade + Painel de Dívidas (Res. 601, Art. 5º): POST /api/v1/capacidades/painel-dividas/{id}/simular
- Atenção especial aos alertas de suitability/affordability e limite de 40% do Art. 7º (Res. 601).

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/credito-pessoal/simular
- POST /api/v1/clientes/{id_cliente}/credito-pessoal/contratar
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_PESSOAL'
NOME = 'Crédito Pessoal'
DEV_RESPONSAVEL = 'Dev 2'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
