"""Registro central de modalidades de crédito — ninguém precisa editar app/main.py.

Como funciona:
- Cada modalidade vive em seu próprio arquivo nesta pasta (app/modalidades/<nome>.py);
- Todos os módulos abaixo já são importados e registrados automaticamente no startup do FastAPI;
- Quando um dev adicionar rotas `@router.post(...)` dentro de `build_router(...)` no seu arquivo,
  elas já passam a aparecer no Swagger (/docs), no Fluxo em tempo real e no Raio-X da API.
"""
from app.modalidades import (
    antecipacao_credito,
    consignado,
    credito_imobiliario,
    credito_pessoal,
    emprestimo_clt,
    financiamento_veiculos,
    renegociacao,
    saque_fgts,
)

MODULES = (
    saque_fgts,              # pronta: exemplo completo com integração externa
    antecipacao_credito,     # Squad 1
    emprestimo_clt,          # Squad 1
    renegociacao,            # Squad 2
    financiamento_veiculos,  # Squad 2
    consignado,              # Squad 3
    credito_pessoal,         # Squad 3
    credito_imobiliario,     # depois do desafio
)


def register_modalidades(app, operations, transport, client_fn, changed_fn):
    """Registra o APIRouter de cada modalidade no FastAPI sem conflito de merge em app/main.py."""
    for module in MODULES:
        app.include_router(module.build_router(operations, transport, client_fn, changed_fn))
