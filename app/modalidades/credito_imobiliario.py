"""Crédito Imobiliário · Depois do desafio. Ainda não implementada.

COMO FAZER: copie app/modalidades/_template.py para este arquivo e troque CODIGO, NOME e SLUG = 'credito-imobiliario'.

REGRAS DESTA MODALIDADE:
- Fica para depois; o molde atende se sobrar tempo.
- O valor vai para o vendedor: use creditar_em_conta=False ao registrar o contrato.

PRONTO QUANDO: cliente recusado recebe 422, a simulação mostra custo e impacto na renda, contratar sem
ciência é recusado, e o contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_IMOBILIARIO'
NOME = 'Crédito Imobiliário'
DEV_RESPONSAVEL = 'Depois do desafio'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
