"""Financiamento de Veículos/Bens · Squad 2. Ainda não implementada.

COMO FAZER: copie app/modalidades/_template.py para este arquivo e troque CODIGO, NOME e SLUG = 'financiamento-veiculos'.

REGRAS DESTA MODALIDADE:
- Campos valor_bem e valor_entrada: libere-os em safe_body(), em app/http.py.
- Entrada mínima e prazo máximo: confirme com a GECRE.
- O valor vai para o vendedor: use creditar_em_conta=False ao registrar o contrato.

PRONTO QUANDO: cliente recusado recebe 422, a simulação mostra custo e impacto na renda, contratar sem
ciência é recusado, e o contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
"""
from fastapi import APIRouter

CODIGO = 'FINANCIAMENTO_VEICULOS_BENS'
NOME = 'Financiamento de Veículos/Bens'
DEV_RESPONSAVEL = 'Squad 2'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
