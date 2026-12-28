"""Empréstimo CLT · Squad 1. Ainda não implementada.

COMO FAZER: copie app/modalidades/_template.py para este arquivo e troque CODIGO, NOME e SLUG = 'emprestimo-clt'.

REGRAS DESTA MODALIDADE:
- Só para vínculo CLT_PRIVADO ou CLT_PUBLICO; a elegibilidade já responde isso.
- Parcela dentro da margem consignável (confirme o percentual com a GECRE).

PRONTO QUANDO: cliente recusado recebe 422, a simulação mostra custo e impacto na renda, contratar sem
ciência é recusado, e o contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
"""
from fastapi import APIRouter

CODIGO = 'EMPRESTIMO_CLT'
NOME = 'Empréstimo CLT'
DEV_RESPONSAVEL = 'Squad 1'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
