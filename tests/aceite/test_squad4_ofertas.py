"""Pronto quando: a mesma oferta tem a mesma decisão em todos os canais."""
import pytest
from app.nucleo.cenarios import CENARIOS, POR_CLIENTE


def decide(api, who, **change):
    data = api(who, 'POST', f'capacidades/ofertas/{who}/decidir', {**POR_CLIENTE[who]['oferta'], **change}, 200)
    if data['exemplo']:
        pytest.skip('Squad 4: decisão ainda é resposta de exemplo')
    return data


@pytest.mark.parametrize('case', CENARIOS, ids=[c['nome'] for c in CENARIOS])
def test_decision_matches_answer_key(api, case):
    data = decide(api, case['id_cliente'])
    assert (data['resultado'], data['motivo']) == (case['decisao'], case['motivo']), case['explicacao']


@pytest.mark.parametrize('who', [101, 102, 105])
def test_same_decision_on_every_channel(api, who):
    assert len({decide(api, who, canal=c)['resultado'] for c in ('APP', 'EMAIL', 'GERENTE')}) == 1


@pytest.mark.parametrize('who', [102, 105, 108])
def test_client_who_asks_is_never_suppressed(api, who):
    assert decide(api, who, iniciativa='CLIENTE')['resultado'] in ('PERMITIR', 'ALERTAR')


def test_suppressed_offers_are_also_recorded(api):
    decide(api, 102)
    with api.database.connect() as db:
        row = db.execute('SELECT d.resultado,d.codigo_motivo,d.retencao_ate FROM decisoes_oferta d JOIN ofertas o USING(id_oferta) WHERE o.id_cliente=102').fetchone()
    assert row[:] == ('SUPRIMIR', 'CLIENTE_NAO_AUTORIZOU', '2032-07-01T09:41:00Z')
