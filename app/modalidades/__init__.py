"""Registro central de modalidades de crédito — evita que os 3 devs precisem editar app/main.py.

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
    saque_fgts,
)

# Ordem canônica das 7 modalidades (da mais simples para a mais complexa)
MODULES = (
    saque_fgts,              # #1 Referência concluída (CHG-49 / CHG-54)
    antecipacao_credito,     # #2 Dev 1
    emprestimo_clt,          # #3 Dev 1
    consignado,              # #4 Dev 2
    credito_pessoal,         # #5 Dev 2
    financiamento_veiculos,  # #6 Dev 3
    credito_imobiliario,     # #7 Dev 3
)


def register_modalidades(app, operations, transport, client_fn, changed_fn):
    """Registra o APIRouter de cada modalidade no FastAPI sem conflito de merge em app/main.py."""
    for module in MODULES:
        app.include_router(module.build_router(operations, transport, client_fn, changed_fn))
