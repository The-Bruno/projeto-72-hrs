"""Modalidade #7 (Dev 3): Crédito Imobiliário.

Base já pronta no backend:
- Painel de Dívidas + simulador (Res. 601, Art. 5º): POST /api/v1/capacidades/painel-dividas/{id}/simular
- Critérios sugeridos: valor do imóvel, entrada mínima (ex.: 20%), prazo longo (até 360 meses), comprometimento máximo.

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/credito-imobiliario/simular
- POST /api/v1/clientes/{id_cliente}/credito-imobiliario/contratar
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_IMOBILIARIO'
NOME = 'Crédito Imobiliário'
DEV_RESPONSAVEL = 'Dev 3'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
