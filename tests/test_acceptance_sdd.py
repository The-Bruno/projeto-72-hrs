"""Treze critérios CHG-30, exercitados em HTTP/TCP e SQLite reais."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from uuid import uuid4
import pytest
from openapi_spec_validator import validate
from app.database import Database,TABLES,ALL_TABLES,one

def test_ca82_01_ten_tables_and_closed_routes(demo):
    with demo.database.connect() as db:
        assert {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") }==ALL_TABLES
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
    schema=demo.client.get('/openapi.json').json()
    assert len(schema['paths'])==21
    assert schema['openapi']=='3.0.3';validate(schema)
    assert schema['paths']['/api/v1/pix/transferencias']['post']['responses']['422']['content']['application/json']['schema']['$ref'].endswith('/Envelope')
    assert '/api/v1/contas/{id_conta}/depositos' not in schema['paths']
    assert '/api/v1/contas/{id_conta}/saques' not in schema['paths']
    for path in ['/api/v1/contas','/api/v1/operacoes/contas/1/contexto','/api/v1/motor/regras','/api/v1/emprestimos/simular','/external/banco-externo/v1/emprestimos/contratar']:
        r=demo.client.get(path);assert r.status_code==404
        assert set(r.json())=={'dados','erro','meta'}
    for path in ['/api/v1/contas/1/depositos','/api/v1/contas/1/saques']:
        r=demo.client.post(path,json={'valor':'10.00'});assert r.status_code==404
        assert set(r.json())=={'dados','erro','meta'}

def test_ca82_02_incompatible_database_is_not_destroyed(tmp_path):
    path=tmp_path/'other.db'
    with sqlite3.connect(path) as db:db.execute('CREATE TABLE legacy(id INTEGER)');db.execute('INSERT INTO legacy VALUES(7)')
    before=path.read_bytes()
    with pytest.raises(RuntimeError,match='incompatível'):Database(path)
    assert path.read_bytes()==before
    # CA95-01: schema extensivel aceita tabela adicional sem quebrar bancos existentes
    ext=tmp_path/'extensible.db'
    Database(ext)
    with sqlite3.connect(ext) as db:
        db.execute('CREATE TABLE modulo_futuro_601(id INTEGER PRIMARY KEY, nota TEXT)')
        db.execute("INSERT INTO modulo_futuro_601 VALUES(1,'ok')")
    reopened=Database(ext)
    with reopened.connect() as db:
        assert db.execute('SELECT nota FROM modulo_futuro_601 WHERE id=1').fetchone()[0]=='ok'
    script=Path('tools/rebuild_local_database.py').read_text(encoding='utf-8')
    assert "ROOT/'runtime'" in script and "'-wal','-shm','-journal'" in script and 'rmtree' not in script

def test_ca83_01_client_without_account_and_two_accounts(demo, without_account):
    assert len(demo.client.get('/api/v1/clientes/1/contas').json()['dados']['itens'])==2
    for resource in ['contas','cartoes','emprestimos']:
        r=demo.client.get(f'/api/v1/clientes/3/{resource}',headers={'X-Cliente-ID':'3'})
        assert r.status_code==200
        assert len(r.json()['dados']['itens'])==(0 if resource=='contas' else 1)
    loan=demo.client.get('/api/v1/clientes/3/emprestimos',headers={'X-Cliente-ID':'3'}).json()['dados']['itens'][0]
    assert loan['id_conta_destino'] is None
    assert demo.client.post('/api/v1/sessao/entrar',json={'id_cliente':3}).json()['dados']['id_conta_selecionada'] is None
    with demo.database.connect() as db:
        with pytest.raises(sqlite3.IntegrityError):db.execute('UPDATE contas SET id_cliente=999 WHERE id_conta=1')

def test_ca83_02_entry_uses_only_client_and_accounts(demo):
    interaction=str(uuid4())
    r=demo.client.post('/api/v1/sessao/entrar',json={'id_cliente':1},headers={'X-Interacao-ID':interaction})
    assert r.status_code==200 and r.json()['dados']['id_conta_selecionada']==1
    calls=demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']
    assert [c['endpoint'] for c in calls]==['/api/v1/sessao/entrar','/api/v1/clientes/1','/api/v1/clientes/1/contas']
    assert [c['servico_destino'] for c in calls]==['entrada','clientes','contas']
    root=calls[0]['call_id'];assert all(c['parent_call_id']==root for c in calls[1:])
    assert all(c['status_http']==200 for c in calls)
    assert demo.client.post('/api/v1/sessao/entrar',json={'id_cliente':99}).status_code==404
    with demo.database.transaction() as db:db.execute("UPDATE clientes SET status_cadastro='BLOQUEADO' WHERE id_cliente=1")
    assert demo.client.post('/api/v1/sessao/entrar',json={'id_cliente':1}).status_code==409

def test_ca84_01_statement_and_seed_reconcile(demo):
    for account,client in [(1,1),(2,1),(3,2),(4,3)]:
        statement=demo.client.get(f'/api/v1/contas/{account}/extrato',headers={'X-Cliente-ID':str(client)}).json()['dados']
        total=sum((Decimal(t['valor'])*(1 if t['natureza']=='CREDITO' else -1) for t in statement['itens']),Decimal(0))
        assert total==Decimal(statement['saldo_atual'])
        assert statement['itens']==sorted(statement['itens'],key=lambda t:(t['ocorrida_em'],t['id_transacao']),reverse=True)

def test_ca92_removed_deposit_withdraw_and_exact_pix_refusal(demo):
    import app.main as main_mod, app.models as models_mod, app.operations as ops_mod
    assert not hasattr(models_mod,'Movement')
    assert not hasattr(ops_mod.Operations,'movement')
    assert 'depositos' not in Path(main_mod.__file__).read_text(encoding='utf-8')
    assert 'saques' not in Path(main_mod.__file__).read_text(encoding='utf-8')
    before=demo.client.get('/api/v1/contas/1/extrato').json()['dados']
    for path in ['/api/v1/contas/1/depositos','/api/v1/contas/1/saques']:
        assert demo.client.post(path,json={'valor':'1.00'}).status_code==404
    for value in ['0.00','-1.00','1.001','NaN',True,1.00,'10000000000000.00']:
        assert demo.client.post('/api/v1/pix/transferencias',json=transfer_body(valor=value)).status_code==422
    assert demo.client.post('/api/v1/pix/transferencias',json=transfer_body(valor='1000.01')).status_code==422
    assert demo.client.get('/api/v1/contas/1/extrato').json()['dados']==before
    assert demo.client.post('/api/v1/pix/transferencias',json=transfer_body(valor='0.01')).json()['dados']['saldo_origem']=='999.99'
    with demo.database.transaction() as db:db.execute("UPDATE contas SET status_conta='BLOQUEADA' WHERE id_conta=1")
    assert demo.client.post('/api/v1/pix/transferencias',json=transfer_body(valor='1.00')).status_code==409

def transfer_body(**changes):
    return {'id_conta_origem':1,'chave_pix_destino':'mariana.demo@example.invalid','id_conta_destino_confirmada':3,'valor':'25.00','confirmo_destinatario':True}|changes

def test_ca84_03_concurrency_and_pix_rollback(demo,monkeypatch):
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:demo.client.post('/api/v1/pix/transferencias',json=transfer_body(valor='600.00')).status_code,range(2)))
    assert sorted(results)==[201,422]
    assert demo.client.get('/api/v1/contas/1').json()['dados']['saldo_atual']=='400.00'
    assert demo.client.get('/api/v1/contas/3',headers={'X-Cliente-ID':'2'}).json()['dados']['saldo_atual']=='2600.00'
    demo.database.reset()
    original=demo.database.ledger
    def fail_credit(db,account,operation,*args,**kwargs):
        if operation=='PIX_RECEBIDO':raise sqlite3.OperationalError('test failure')
        return original(db,account,operation,*args,**kwargs)
    monkeypatch.setattr(demo.database,'ledger',fail_credit)
    r=demo.client.post('/api/v1/pix/transferencias',json=transfer_body());assert r.status_code==503
    assert demo.client.get('/api/v1/contas/1').json()['dados']['saldo_atual']=='1000.00'
    assert demo.client.get('/api/v1/contas/3',headers={'X-Cliente-ID':'2'}).json()['dados']['saldo_atual']=='2000.00'
    with demo.database.connect() as db:assert db.execute("SELECT COUNT(*) FROM transacoes WHERE tipo_operacao LIKE 'PIX_%'").fetchone()[0]==0

def test_ca85_01_lookup_readonly_and_unknown_key_masked(demo):
    before=demo.client.get('/api/v1/contas/1/extrato').json()['dados']
    r=demo.client.post('/api/v1/pix/consultas',json={'chave_pix':'mariana.demo@example.invalid'})
    assert r.status_code==200 and r.json()['dados']['destinatario']['nome_completo']=='Mariana Boa Pagadora'
    interaction=str(uuid4());unknown='entrada-nao-cadastrada@example.invalid'
    assert demo.client.post('/api/v1/pix/consultas',json={'chave_pix':unknown},headers={'X-Interacao-ID':interaction}).status_code==404
    trace=demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').text
    assert unknown not in trace and 'CHAVE_NAO_CADASTRADA' in trace
    assert demo.client.get('/api/v1/contas/1/extrato').json()['dados']==before

def test_ca85_02_pix_pair_rechecks_and_does_not_use_credit(demo):
    for changes,status in [({'confirmo_destinatario':False},422),({'confirmo_destinatario':1},422),({'id_conta_destino_confirmada':2},409),({'chave_pix_destino':'carlos.demo@example.invalid','id_conta_destino_confirmada':1},422),({'valor':'1000.01'},422)]:
        assert demo.client.post('/api/v1/pix/transferencias',json=transfer_body(**changes)).status_code==status
    r=demo.client.post('/api/v1/pix/transferencias',json=transfer_body());assert r.status_code==201
    p=r.json()['dados'];assert p['debito']['valor']==p['credito']['valor']=='25.00'
    assert p['debito']['codigo_e2e_pix']==p['credito']['codigo_e2e_pix']==p['codigo_e2e_pix']
    assert p['saldo_origem']=='975.00'
    assert demo.client.get('/api/v1/contas/3',headers={'X-Cliente-ID':'2'}).json()['dados']['saldo_atual']=='2025.00'

def test_ca93_pix_blocks_self_transfer_and_self_lookup(demo):
    # CA93-02: consulta de chave do próprio titular retorna 422 MESMO_TITULAR
    r=demo.client.post('/api/v1/pix/consultas',json={'chave_pix':'carlos.demo@example.invalid'})
    assert r.status_code==422 and r.json()['erro']['codigo']=='MESMO_TITULAR'
    r_m=demo.client.post('/api/v1/pix/consultas',json={'chave_pix':'mariana.demo@example.invalid'},headers={'X-Cliente-ID':'2'})
    assert r_m.status_code==422 and r_m.json()['erro']['codigo']=='MESMO_TITULAR'
    # CA93-03: transferência da mesma conta (1->1) e entre contas próprias (poupança 2->corrente 1)
    for source_account in (1,2):
        res=demo.client.post('/api/v1/pix/transferencias',json=transfer_body(id_conta_origem=source_account,chave_pix_destino='carlos.demo@example.invalid',id_conta_destino_confirmada=1))
        assert res.status_code==422 and res.json()['erro']['codigo']=='MESMO_TITULAR'
    assert demo.client.get('/api/v1/contas/1').json()['dados']['saldo_atual']=='1000.00'
    assert demo.client.get('/api/v1/contas/2').json()['dados']['saldo_atual']=='500.00'
    # CA93-04: transferência entre titulares distintos continua permitida (Mariana -> Carlos)
    ok=demo.client.post('/api/v1/pix/transferencias',json={'id_conta_origem':3,'chave_pix_destino':'carlos.demo@example.invalid','id_conta_destino_confirmada':1,'valor':'10.00','confirmo_destinatario':True},headers={'X-Cliente-ID':'2'})
    assert ok.status_code==201 and ok.json()['dados']['saldo_origem']=='1990.00'
    assert demo.client.get('/api/v1/contas/1').json()['dados']['saldo_atual']=='1010.00'

def test_ca94_all_three_users_can_pix_each_other(demo):
    # CA94-03: bloqueio MESMO_TITULAR também para Pedro
    r_self=demo.client.post('/api/v1/pix/consultas',json={'chave_pix':'pedro.demo@example.invalid'},headers={'X-Cliente-ID':'3'})
    assert r_self.status_code==422 and r_self.json()['erro']['codigo']=='MESMO_TITULAR'
    r_tx=demo.client.post('/api/v1/pix/transferencias',json={'id_conta_origem':4,'chave_pix_destino':'pedro.demo@example.invalid','id_conta_destino_confirmada':4,'valor':'10.00','confirmo_destinatario':True},headers={'X-Cliente-ID':'3'})
    assert r_tx.status_code==422 and r_tx.json()['erro']['codigo']=='MESMO_TITULAR'
    # CA94-02: todas as 6 combinações ordenadas (3 clientes x 2 destinatários)
    users=[(1,1,'carlos.demo@example.invalid','Carlos Devedor'),(2,3,'mariana.demo@example.invalid','Mariana Boa Pagadora'),(3,4,'pedro.demo@example.invalid','Pedro Poupador')]
    for src_client,src_acc,_,_ in users:
        for dst_client,dst_acc,dst_key,dst_name in users:
            if src_client==dst_client:continue
            interaction=str(uuid4())
            lookup=demo.client.post('/api/v1/pix/consultas',json={'chave_pix':dst_key},headers={'X-Cliente-ID':str(src_client),'X-Interacao-ID':interaction})
            assert lookup.status_code==200 and lookup.json()['dados']['id_conta_destino']==dst_acc and lookup.json()['dados']['destinatario']['nome_completo']==dst_name
            trace=demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas',headers={'X-Cliente-ID':str(src_client)}).text
            assert dst_key in trace and 'CHAVE_NAO_CADASTRADA' not in trace
            tx=demo.client.post('/api/v1/pix/transferencias',json={'id_conta_origem':src_acc,'chave_pix_destino':dst_key,'id_conta_destino_confirmada':dst_acc,'valor':'5.00','confirmo_destinatario':True},headers={'X-Cliente-ID':str(src_client)})
            assert tx.status_code==201
    # Cada usuário enviou 2x5 e recebeu 2x5: saldos líquidos voltam ao valor inicial
    for client_id,acc_id,expected in [(1,1,'1000.00'),(2,3,'2000.00'),(3,4,'50000.00')]:
        assert demo.client.get(f'/api/v1/contas/{acc_id}',headers={'X-Cliente-ID':str(client_id)}).json()['dados']['saldo_atual']==expected

def test_ca86_01_products_readonly_and_isolated(demo):
    assert demo.client.get('/api/v1/clientes/3/cartoes',headers={'X-Cliente-ID':'1'}).status_code==403
    cards=demo.client.get('/api/v1/clientes/3/cartoes',headers={'X-Cliente-ID':'3'}).json()['dados']['itens']
    assert cards[0]['limite_disponivel']=='5000.00'
    assert demo.client.get('/api/v1/emprestimos/2/parcelas',headers={'X-Cliente-ID':'1'}).status_code==403
    assert len(demo.client.get('/api/v1/emprestimos/2/parcelas',headers={'X-Cliente-ID':'2'}).json()['dados']['itens'])==3
    assert demo.client.post('/api/v1/clientes/3/cartoes',json={}).status_code==405

def test_ca87_01_http_parentage_inspection_and_polling(demo):
    interaction=str(uuid4())
    r=demo.client.post('/api/v1/pix/transferencias',json=transfer_body(),headers={'X-Interacao-ID':interaction});assert r.status_code==201
    path=f'/api/v1/observabilidade/interacoes/{interaction}/chamadas'
    events=demo.client.get(path).json()['dados']
    assert len(events['itens'])==2 and events['finalizada']
    parent,child=events['itens'];assert child['parent_call_id']==parent['call_id']
    assert child['servico_origem']==parent['servico_destino']=='pix'
    assert child['endpoint']=='/api/v1/pix/consultas' and child['status_http']==200
    assert demo.client.get(path).json()['dados']==events
    demo.client.post('/api/v1/demo/reset',json={'confirmar':True})
    assert demo.client.get(path).status_code==404

def test_ca88_01_inline_assets_and_notebook_contract(demo):
    r=demo.client.get('/');assert r.status_code==200 and r.headers['cache-control']=='no-store'
    assert 'data:font/ttf;base64,' in r.text and 'data:image/png;base64,' in r.text
    assert '{{' not in r.text and 'data-offer=' not in r.text and 'id="offer-notice"' not in r.text
    assert '/depositos' not in r.text and '/saques' not in r.text and 'data-form="movement"' not in r.text
    notebook=json.loads(Path('colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
    assert all(not c.get('outputs') for c in notebook['cells'])
    text=''.join(''.join(c['source']) for c in notebook['cells'])
    assert 'serve_kernel_port_as_window(8000)' in text and 'Simulador Banestes' in text and 'BASICO_1' not in text
    health=demo.client.get('/api/v1/saude')
    assert health.status_code==200 and health.json()['dados']=={'status':'ok','versao':'1.0'}

def test_ca88_02_approved_scope_and_thirteen_criteria():
    document=Path('sdd/changes/CHG-30-nucleo-bancario-simples.md').read_text(encoding='utf-8')
    assert 'Aprovado explicitamente' in document
    for prefix in ['CA82-01','CA82-02','CA83-01','CA83-02','CA84-01','CA84-02','CA84-03','CA85-01','CA85-02','CA86-01','CA87-01','CA88-01','CA88-02']:assert prefix in document


def test_ca96_ca97_professional_data_and_fgts_rules(demo, tmp_path):
    # CA96-01: vínculos diferenciados (CLT_PRIVADO, CLT_PUBLICO, SERVIDOR_ESTATUTARIO) e salários
    expected = [
        (1, 'CLT_PRIVADO', '4000.00', True, '4500.00'),
        (2, 'CLT_PUBLICO', '6000.00', True, '18000.00'),
        (3, 'SERVIDOR_ESTATUTARIO', '8000.00', False, None),
    ]
    for cid, vinculo, salario, has_fgts, fgts_val in expected:
        hdr = {'X-Cliente-ID': str(cid)}
        prof = demo.client.get(f'/api/v1/clientes/{cid}/dados-profissionais', headers=hdr)
        assert prof.status_code == 200
        assert prof.json()['dados']['tipo_vinculo'] == vinculo
        assert prof.json()['dados']['salario_mensal'] == salario
        fgts = demo.client.get(f'/api/v1/clientes/{cid}/fgts', headers=hdr)
        assert fgts.status_code == 200
        assert fgts.json()['dados']['possui_fgts'] is has_fgts
        if has_fgts:
            assert fgts.json()['dados']['fgts']['saldo_disponivel'] == fgts_val
            assert fgts.json()['dados']['fgts']['saque_aniversario_ativo'] is True
        else:
            assert fgts.json()['dados']['fgts'] is None
        detail = demo.client.get(f'/api/v1/clientes/{cid}', headers=hdr).json()['dados']
        assert detail['dados_profissionais']['tipo_vinculo'] == vinculo
        assert (detail['saldo_fgts'] is not None) is has_fgts
    # Isolamento por titular
    assert demo.client.get('/api/v1/clientes/2/dados-profissionais', headers={'X-Cliente-ID': '1'}).status_code == 403
    assert demo.client.get('/api/v1/clientes/2/fgts', headers={'X-Cliente-ID': '1'}).status_code == 403
    # CA96-02: constraints SQLite (vínculo inválido, salário <= 0, duplicidade e saldo_disponivel > saldo_total)
    with demo.database.connect() as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE dados_profissionais SET tipo_vinculo='INVALIDO' WHERE id_cliente=1")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE dados_profissionais SET salario_mensal=0 WHERE id_cliente=1")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE saldos_fgts SET saldo_disponivel=saldo_total+1 WHERE id_cliente=1")
    # CA98-02: compatibilidade com banco legado de 10 tabelas (cria as 2 novas sem apagar dados)
    old_db = tmp_path / 'ten_tables.db'
    Database(old_db)
    with sqlite3.connect(old_db) as db:
        db.execute('DROP TABLE saldos_fgts')
        db.execute('DROP TABLE dados_profissionais')
        db.execute("UPDATE clientes SET nome_completo='Carlos Preservado' WHERE id_cliente=1")
    reopened = Database(old_db)
    with reopened.connect() as db:
        assert ALL_TABLES.issubset({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")})
        assert db.execute('SELECT nome_completo FROM clientes WHERE id_cliente=1').fetchone()[0] == 'Carlos Preservado'


def test_ca99_ca100_external_caixa_fgts_and_origin_classifier(demo):
    from app.http import origin_info
    # CA99-01: encadeamento HTTP real interno -> externo Caixa (FGTS)
    interaction = str(uuid4())
    r = demo.client.get('/api/v1/clientes/1/fgts', headers={'X-Cliente-ID': '1', 'X-Interacao-ID': interaction})
    assert r.status_code == 200
    assert r.json()['dados']['possui_fgts'] is True and r.json()['dados']['fgts']['saldo_disponivel'] == '4500.00'
    assert r.json()['meta']['origem_api'] == 'INTERNA' and r.json()['meta']['entidade_externa'] is None
    calls = demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']
    assert [c['endpoint'] for c in calls] == ['/api/v1/clientes/1/fgts', '/external/caixa/v1/fgts/1']
    parent, child = calls
    assert child['parent_call_id'] == parent['call_id']
    assert child['origem_api'] == 'EXTERNA_CAIXA' and child['entidade_externa'] == 'Caixa'
    assert child['response']['meta']['origem_api'] == 'EXTERNA_CAIXA'
    assert child['response']['meta']['entidade_externa'] == 'Caixa'
    # CA99-02: Pedro sem FGTS e isolamento de titular no endpoint externo
    r_pedro = demo.client.get('/api/v1/clientes/3/fgts', headers={'X-Cliente-ID': '3'})
    assert r_pedro.status_code == 200 and r_pedro.json()['dados'] == {'possui_fgts': False, 'fgts': None}
    assert demo.client.get('/external/caixa/v1/fgts/2', headers={'X-Cliente-ID': '1'}).status_code == 403
    # CA100-03: classificador reutilizavel para futuras APIs externas (Bacen Open Finance / SCR)
    assert origin_info('/api/v1/clientes/1') == ('INTERNA', None)
    assert origin_info('/external/caixa/v1/fgts/1') == ('EXTERNA_CAIXA', 'Caixa')
    assert origin_info('/external/open-finance/v1/clientes/1/obrigacoes') == ('EXTERNA_BACEN_OPEN_FINANCE', 'Bacen')
    assert origin_info('/external/scr/v1/clientes/1/carteira') == ('EXTERNA_BACEN_SCR', 'Bacen')


def test_ca101_loan_modalities_by_profile_and_http_chain(demo):
    def by_code(cid):
        interaction = str(uuid4())
        r = demo.client.get(f'/api/v1/clientes/{cid}/modalidades-emprestimo', headers={'X-Cliente-ID': str(cid), 'X-Interacao-ID': interaction})
        assert r.status_code == 200
        items = r.json()['dados']['itens']
        assert len(items) == 7
        return {m['codigo']: m for m in items}, interaction

    # CA101-01: Carlos (CLT_PRIVADO + FGTS)
    carlos, interaction = by_code(1)
    assert carlos['CONSIGNADO']['elegivel'] is False and carlos['CONSIGNADO']['motivo_indisponibilidade']
    assert carlos['EMPRESTIMO_CLT']['elegivel'] is True and carlos['EMPRESTIMO_CLT']['condicao_diferenciada'] is False
    assert carlos['SAQUE_FGTS']['elegivel'] is True
    assert carlos['CREDITO_PESSOAL']['elegivel'] is True
    # CA101-02: encadeamento HTTP real incluindo Caixa (FGTS) e Receita Federal (IRPF)
    calls = demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']
    assert [c['endpoint'] for c in calls] == [
        '/api/v1/clientes/1/modalidades-emprestimo',
        '/api/v1/clientes/1/dados-profissionais',
        '/api/v1/clientes/1/fgts',
        '/external/caixa/v1/fgts/1',
        '/api/v1/clientes/1/restituicao-ir',
        '/external/receita/v1/irpf/1',
    ]
    assert calls[3]['origem_api'] == 'EXTERNA_CAIXA' and calls[3]['parent_call_id'] == calls[2]['call_id']
    assert calls[5]['origem_api'] == 'EXTERNA_RECEITA_FEDERAL' and calls[5]['entidade_externa'] == 'Receita Federal' and calls[5]['parent_call_id'] == calls[4]['call_id']
    assert demo.client.get('/api/v1/clientes/2/modalidades-emprestimo', headers={'X-Cliente-ID': '1'}).status_code == 403
    # Mariana (CLT_PUBLICO + FGTS): Consignado e CLT habilitados com condicao diferenciada
    mariana, _ = by_code(2)
    assert mariana['CONSIGNADO']['elegivel'] is True and mariana['CONSIGNADO']['condicao_diferenciada'] is True
    assert mariana['EMPRESTIMO_CLT']['elegivel'] is True and mariana['EMPRESTIMO_CLT']['condicao_diferenciada'] is True
    assert mariana['SAQUE_FGTS']['elegivel'] is True
    # Pedro (SERVIDOR_ESTATUTARIO sem FGTS): Consignado habilitado; CLT e FGTS desabilitados
    pedro, _ = by_code(3)
    assert pedro['CONSIGNADO']['elegivel'] is True
    assert pedro['EMPRESTIMO_CLT']['elegivel'] is False and pedro['EMPRESTIMO_CLT']['motivo_indisponibilidade']
    assert pedro['SAQUE_FGTS']['elegivel'] is False and pedro['SAQUE_FGTS']['motivo_indisponibilidade']


def test_ca104_ca105_ca106_anticipation_receita_and_migration(demo, tmp_path):
    # CA104-01: encadeamento HTTP real para Receita Federal
    interaction = str(uuid4())
    r = demo.client.get('/api/v1/clientes/2/restituicao-ir', headers={'X-Cliente-ID': '2', 'X-Interacao-ID': interaction})
    assert r.status_code == 200
    assert r.json()['dados']['possui_restituicao'] is True
    assert r.json()['dados']['restituicao']['valor_restituicao'] == '2500.00'
    assert r.json()['dados']['restituicao']['banco_destino_restituicao'] == 'BANESTES'
    calls = demo.client.get(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas', headers={'X-Cliente-ID': '2'}).json()['dados']['itens']
    assert [c['endpoint'] for c in calls] == ['/api/v1/clientes/2/restituicao-ir', '/external/receita/v1/irpf/2']
    assert calls[1]['origem_api'] == 'EXTERNA_RECEITA_FEDERAL' and calls[1]['entidade_externa'] == 'Receita Federal'
    assert demo.client.get('/external/receita/v1/irpf/2', headers={'X-Cliente-ID': '1'}).status_code == 403

    # CA105-01: critérios reais de 13º e IR nos 3 perfis
    def ant(cid):
        items = demo.client.get(f'/api/v1/clientes/{cid}/modalidades-emprestimo', headers={'X-Cliente-ID': str(cid)}).json()['dados']['itens']
        return next(m for m in items if m['codigo'] == 'ANTECIPACAO_CREDITO')

    c1, c2, c3 = ant(1), ant(2), ant(3)
    assert c1['elegivel'] is True and c1['detalhes']['decimo_terceiro']['elegivel'] is True and c1['detalhes']['decimo_terceiro']['avos_13'] == 12
    assert c1['detalhes']['restituicao_ir']['elegivel'] is False and 'SICOOB' in c1['detalhes']['restituicao_ir']['motivo_indisponibilidade']
    assert c2['elegivel'] is True and c2['detalhes']['decimo_terceiro']['elegivel'] is True and c2['detalhes']['restituicao_ir']['elegivel'] is True
    assert c3['elegivel'] is True and c3['detalhes']['decimo_terceiro']['elegivel'] is False and c3['detalhes']['restituicao_ir']['elegivel'] is True

    # Caso de borda: AUTONOMO + IR em MALHA_FINA torna ANTECIPACAO_CREDITO inelegivel
    with demo.database.transaction() as db:
        db.execute("UPDATE dados_profissionais SET tipo_vinculo='AUTONOMO' WHERE id_cliente=1")
        db.execute("UPDATE restituicoes_ir SET status_lote='MALHA_FINA' WHERE id_cliente=1")
    blocked = ant(1)
    assert blocked['elegivel'] is False and blocked['motivo_indisponibilidade']

    # CA106-02: migração aditiva segura de banco anterior sem banco_recebimento_salario e sem restituicoes_ir
    legacy_path = tmp_path / 'pre_chg40.db'
    Database(legacy_path)
    with sqlite3.connect(legacy_path) as db:
        db.execute('DROP TABLE restituicoes_ir')
        db.execute('ALTER TABLE dados_profissionais DROP COLUMN banco_recebimento_salario')
        db.execute("UPDATE clientes SET nome_completo='Carlos Migrado' WHERE id_cliente=1")
    reopened = Database(legacy_path)
    with reopened.connect() as db:
        assert 'restituicoes_ir' in {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert 'banco_recebimento_salario' in {r[1] for r in db.execute('PRAGMA table_info(dados_profissionais)')}
        assert db.execute('SELECT nome_completo FROM clientes WHERE id_cliente=1').fetchone()[0] == 'Carlos Migrado'
