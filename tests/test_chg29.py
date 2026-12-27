"""Execução local das células; Git/pip e UI Google simulados explicitamente."""
import ast
import builtins
from contextlib import closing, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import httpx2
import uvicorn
from tools.colab_runtime import configurar_banco, aguardar_servidor
from tests import test_acceptance_sdd as helpers

ROOT = Path(__file__).resolve().parents[1]


def notebook():
    return json.loads((ROOT / 'colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))


def code_cells():
    return [''.join(cell['source']) for cell in notebook()['cells'] if cell['cell_type'] == 'code']


class ColabCells(unittest.TestCase):
    def first_cell(self, existing=False, loaded=False, fail=None):
        commands, output = [], StringIO()
        fake_sys = SimpleNamespace(executable=sys.executable, version_info=sys.version_info,
                                   modules={'app.main': object()} if loaded else {})
        original_import = builtins.__import__
        def importing(name, *args, **kwargs):
            return fake_sys if name == 'sys' else original_import(name, *args, **kwargs)
        def run(command, **kwargs):
            self.assertTrue(kwargs['check'])
            commands.append(command)
            if fail and fail in command:
                raise subprocess.CalledProcessError(1, command)
        with patch('builtins.__import__', side_effect=importing), \
             patch.object(Path, 'exists', return_value=existing), patch('os.chdir'), \
             patch('subprocess.run', side_effect=run), \
             patch('subprocess.check_output', return_value='synthetic-commit\n'), redirect_stdout(output):
            if loaded or fail:
                with self.assertRaises((RuntimeError, subprocess.CalledProcessError)):
                    exec(code_cells()[0], {})
            else:
                exec(code_cells()[0], {})
        return commands, output.getvalue()

    def test_ca81_01_and_02_clone_or_update_without_deletion(self):
        commands, output = self.first_cell()
        self.assertEqual(commands[0][0:4], ('git', 'clone', '--branch', 'main'))
        self.assertIn('desafio-72-hrs-v2.git', commands[0][4])
        self.assertIn('requirements.txt', commands[1])
        self.assertIn('tools/check_colab_dependencies.py', commands[2])
        self.assertIn('tools/fetch_vendor.py', commands[3])
        self.assertIn('synthetic-commit', output)
        commands, _ = self.first_cell(existing=True)
        self.assertEqual(commands[0][-2:], ('pull', '--ff-only'))

    def test_ca81_03_and_04_loaded_code_and_preparation_failures_stop(self):
        commands, output = self.first_cell(loaded=True)
        self.assertEqual(commands, [])
        self.assertNotIn('Commit:', output)
        for stage in ['clone', 'pull', 'pip', 'tools/check_colab_dependencies.py', 'tools/fetch_vendor.py']:
            with self.subTest(stage=stage):
                _, output = self.first_cell(existing=stage == 'pull', fail=stage)
                self.assertNotIn('Commit:', output)

    def test_ca81_06_drive_restores_only_missing_database_and_closes_files(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ):
            root = Path(directory)
            local, drive = root / 'runtime/local.db', root / 'drive'
            backup = drive / 'MyDrive/BanestesDemo/simulador.db'
            backup.parent.mkdir(parents=True)
            with closing(sqlite3.connect(backup)) as db:
                db.execute('CREATE TABLE sample (value TEXT)')
                db.execute("INSERT INTO sample VALUES ('backup')")
                db.commit()
            mount = Mock()
            google = SimpleNamespace(drive=SimpleNamespace(mount=mount))
            with patch.dict(sys.modules, {'google.colab': google}):
                self.assertIsNone(configurar_banco(local))
                mount.assert_not_called()
                self.assertNotIn('BANESTES_BACKUP_PATH', os.environ)
                self.assertEqual(configurar_banco(local, True, drive), backup)
                mount.assert_called_once_with(str(drive))
                with closing(sqlite3.connect(local)) as db:
                    self.assertEqual(db.execute('SELECT value FROM sample').fetchone()[0], 'backup')
                    db.execute("UPDATE sample SET value='local'"); db.commit()
                configurar_banco(local, True, drive)
                with closing(sqlite3.connect(local)) as db:
                    self.assertEqual(db.execute('SELECT value FROM sample').fetchone()[0], 'local')
                self.assertFalse(local.with_suffix('.restore.tmp').exists())
            self.assertEqual(os.environ['BANESTES_DB_PATH'], str(local))
            self.assertEqual(os.environ['BANESTES_BACKUP_PATH'], str(backup))

    def test_ca81_07_notebook_is_shorter_numbered_and_deterministic(self):
        cells, codes = notebook()['cells'], code_cells()
        self.assertEqual(len(codes), 6)  # Quatro principais e dois opcionais.
        for number, source in enumerate(codes[:4], 1):
            self.assertTrue(source.startswith(f'# CÉLULA {number}'))
        for cell in cells:
            if cell['cell_type'] == 'code':
                ast.parse(''.join(cell['source']))
                self.assertEqual(cell['outputs'], []); self.assertIsNone(cell['execution_count'])
        before = json.loads((ROOT / 'tests/fixtures/colab-chg29-baseline.json').read_text())
        self.assertLess(sum(len(code.splitlines()) for code in codes[:4]), sum(before['physical_lines']))
        raw = (ROOT / 'colab/simulador_banestes.ipynb').read_bytes()
        subprocess.run([sys.executable, str(ROOT / 'tools/build_notebook.py')], check=True)
        self.assertEqual(raw, (ROOT / 'colab/simulador_banestes.ipynb').read_bytes())

    def test_ca81_08_google_window_and_disabled_optional_cells(self):
        show = Mock()
        google = SimpleNamespace(output=SimpleNamespace(serve_kernel_port_as_window=show))
        with patch.dict(sys.modules, {'google.colab': google}), redirect_stdout(StringIO()):
            exec(code_cells()[3], {})
        show.assert_called_once_with(8000)
        # Sem namespaces preparados: qualquer execução indevida dos opcionais falha.
        with patch('subprocess.run') as run, patch('subprocess.Popen') as popen:
            for code in code_cells()[4:]:
                exec(code, {})
            run.assert_not_called(); popen.assert_not_called()

    def test_ca81_01_05_08_real_notebook_startup_and_repetition(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ):
            with closing(socket.socket()) as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            namespace = {'Path': Path}
            cell2 = code_cells()[1].replace('/content/banestes-runtime/simulador.db', (Path(directory) / 'local.db').as_posix())
            cell3 = code_cells()[2].replace('port=8000', f'port={port}').replace('127.0.0.1:8000', f'127.0.0.1:{port}')
            try:
                with redirect_stdout(StringIO()):
                    exec(cell2, namespace); exec(cell3, namespace)
                thread = namespace['banestes_thread']
                with redirect_stdout(StringIO()):
                    exec(cell3, namespace)
                self.assertIs(namespace['banestes_thread'], thread)
                with httpx2.Client(base_url=f'http://127.0.0.1:{port}', trust_env=False) as client:
                    self.assertEqual(client.get('/api/v1/saude').status_code, 200)
                    self.assertEqual(len(client.get('/api/v1/contas').json()['dados']['itens']), 3)
                    response = client.get('/')
                    self.assertEqual(response.headers['cache-control'], 'no-store')
                    self.assertIn('data:image/', response.text)
                    self.assertIn('<style>', response.text)
                self.assertFalse(namespace['PERSISTIR_NO_DRIVE'])
                self.assertEqual(namespace['banestes_app'].state.transport.base_url, f'http://127.0.0.1:{port}')
            finally:
                if 'banestes_server' in namespace:
                    namespace['banestes_server'].should_exit = True
                    namespace['banestes_thread'].join(5)
                    self.assertFalse(namespace['banestes_thread'].is_alive())

    def test_ca81_05_foreign_http_200_does_not_imply_success(self):
        class Healthy(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers()
            def log_message(self, *args):
                pass
        foreign = ThreadingHTTPServer(('127.0.0.1', 0), Healthy)
        worker = threading.Thread(target=foreign.serve_forever, daemon=True); worker.start()
        self.addCleanup(foreign.server_close); self.addCleanup(foreign.shutdown)
        from app.main import create_app
        with tempfile.TemporaryDirectory() as directory:
            app = create_app(str(Path(directory) / 'local.db'))
            server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=foreign.server_port, log_level='error'))
            failures = []
            def start():
                try:
                    server.run()
                except SystemExit as error:
                    failures.append(error.code)  # Bind recusado; evita warning não tratado da thread no teste.
            thread = threading.Thread(target=start, daemon=True); thread.start()
            try:
                with self.assertRaisesRegex(RuntimeError, 'não iniciou|prazo'):
                    aguardar_servidor(server, thread, timeout=2)
            finally:
                server.should_exit = True; thread.join(5)
            self.assertTrue(failures)
            self.assertFalse(server.started)

    def test_ca81_05_unresponsive_startup_has_bounded_wait(self):
        server = SimpleNamespace(started=False, should_exit=False, config=SimpleNamespace(port=8000))
        with self.assertRaisesRegex(RuntimeError, 'prazo'):
            aguardar_servidor(server, SimpleNamespace(is_alive=lambda: True), timeout=.05)
        self.assertTrue(server.should_exit)


class PersistentDatabase(unittest.TestCase):
    setUp, tearDown = helpers.HttpAcceptance.setUp, helpers.HttpAcceptance.tearDown
    call, consent, simulate = helpers.HttpAcceptance.call, helpers.HttpAcceptance.consent, helpers.HttpAcceptance.simulate

    def test_ca81_02_update_preserves_finances_proofs_and_migrations(self):
        self.consent()
        simulation = self.simulate().json()['dados']['simulacao_id']
        result = self.call('/api/v1/emprestimos/contratar', 'POST', {
            'conta_id': 'ACC-02', 'simulacao_id': simulation,
            'aceito_condicoes': True, 'ciencia_alerta': False,
        }, 'chg29-preserve')
        self.assertEqual(result.status_code, 201, result.text)
        def snapshot(store):
            with store.connect() as db:
                tables = ['contas', 'contratos_credito', 'parcelas_credito', 'audit_evidencias', 'schema_migrations']
                return {table: [tuple(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY rowid')] for table in tables}
        before = snapshot(self.app.state.store)
        with patch.dict(os.environ):
            configurar_banco(self.app.state.store.path)
            from app.main import create_app
            updated = create_app(self.app.state.store.path)
        self.assertEqual(before, snapshot(updated.state.store))
