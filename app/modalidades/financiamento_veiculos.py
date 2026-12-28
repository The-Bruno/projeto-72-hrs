"""Modalidade #6 (Dev 3): Financiamento de Veículos/Bens.

Base já pronta no backend:
- Painel de Dívidas + simulador (Res. 601, Art. 5º): POST /api/v1/capacidades/painel-dividas/{id}/simular
- Critérios sugeridos: valor do bem, entrada mínima (ex.: 20%), LTV máximo (80%), prazo até 60 meses.

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/financiamento-veiculos/simular
- POST /api/v1/clientes/{id_cliente}/financiamento-veiculos/contratar
"""
from fastapi import APIRouter

CODIGO = 'FINANCIAMENTO_VEICULOS_BENS'
NOME = 'Financiamento de Veículos/Bens'
DEV_RESPONSAVEL = 'Dev 3'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
