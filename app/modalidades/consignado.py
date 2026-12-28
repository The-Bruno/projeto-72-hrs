"""Modalidade #4 (Dev 2): Empréstimo Consignado.

Base já pronta no backend:
- Elegibilidade (CLT_PUBLICO, SERVIDOR_ESTATUTARIO, APOSENTADO_INSS): GET /api/v1/clientes/{id}/modalidades-emprestimo/CONSIGNADO/elegibilidade
- Painel de Dívidas + simulador (Res. 601, Art. 5º): POST /api/v1/capacidades/painel-dividas/{id}/simular

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/consignado/simular
- POST /api/v1/clientes/{id_cliente}/consignado/contratar
"""
from fastapi import APIRouter

CODIGO = 'CONSIGNADO'
NOME = 'Consignado'
DEV_RESPONSAVEL = 'Dev 2'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
