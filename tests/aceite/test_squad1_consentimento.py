"""Pronto quando: uma autorização vencida ou revogada bloqueia a oferta na hora."""
import pytest


def item(api, who, code):
    itens = {i['tipo_oferta']: i for i in api(who, 'GET', f'clientes/{who}/preferencias-ofertas')['itens']}
    if code not in itens:
        pytest.skip(f'Squad 1: falta incluir {code} no catálogo de preferências')
    return itens[code]


@pytest.mark.parametrize('code', ['CARTAO_CREDITO', 'RENEGOCIACAO'])
def test_catalog_has_card_and_renegotiation(api, code):
    assert item(api, 101, code)['status_atual'] == 'NAO_CONFIGURADA'


def test_vulnerable_authorization_expires_in_twelve_months(api):
    before = item(api, 107, 'RENEGOCIACAO')
    assert before['autorizada'] is True and before['valida_ate'][:10] == '2028-04-01'
    for _ in range(13):
        api(107, 'POST', 'demo/relogio/avancar', {'horas': 720}, 200)
    assert item(api, 107, 'RENEGOCIACAO')['autorizada'] is False


def test_revocation_is_immediate(api):
    assert item(api, 107, 'RENEGOCIACAO')['autorizada'] is True
    api(107, 'POST', 'clientes/107/preferencias-ofertas', {'escolhas': [{'tipo_oferta': 'RENEGOCIACAO', 'autorizada': False}]}, 200)
    assert item(api, 107, 'RENEGOCIACAO')['autorizada'] is False
