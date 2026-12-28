"""Um teste para cada erro corrigido na base. Nenhum deles pode voltar."""
import sqlite3
from decimal import Decimal
from uuid import uuid4

import pytest

from app.database import ALL_TABLES, Database
from app.nucleo import relogio

FGTS = {'codigo_modalidade': 'SAQUE_FGTS', 'valor_solicitado': '3000.00', 'quantidade_parcelas': 3}


def call(demo, who, method, path, body=None, status=200):
    result = demo.client.request(method, '/api/v1/' + path, headers={'X-Cliente-ID': str(who)}, json=body)
    assert result.status_code == status, result.text
    return result.json()['dados'] if status < 400 else result.json()['erro']


def connect(demo, who, *services):
    for service in services:
        call(demo, who, 'POST', f'clientes/{who}/autorizacoes-externas', {'servico_externo': service}, 201)


def panel(demo, who):
    return call(demo, who, 'GET', f'capacidades/painel-dividas/{who}')


def simulate(demo, who, codigo='CREDITO_PESSOAL', valor='1000.00', parcelas=12):
    return call(demo, who, 'POST', f'capacidades/painel-dividas/{who}/simular', {'codigo_modalidade': codigo, 'valor_solicitado': valor, 'quantidade_parcelas': parcelas})


def contract_fgts(demo, who, account, valor='3000.00', anos=3, status=201, id_simulacao=None):
    if id_simulacao is None:
        id_simulacao = call(demo, who, 'POST', f'clientes/{who}/saque-fgts/simular', {'valor_solicitado': valor, 'quantidade_parcelas': anos})['id_simulacao']
    body = {'id_simulacao': id_simulacao, 'id_conta_destino': account, 'valor_solicitado': valor, 'quantidade_parcelas': anos, 'ciente_condicoes': True}
    return id_simulacao, call(demo, who, 'POST', f'clientes/{who}/saque-fgts/contratar', body, status)


def test_e1_fgts_does_not_weigh_on_monthly_income(demo):
    connect(demo, 2, 'OPEN_FINANCE', 'SCR', 'CAIXA_FGTS')
    before = panel(demo, 2)['resumo_gold']
    contract_fgts(demo, 2, 3)
    after = panel(demo, 2)
    assert before['comprometimento_renda_pct'] == after['resumo_gold']['comprometimento_renda_pct'] == '10.00'
    assert Decimal(after['resumo_gold']['divida_total_consolidada']) > Decimal(before['divida_total_consolidada'])
    assert [o['codigo_modalidade'] for o in after['obrigacoes'] if o['instituicao'] == 'BANESTES'] == ['SAQUE_FGTS']


def test_e2_panel_and_fgts_show_the_same_cost(demo):
    connect(demo, 2, 'CAIXA_FGTS')
    result = call(demo, 2, 'POST', 'clientes/2/saque-fgts/simular', {'valor_solicitado': '3000.00', 'quantidade_parcelas': 3})
    assert result['painel_dividas']['simulacao']['total_juros'] == result['simulacao_fgts']['total_juros'] == '1662.10'
    assert call(demo, 2, 'POST', 'capacidades/painel-dividas/2/simular', {**FGTS, 'quantidade_parcelas': 12}, 422)['codigo'] == 'PRAZO_INVALIDO'


def test_e3_revoked_source_is_not_used_again(demo):
    connect(demo, 1, 'OPEN_FINANCE', 'SCR')
    assert panel(demo, 1)['resumo_gold']['comprometimento_renda_pct'] == '50.00'
    for service in ('OPEN_FINANCE', 'SCR'):
        call(demo, 1, 'POST', f'clientes/1/autorizacoes-externas/{service}/revogar')
    assert simulate(demo, 1)['simulacao']['comprometimento_atual_pct'] == '2.50'
    months = call(demo, 1, 'GET', 'capacidades/painel-dividas/1/evolucao')['meses']
    assert [m['comprometimento_pct'] for m in months] == ['0.00', '0.00', '0.00', '2.50', '2.50', '2.50']


def test_e4_new_source_and_new_debt_refresh_the_simulation(demo):
    first = simulate(demo, 1)['simulacao']
    assert first['comprometimento_atual_pct'] == '2.50' and first['painel_parcial'] is True
    connect(demo, 1, 'OPEN_FINANCE', 'SCR')
    second = simulate(demo, 1)['simulacao']
    assert second['comprometimento_atual_pct'] == '50.00' and second['painel_parcial'] is False
    with demo.database.transaction() as db:
        db.execute("UPDATE parcelas_emprestimo SET valor_pago=valor_total,pago_em='2027-07-01T09:00:00Z',status_parcela='PAGA' WHERE id_emprestimo=1")
    assert simulate(demo, 1)['simulacao']['comprometimento_atual_pct'] == '47.50'


def test_e6_e9_contract_keeps_simulation_and_acknowledgement_and_is_single(demo):
    connect(demo, 2, 'CAIXA_FGTS')
    error = contract_fgts(demo, 2, 3, status=422, id_simulacao=str(uuid4()))[1]
    assert error['codigo'] == 'SIMULACAO_NECESSARIA'
    used, first = contract_fgts(demo, 2, 3)
    assert first['emprestimo']['id_simulacao'] == used and first['emprestimo']['ciencia_em'] == '2027-07-01T09:41:00Z'
    assert first['emprestimo']['periodicidade'] == 'ANUAL' and first['emprestimo']['fonte_pagamento'] == 'FGTS'
    assert contract_fgts(demo, 2, 3, status=409, id_simulacao=used)[1]['codigo'] == 'SIMULACAO_JA_CONTRATADA'
    assert len(call(demo, 2, 'GET', 'clientes/2/emprestimos')['itens']) == 2
    with demo.database.connect() as db:
        assert db.execute('SELECT COUNT(*),SUM(valor_bloqueado) FROM bloqueios_fgts').fetchone()[:] == (1, 466_210)
        assert db.execute('SELECT saldo_disponivel FROM saldos_fgts WHERE id_cliente=2').fetchone()[0] == 1_800_000 - 466_210


def test_e6_simulation_must_match_and_expires(demo):
    connect(demo, 2, 'CAIXA_FGTS')
    used = call(demo, 2, 'POST', 'clientes/2/saque-fgts/simular', {'valor_solicitado': '1000.00', 'quantidade_parcelas': 1})['id_simulacao']
    assert contract_fgts(demo, 2, 3, '2000.00', 1, 422, used)[1]['codigo'] == 'SIMULACAO_DIVERGENTE'
    call(demo, 2, 'POST', 'demo/relogio/avancar', {'horas': 25})
    assert contract_fgts(demo, 2, 3, '1000.00', 1, 409, used)[1]['codigo'] == 'SIMULACAO_VENCIDA'


def test_e6_e13_database_refuses_contract_without_acknowledgement_or_unknown_modality(demo):
    sql = "INSERT INTO emprestimos(id_cliente,codigo_modalidade,valor_solicitado,valor_liberado,taxa_juros_mensal,quantidade_parcelas,valor_parcela,status_emprestimo) VALUES(1,?,100,100,0,1,100,?)"
    with demo.database.connect() as db:
        with pytest.raises(sqlite3.IntegrityError, match='ciencia'):
            db.execute(sql, ('CONSIGNADO', 'APROVADO'))
        with pytest.raises(sqlite3.IntegrityError, match='Modalidade'):
            db.execute(sql, ('INVENTADA', 'SOLICITADO'))


def test_e7_overdue_days_follow_the_clock(demo):
    connect(demo, 1, 'OPEN_FINANCE', 'SCR')
    assert panel(demo, 1)['resumo_gold']['maior_atraso_dias'] == 45
    own = [o for o in panel(demo, 1)['obrigacoes'] if o['instituicao'] == 'BANESTES'][0]
    assert own['dias_atraso'] == 10
    for _ in range(2):
        call(demo, 1, 'POST', 'demo/relogio/avancar', {'horas': 720})
    later = panel(demo, 1)
    assert later['resumo_gold']['maior_atraso_dias'] == 105
    own = [o for o in later['obrigacoes'] if o['instituicao'] == 'BANESTES'][0]
    assert own['dias_atraso'] == 70 and own['valor_vencido'] == '300.00' and own['valor_vincendo'] == '0.00'
    assert {p['status_parcela'] for p in call(demo, 1, 'GET', 'emprestimos/1/parcelas')['itens']} == {'ATRASADA'}


def test_e8_history_comes_from_recorded_months(demo):
    connect(demo, 1, 'OPEN_FINANCE', 'SCR')
    months = call(demo, 1, 'GET', 'capacidades/painel-dividas/1/evolucao')['meses']
    assert [m['competencia'] for m in months] == ['2027-02', '2027-03', '2027-04', '2027-05', '2027-06', '2027-07']
    assert [m['comprometimento_pct'] for m in months] == ['33.75', '35.00', '40.00', '45.00', '50.00', '50.00']
    call(demo, 1, 'POST', 'demo/relogio/avancar', {'horas': 720})
    call(demo, 1, 'POST', 'demo/relogio/avancar', {'horas': 48})
    months = call(demo, 1, 'GET', 'capacidades/painel-dividas/1/evolucao')['meses']
    assert [m['competencia'] for m in months][-2:] == ['2027-07', '2027-08']
    with demo.database.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM posicoes_divida WHERE data_base='2027-07-31' AND id_cliente=1").fetchone()[0] == 6


def test_e12_clock_is_one_and_survives_restart(demo):
    call(demo, 1, 'POST', 'demo/relogio/avancar', {'horas': 48})
    connect(demo, 1, 'SCR')
    with Database(demo.database.path).connect() as db:
        row = db.execute('SELECT ocorrido_em,registrado_em FROM autorizacoes_servicos_externos').fetchone()
    assert row['ocorrido_em'] == '2027-07-03T09:41:00Z'
    assert row['registrado_em'][:4] != '2027' or relogio.agora_real()[:4] == '2027'
    assert call(demo, 1, 'GET', 'demo/relogio')['offset_horas'] == 48


def test_append_only_tables_refuse_changes(demo):
    panel(demo, 1)
    with demo.database.connect() as db:
        for table in ('semantic_painel_dividas', 'posicoes_divida', 'evidencias_painel_dividas'):
            with pytest.raises(sqlite3.IntegrityError, match='append-only'):
                db.execute(f'UPDATE {table} SET id_cliente=2')
            with pytest.raises(sqlite3.IntegrityError, match='append-only'):
                db.execute(f'DELETE FROM {table}')


def test_old_database_is_upgraded_without_losing_rows(tmp_path):
    """tests/dados/banco_v1.sql é um banco gerado pela versão original do protótipo."""
    path = tmp_path / 'antigo.db'
    from pathlib import Path
    with sqlite3.connect(path) as db:
        db.executescript(Path('tests/dados/banco_v1.sql').read_text(encoding='utf-8'))
        before = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    with Database(path).connect() as db:
        after = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in before}
        assert {t: n for t, n in after.items() if t != 'modalidades_emprestimo'} == {t: n for t, n in before.items() if t != 'modalidades_emprestimo'}
        assert ALL_TABLES <= {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        assert db.execute("SELECT nome_completo FROM clientes WHERE id_cliente=1").fetchone()[0] == 'Nome Alterado'
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('DELETE FROM consentimentos_ofertas')
    copies = list(tmp_path.glob('antigo.antes-da-atualizacao-*.db'))
    assert len(copies) == 1
    stamp = copies[0].stat().st_mtime_ns
    Database(path)
    assert copies[0].stat().st_mtime_ns == stamp


def test_scenarios_load_only_when_asked_and_survive_reset(tmp_path):
    with Database(tmp_path / 'sem.db').connect() as db:
        assert db.execute('SELECT COUNT(*) FROM clientes').fetchone()[0] == 3
    database = Database(tmp_path / 'com.db', cenarios=True)
    database.reset()
    with database.connect() as db:
        assert db.execute('SELECT COUNT(*) FROM clientes').fetchone()[0] == 15
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        for account in db.execute('SELECT id_conta,saldo_atual FROM contas').fetchall():
            total = db.execute("SELECT SUM(CASE natureza WHEN 'CREDITO' THEN valor ELSE -valor END) FROM transacoes WHERE id_conta=?", (account['id_conta'],)).fetchone()[0]
            assert total == account['saldo_atual']


def test_template_is_a_working_modality(tmp_path, monkeypatch):
    """O molde que os squads copiam precisa funcionar do jeito que está (aqui, como Consignado)."""
    from pathlib import Path
    from types import ModuleType
    import httpx2 as httpx
    from app import modalidades
    from tests.conftest import running
    source = Path('app/modalidades/_template.py').read_text(encoding='utf-8')
    source = source.replace('EXEMPLO_MODALIDADE', 'CONSIGNADO').replace('exemplo-modalidade', 'consignado')
    module = ModuleType('molde')
    exec(compile(source, 'molde.py', 'exec'), module.__dict__)
    monkeypatch.setattr(modalidades, 'MODULES', [module if m.CODIGO == 'CONSIGNADO' else m for m in modalidades.MODULES])
    with running(tmp_path) as server, httpx.Client(base_url=server.url, trust_env=False, timeout=10) as client:
        def post(who, action, body):
            return client.post(f'/api/v1/clientes/{who}/consignado/{action}', headers={'X-Cliente-ID': str(who)}, json=body)
        ask = {'valor_solicitado': '5000.00', 'quantidade_parcelas': 12}
        assert post(1, 'simular', ask).json()['erro']['codigo'] == 'CLIENTE_INELEGIVEL'
        sim = post(2, 'simular', ask).json()['dados']
        assert sim['simulacao']['valor_parcela'] == '454.13' and sim['simulacao']['comprometimento_projetado_pct'] == '7.57'
        body = {**ask, 'id_simulacao': sim['id_simulacao'], 'id_conta_destino': 3, 'ciente_condicoes': True}
        assert post(2, 'contratar', {**body, 'ciente_condicoes': False}).status_code == 422
        done = post(2, 'contratar', body)
        assert done.status_code == 201 and done.json()['dados']['saldo_conta_atual'] == '7000.00' and len(done.json()['dados']['parcelas']) == 12
        assert post(2, 'contratar', body).json()['erro']['codigo'] == 'SIMULACAO_JA_CONTRATADA'
        panel_now = client.get('/api/v1/capacidades/painel-dividas/2', headers={'X-Cliente-ID': '2'}).json()['dados']['resumo_gold']
        assert panel_now['comprometimento_renda_pct'] == '7.57'


def test_renegotiation_swaps_the_contract_without_new_money(tmp_path):
    from types import SimpleNamespace
    from app.models import cents
    from app.nucleo.calculos import cronograma, taxa_mensal
    from app.nucleo.comum import BusinessError
    from app.nucleo.contratos import registrar_contrato
    from app.operations import Operations
    ops = Operations(Database(tmp_path / 'troca.db', cenarios=True))
    with ops.db.transaction() as db:
        # Só o contrato importa aqui; as faturas do cliente 107 entram no Painel pelo Squad 3.
        db.execute('DELETE FROM faturas_cartao WHERE id_cartao=107')

    def swap(value):
        body = SimpleNamespace(codigo_modalidade='RENEGOCIACAO', valor_solicitado=value, quantidade_parcelas=12, consumidor='TESTE', id_contrato_origem=1107)
        sim = ops.simulate_painel_dividas(107, body, 'x')
        rate = taxa_mensal('RENEGOCIACAO')
        return sim, registrar_contrato(ops, 107, codigo='RENEGOCIACAO', id_simulacao=sim['id_simulacao'], id_conta_destino=107, valor_cents=cents(value),
                                       prazo=12, taxa=rate, parcelas=cronograma('RENEGOCIACAO', cents(value), rate, 12), id_contrato_origem=1107)

    with pytest.raises(BusinessError) as error:
        swap('1500.00')
    assert error.value.code == 'VALOR_DIVERGENTE'
    sim, done = swap('1100.00')
    assert sim['simulacao']['valor_parcela'] == '104.02' and sim['simulacao']['comprometimento_atual_pct'] == '2.00'
    assert sim['simulacao']['comprometimento_projetado_pct'] == '2.08'
    assert done['saldo_conta_atual'] == '500.00' and done['emprestimo']['id_contrato_origem'] == 1107
    with ops.db.connect() as db:
        assert db.execute('SELECT status_emprestimo FROM emprestimos WHERE id_emprestimo=1107').fetchone()[0] == 'QUITADO'
    assert ops.build_painel_dividas(107, 'x')['resumo_gold']['parcela_mensal_consolidada'] == '104.02'


def test_contract_joins_an_open_transaction(tmp_path):
    """Pix no crédito: se a transferência falhar depois, o contrato também não fica gravado."""
    from types import SimpleNamespace
    from app.nucleo.calculos import cronograma, taxa_mensal
    from app.nucleo.contratos import registrar_contrato
    from app.operations import Operations
    ops = Operations(Database(tmp_path / 'junto.db', cenarios=True))
    body = SimpleNamespace(codigo_modalidade='CREDITO_NO_PIX', valor_solicitado='50.00', quantidade_parcelas=1, consumidor='TESTE', id_contrato_origem=None)
    sim = ops.simulate_painel_dividas(112, body, 'x')
    rate = taxa_mensal('CREDITO_NO_PIX')

    def record(fail):
        with ops.db.transaction() as db:
            registrar_contrato(ops, 112, codigo='CREDITO_NO_PIX', id_simulacao=sim['id_simulacao'], id_conta_destino=112, valor_cents=5_000, prazo=1, taxa=rate,
                               parcelas=cronograma('CREDITO_NO_PIX', 5_000, rate, 1), creditar_em_conta=False, codigo_e2e_pix=str(uuid4()), db=db)
            if fail:
                raise RuntimeError('falha depois do contrato')

    with pytest.raises(RuntimeError):
        record(True)
    assert len(ops.pix_credit_contracts(112)['itens']) == 1
    record(False)
    assert len(ops.pix_credit_contracts(112)['itens']) == 2
    assert ops.account_details(112, 112)['saldo_atual'] == '500.00'
