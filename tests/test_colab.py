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

    class FakeProc:
        def __init__(self, lines):
            self.stdout = iter(lines)
            self.terminated = False
        def terminate(self):
            self.terminated = True

    proc, url = iniciar_tunel_cloudflare(
        porta=8000,
        timeout=5,
        binario=bin_path,
        launcher=lambda cmd: FakeProc([
            'INF Requesting new quick Tunnel...\n',
            'INF |  https://demo-banestes-123.trycloudflare.com  |\n',
        ]),
    )
    assert url == 'https://demo-banestes-123.trycloudflare.com' and not proc.terminated

    failing = FakeProc(['ERR unable to connect to cloudflare\n'])
    with pytest.raises(RuntimeError, match='URL pública do Cloudflare'):
        iniciar_tunel_cloudflare(porta=8000, timeout=2, binario=bin_path, launcher=lambda cmd: failing)
    assert failing.terminated
