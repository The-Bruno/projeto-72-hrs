"""Registro central de modalidades de crédito — evita que devs precisem editar app/main.py."""
from app.modalidades import (
    antecipacao_credito,
    consignado,
    credito_imobiliario,
    credito_pessoal,
    emprestimo_clt,
    financiamento_veiculos,
    saque_fgts,
)

MODULES = (
    saque_fgts,
    antecipacao_credito,
    emprestimo_clt,
    consignado,
    credito_pessoal,
    financiamento_veiculos,
    credito_imobiliario,
)


def register_modalidades(app, operations, transport, client_fn, changed_fn):
    """Registra o APIRouter de cada modalidade no FastAPI."""
    for module in MODULES:
        app.include_router(module.build_router(operations, transport, client_fn, changed_fn))
