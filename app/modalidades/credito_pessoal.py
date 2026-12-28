"""Crédito Pessoal · Squad 3. Ainda não implementada.

COMO FAZER: copie app/modalidades/_template.py para este arquivo e troque CODIGO, NOME e SLUG = 'credito-pessoal'.

REGRAS DESTA MODALIDADE:
- Não há vínculo exigido: defina com Riscos quem é recusado, senão todos os clientes passam.
- Renda comprometida ou atraso geram alerta. Recusar crédito é política do banco, não exigência da 601.

PRONTO QUANDO: cliente recusado recebe 422, a simulação mostra custo e impacto na renda, contratar sem
ciência é recusado, e o contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_PESSOAL'
NOME = 'Crédito Pessoal'
DEV_RESPONSAVEL = 'Squad 3'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
