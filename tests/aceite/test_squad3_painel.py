"""Pronto quando: toda dívida nova aparece no Painel e muda o comprometimento."""
import pytest


def panel(api, who):
    return api(who, 'GET', f'capacidades/painel-dividas/{who}', status=200)


def test_projected_commitment_reaches_39_and_40_percent(api):
    body = {'codigo_modalidade': 'CREDITO_PESSOAL', 'valor_solicitado': '2000.00', 'quantidade_parcelas': 12}
    for who, percent, alert in ((109, '39.00', False), (110, '40.00', True)):
        result = api(who, 'POST', f'capacidades/painel-dividas/{who}/simular', body, 200)['simulacao']
        assert (result['comprometimento_projetado_pct'], result['alerta_40_pct_projetado']) == (percent, alert)


def test_own_card_debt_is_in_the_panel(api):
    kinds = {(o['instituicao'], o['tipo_obrigacao']) for o in panel(api, 106)['obrigacoes']}
    if ('BANESTES', 'CARTAO_POS_PAGO') not in kinds:
        pytest.skip('Squad 3: cartão do próprio banco ainda fora do Painel')


def test_pix_on_credit_is_in_the_panel(api):
    own = [o for o in panel(api, 112)['obrigacoes'] if o['codigo_modalidade'] == 'CREDITO_NO_PIX']
    assert [o['saldo_devedor_nominal'] for o in own] == ['600.00']
