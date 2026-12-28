"""Modalidade #3 (Dev 1): Empréstimo CLT (Crédito do Trabalhador).

Base já pronta no backend:
- Elegibilidade por vínculo (CLT_PRIVADO / CLT_PUBLICO): GET /api/v1/clientes/{id}/modalidades-emprestimo/EMPRESTIMO_CLT/elegibilidade
- Painel de Dívidas + simulador (Res. 601, Art. 5º): POST /api/v1/capacidades/painel-dividas/{id}/simular

Rotas a implementar neste arquivo (ver saque_fgts.py e _template.py):
- POST /api/v1/clientes/{id_cliente}/emprestimo-clt/simular
- POST /api/v1/clientes/{id_cliente}/emprestimo-clt/contratar
"""
from fastapi import APIRouter

CODIGO = 'EMPRESTIMO_CLT'
NOME = 'Empréstimo CLT'
DEV_RESPONSAVEL = 'Dev 1'


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])
    return router
