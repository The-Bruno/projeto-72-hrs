"""Renegociação · Squad 2. Ainda não implementada.

Troca uma dívida por outra em condições melhores. É a única oferta de crédito que o cliente vulnerável
pode receber, com autorização específica e sem dinheiro novo (602, art. 5º, § 1º).

COMO FAZER: copie app/modalidades/_template.py para este arquivo, com SLUG = 'renegociacao', e:
- receba id_contrato_origem e use como valor o saldo devedor desse contrato;
- envie id_contrato_origem ao simulador do Painel: a parcela antiga sai da conta e entra a nova;
- recuse quando as condições não forem melhores (taxa e total a pagar);
- passe id_contrato_origem a conferir_simulacao e registrar_contrato: o contrato antigo é quitado junto.

PRONTO QUANDO: o cliente de teste 107 troca o contrato 1107 (R$ 1.100,00 a 3,90% ao mês) por um de 2,00%,
o antigo fica QUITADO e o saldo da conta não muda.
"""
from fastapi import APIRouter

CODIGO = 'RENEGOCIACAO'
NOME = 'Renegociação'
DEV_RESPONSAVEL = 'Squad 2'


def build_router(operations, transport, client_fn, changed_fn):
    return APIRouter(tags=['Empréstimos'])
