"""Antecipação de Crédito · Squad 1. Ainda não implementada.

COMO FAZER: copie app/modalidades/_template.py para este arquivo e troque CODIGO, NOME e SLUG = 'antecipacao-credito'.

REGRAS DESTA MODALIDADE:
- Teto de 70% do 13º ou da restituição de IR; o valor já vem calculado na elegibilidade.
- Parcela única na data do 13º ou do lote do IR: use prazo 1 e ajuste data_vencimento antes de gravar.
- A parcela sai do valor a receber, então não pesa na renda mensal (a base já trata isso).

PRONTO QUANDO: cliente recusado recebe 422, a simulação mostra custo e impacto na renda, contratar sem
ciência é recusado, e o contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
"""
from fastapi import APIRouter

CODIGO = 'ANTECIPACAO_CREDITO'
NOME = 'Antecipação de Crédito'
DEV_RESPONSAVEL = 'Squad 1'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
