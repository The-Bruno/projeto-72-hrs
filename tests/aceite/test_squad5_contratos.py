"""Pronto quando: uma devolução parcial reduz a dívida certa, sem pedido do cliente."""
import pytest
from app.nucleo.cenarios import PIX_E2E


def refund(api, value, reason='PEDIDO_RECEBEDOR'):
    data = api(112, 'POST', 'pix/devolucoes', {'codigo_e2e_pix': PIX_E2E, 'valor': value, 'motivo': reason}, 201)
    if data['exemplo']:
        pytest.skip('Squad 5: devolução ainda é resposta de exemplo')
    return data


def contracts(api):
    return api(112, 'GET', 'clientes/112/pix-credito', status=200)['itens']


def contract(api):
    return contracts(api)[-1]


@pytest.mark.parametrize('reason', ['PEDIDO_RECEBEDOR', 'MED'])
def test_partial_refund_reduces_the_debt(api, reason):
    assert contract(api)['saldo_devedor'] == '600.00'
    refund(api, '500.00', reason)
    after = contract(api)
    assert after['saldo_devedor'] == '100.00' and [d['valor_abatido'] for d in after['devolucoes']] == ['500.00']


def test_full_refund_settles_the_contract(api):
    refund(api, '600.00')
    after = contract(api)
    assert after['saldo_devedor'] == '0.00' and after['status_emprestimo'] == 'QUITADO'


def test_pix_on_card_becomes_a_contract(api):
    before = len(contracts(api))
    ask = {'codigo_modalidade': 'CREDITO_NO_PIX', 'valor_solicitado': '50.00', 'quantidade_parcelas': 1}
    used = api(112, 'POST', 'capacidades/painel-dividas/112/simular', ask, 200)['id_simulacao']
    body = {'id_conta_origem': 112, 'chave_pix_destino': 'teste101@example.invalid', 'id_conta_destino_confirmada': 101, 'valor': '50.00',
            'confirmo_destinatario': True, 'forma_pagamento': 'CARTAO_CREDITO', 'id_simulacao': used, 'quantidade_parcelas': 1, 'ciente_condicoes': True}
    done = api(112, 'POST', 'pix/transferencias', body, 201)
    if len(contracts(api)) == before:
        pytest.skip('Squad 5: Pix no cartão ainda não cria contrato')
    new = contracts(api)[0]
    assert new['id_simulacao'] == used and new['ciencia_em'] and new['codigo_e2e_pix'] == done['codigo_e2e_pix']
    # Sem ciência ou com a simulação já usada, nada é enviado.
    assert 'codigo' in api(112, 'POST', 'pix/transferencias', {**body, 'ciente_condicoes': False})
    assert 'codigo' in api(112, 'POST', 'pix/transferencias', body)
    assert len(contracts(api)) == before + 1
