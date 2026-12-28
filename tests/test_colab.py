"""Persistência opcional só aceita a base simples, sem importar o legado."""
import ast
import json
import sqlite3
import sys
from pathlib import Path
from types import ModuleType,SimpleNamespace
import pytest
from app.database import Database,check_schema
from tools.colab_runtime import configurar_banco,iniciar_tunel_cloudflare

def fake_drive(monkeypatch):
    google=ModuleType('google');colab=ModuleType('google.colab')
    colab.drive=SimpleNamespace(mount=lambda _:None);google.colab=colab
    monkeypatch.setitem(sys.modules,'google',google);monkeypatch.setitem(sys.modules,'google.colab',colab)

def test_legacy_local_not_restored_or_modified(tmp_path):
    legacy=tmp_path/'legacy.db'
    with sqlite3.connect(legacy) as db:db.execute('CREATE TABLE legacy(id INTEGER)')
    before=legacy.read_bytes()
    with pytest.raises(RuntimeError,match='legado'):configurar_banco(legacy)
    assert legacy.read_bytes()==before

def test_drive_legacy_is_not_copied(tmp_path,monkeypatch):
    fake_drive(monkeypatch)
    drive=tmp_path/'drive';backup=drive/'MyDrive/SimuladorBanestes/simulador.db';backup.parent.mkdir(parents=True)
    with sqlite3.connect(backup) as db:db.execute('CREATE TABLE old(id INTEGER)')
    local=tmp_path/'local.db';before=backup.read_bytes()
    with pytest.raises(RuntimeError,match='incompatível'):configurar_banco(local,True,drive)
    assert not local.exists() and backup.read_bytes()==before

def test_basic_backup_restores_only_when_local_missing(tmp_path,monkeypatch):
    fake_drive(monkeypatch)
    drive=tmp_path/'drive';backup=drive/'MyDrive/SimuladorBanestes/simulador.db'
    database=Database(tmp_path/'source.db',backup)
    with database.transaction() as db:db.execute("UPDATE clientes SET nome_completo='Cliente Backup Demo' WHERE id_cliente=1")
    database.backup()
    local=tmp_path/'local.db';configurar_banco(local,True,drive)
    with sqlite3.connect(local) as db:
        assert check_schema(db)
        assert db.execute('SELECT nome_completo FROM clientes WHERE id_cliente=1').fetchone()[0]=='Cliente Backup Demo'
        db.execute("UPDATE clientes SET nome_completo='Cliente Local Demo' WHERE id_cliente=1")
    configurar_banco(local,True,drive)
    with sqlite3.connect(local) as db:assert db.execute('SELECT nome_completo FROM clientes WHERE id_cliente=1').fetchone()[0]=='Cliente Local Demo'

def test_notebook_four_main_cells_valid_and_reproducible():
    before=Path('colab/simulador_banestes.ipynb').read_bytes()
    import subprocess
    subprocess.run([sys.executable,'tools/build_notebook.py'],check=True)
    assert Path('colab/simulador_banestes.ipynb').read_bytes()==before
    notebook=json.loads(before)
    codes=[c for c in notebook['cells'] if c['cell_type']=='code']
    assert len(codes)==6
    for cell in codes:ast.parse(''.join(cell['source']));assert cell['outputs']==[]
    main=''.join(''.join(c['source']) for c in codes[:4])
    assert '/content/simulador.db' in main
    assert 'BASICO_1' not in main
    assert main.count('CÉLULA ')==4
    assert 'iniciar_tunel_cloudflare' in ''.join(codes[4]['source'])


def test_ca139_cloudflare_tunnel_url_capture_and_error(tmp_path):
    bin_path = tmp_path / 'cloudflared'
    bin_path.write_text('stub', encoding='utf-8')
    seen_cmd = []

    class FakeProc:
        def __init__(self, lines):
            self.stdout = iter(lines)
            self.terminated = False
        def terminate(self):
            self.terminated = True

    def launch(cmd):
        seen_cmd.extend(cmd)
        return FakeProc([
            'INF Requesting new quick Tunnel...\n',
            'INF |  https://demo-banestes-123.trycloudflare.com  |\n',
        ])

    proc, url = iniciar_tunel_cloudflare(
        porta=8000,
        timeout=5,
        binario=bin_path,
        launcher=launch,
    )
    assert url == 'https://demo-banestes-123.trycloudflare.com' and not proc.terminated
    assert '--protocol' in seen_cmd and 'http2' in seen_cmd

    failing = FakeProc(['ERR unable to connect to cloudflare\n'])
    with pytest.raises(RuntimeError, match='URL pública do Cloudflare'):
        iniciar_tunel_cloudflare(porta=8000, timeout=2, binario=bin_path, launcher=lambda cmd: failing)
    assert failing.terminated


def test_ca142_inline_index_is_lightweight_and_gzipped(tmp_path):
    import gzip
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.web.rendering import render_page

    raw = render_page().body
    assert len(raw) < 1_000_000
    assert len(gzip.compress(raw)) < 450_000

    app = create_app(db_path=tmp_path / 'gzip.db')
    with TestClient(app) as client:
        res = client.get('/', headers={'Accept-Encoding': 'gzip'})
        assert res.status_code == 200
        assert res.headers.get('cache-control') == 'no-store'
        assert res.headers.get('content-encoding') == 'gzip'
        assert 'data:image/png;base64,' in res.text and 'data:font/ttf;base64,' in res.text


def test_ca143_ca144_confluence_link_and_colab_secrets(monkeypatch):
    from app.web.rendering import render_page

    monkeypatch.delenv('BANESTES_CONFLUENCE_URL', raising=False)
    html_empty = render_page().body.decode('utf-8')
    assert 'Documentação (Confluence)' not in html_empty
    assert '{{CONFLUENCE_MENU_ITEM}}' not in html_empty

    for invalid in ('javascript:alert(1)', 'http://insecure.example/doc', 'https://a b.com'):
        monkeypatch.setenv('BANESTES_CONFLUENCE_URL', invalid)
        html_bad = render_page().body.decode('utf-8')
        assert 'Documentação (Confluence)' not in html_bad
        assert 'javascript:' not in html_bad

    valid = 'https://exemplo.atlassian.net/wiki/spaces/DOC/pages/123?a=1&b=2'
    monkeypatch.setenv('BANESTES_CONFLUENCE_URL', valid)
    html_ok = render_page().body.decode('utf-8')
    assert 'Documentação (Confluence)' in html_ok
    assert 'href="https://exemplo.atlassian.net/wiki/spaces/DOC/pages/123?a=1&amp;b=2"' in html_ok
    assert 'target="_blank" rel="noopener noreferrer"' in html_ok

    notebook = json.loads(Path('colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
    codes = [c for c in notebook['cells'] if c['cell_type'] == 'code']
    cell3 = ''.join(codes[2]['source'])
    assert 'BANESTES_CONFLUENCE_URL' in cell3 and 'CONFLUENCE_URL' in cell3 and 'userdata.get' in cell3
    assert 'atlassian.net' not in ''.join(''.join(c['source']) for c in notebook['cells'])


def test_squads_notebook_points_to_this_repository():
    """O notebook dos squads baixa deste repositório e oferece uma branch por squad."""
    notebook = json.loads(Path('colab/squads.ipynb').read_text(encoding='utf-8'))
    codes = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    assert len(codes) == 4
    for code in codes:
        ast.parse(code)
    assert 'https://github.com/The-Bruno/projeto-72-hrs.git' in codes[0]
    for folder in ('s1_consentimento', 's2_perfil', 's3_painel', 's4_ofertas', 's5_contratos'):
        assert f"squad-{folder[1:].replace('_', '-')}" in codes[0]
    assert 'cenarios=True' in codes[1] and 'tools/placar.py' in codes[3]
