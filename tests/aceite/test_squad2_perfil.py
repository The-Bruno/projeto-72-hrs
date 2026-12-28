"""Pronto quando: os 12 clientes de teste dão o resultado esperado."""
import pytest
from app.nucleo.cenarios import CENARIOS


def evaluate(api, who):
    data = api(who, 'GET', f'capacidades/avaliacao/{who}', status=200)
    if data['exemplo']:
        pytest.skip('Squad 2: avaliação ainda é resposta de exemplo')
    return data


@pytest.mark.parametrize('case', CENARIOS, ids=[c['nome'] for c in CENARIOS])
def test_vulnerability_matches_answer_key(api, case):
    data = evaluate(api, case['id_cliente'])
    assert data['vulneravel'] is case['vulneravel'], case['explicacao']
    assert [c['codigo'] for c in data['criterios'] if c['indica_vulnerabilidade']] == ([case['criterio']] if case['criterio'] else [])


def test_day_ninety_changes_the_answer_without_touching_the_data(api):
    assert evaluate(api, 104)['vulneravel'] is False
    api(104, 'POST', 'demo/relogio/avancar', {'horas': 24}, 200)
    assert evaluate(api, 104)['vulneravel'] is True


def test_profile_refuses_clt_loan_for_self_employed(api):
    fit = {i['tipo_oferta']: i['adequado'] for i in evaluate(api, 103)['adequacao']}
    assert fit['EMPRESTIMO_CLT'] is False and fit['CREDITO_PESSOAL'] is True


def test_every_evaluation_is_recorded(api):
    evaluate(api, 105)
    with api.database.connect() as db:
        assert db.execute('SELECT vulneravel FROM avaliacoes_cliente WHERE id_cliente=105').fetchone()[0] == 1
