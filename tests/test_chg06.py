"""CHG-06: fronteiras arquiteturais e equivalência com o contrato anterior à refatoração."""
import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from tests import test_acceptance_sdd as helpers

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=Path(__file__).with_name('fixtures')


def fixture(name):
    return json.loads((FIXTURES/name).read_text(encoding='utf-8'))


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP ausentes')
class ModularArchitecture(unittest.TestCase):
    def test_chg06_ca01_module_boundaries_and_side_effect_free_imports(self):
        for folder in [ROOT/'app/api/routers',ROOT/'app/services',ROOT/'app/engine',ROOT/'app/capabilities']:
            for path in folder.rglob('*.py'):
                tree=ast.parse(path.read_text(encoding='utf-8'))
                for node in ast.walk(tree):
                    if isinstance(node,ast.Constant) and isinstance(node.value,str):
                        self.assertIsNone(re.match(r'\s*(SELECT|UPDATE|INSERT|DELETE)\s',node.value,re.I),str(path))
                    if 'services' in path.parts and isinstance(node,(ast.Import,ast.ImportFrom)):
                        modules=[node.module or ''] if isinstance(node,ast.ImportFrom) else [a.name for a in node.names]
                        self.assertTrue(all(not name.startswith(('fastapi','starlette','httpx')) for name in modules),str(path))
        main=ast.parse((ROOT/'app/main.py').read_text(encoding='utf-8'))
        self.assertEqual([n.name for n in main.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))],['create_app'])
        self.assertFalse(any(isinstance(n,ast.ClassDef) for n in ast.walk(main)))
        script='''import importlib, pkgutil, socket, threading
from unittest.mock import patch
with patch.object(socket.socket, 'connect', side_effect=AssertionError('network on import')), patch.object(threading.Thread, 'start', side_effect=AssertionError('thread on import')):
    import app
    for module in pkgutil.walk_packages(app.__path__, 'app.'):
        importlib.import_module(module.name)
'''
        with tempfile.TemporaryDirectory() as directory:
            environment=os.environ|{'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1',
                                     'BANESTES_DB_PATH':str(Path(directory)/'must-not-exist.db')}
            result=subprocess.run([sys.executable,'-c',script],cwd=directory,env=environment,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(list(Path(directory).iterdir()),[])

    def test_chg06_ca01_factories_isolate_mutable_components(self):
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        with tempfile.TemporaryDirectory() as directory:
            first=create_app(str(Path(directory)/'first.db'))
            second=create_app(str(Path(directory)/'second.db'))
            for key in ['store','transport','gate','services']:
                self.assertIsNot(getattr(first.state,key),getattr(second.state,key))
            with TestClient(first) as one,TestClient(second) as two:
                one_session=one.get('/api/v1/demo/estado').json()['dados']['sessao_id']
                two_session=two.get('/api/v1/demo/estado').json()['dados']['sessao_id']
                self.assertNotEqual(one_session,two_session)
                response=one.post('/api/v1/sessao/entrar',json={'conta_id':'ACC-01'})
                self.assertFalse(response.json()['auditoria']['registrada'])
                self.assertFalse(two.get('/api/v1/contas').json()['auditoria']['registrada'])
            with first.state.store.connect() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0],0)
                self.assertEqual(db.execute("SELECT count(*) FROM audit_evidencias WHERE acao='SESSAO_ENTRADA'").fetchone()[0],0)
                self.assertEqual(db.execute('SELECT count(DISTINCT correlation_id) FROM audit_evidencias').fetchone()[0],0)
            with second.state.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0],0)

    def test_chg06_ca02_entire_openapi_matches_pre_refactor_contract(self):
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        with tempfile.TemporaryDirectory() as directory:
            app=create_app(str(Path(directory)/'contract.db'))
            with TestClient(app) as client:actual=client.get('/openapi.json').json()
        expected=fixture('openapi-v1-chg05.json')
        changes=fixture('openapi-chg11-overlay.json')
        self.assertEqual(set(changes['paths']),{'/api/v1/emprestimos/simular','/api/v1/emprestimos/contratar','/api/v1/pix/confirmar'})
        self.assertFalse(set(changes['schemas']) & set(expected['components']['schemas']))
        expected['paths'].update(changes['paths'])
        expected['components']['schemas'].update(changes['schemas'])
        delta=fixture('openapi-chg12-overlay.json')
        expected['paths'].update(delta['paths'])
        expected['components']['schemas'].update(delta['schemas'])
        expected['components'].update(delta['components'])
        delta13=fixture('openapi-chg13-overlay.json')
        expected['paths'].update(delta13['paths'])
        expected['components']['schemas'].update(delta13['schemas'])
        # FastAPI 0.168.5 adds optional framework metadata; business envelopes are unchanged.
        delta17=fixture('openapi-chg17-overlay.json')
        expected['components']['schemas']['ValidationError']['properties'].update(delta17['ValidationError_optional_properties'])
        from tests.evolution import apply_openapi
        apply_openapi(expected)
        self.assertEqual(actual,expected)

    def test_chg06_ca03_ca04_reopen_preserves_existing_data_and_ddl(self):
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        now=datetime(2026,12,24,12,tzinfo=timezone.utc)
        def snapshot(app):
            with app.state.store.connect() as db:
                tables=[row['name'] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                # Table names come exclusively from sqlite_master, never from an API argument.
                data={table:[dict(r) for r in db.execute('SELECT * FROM "'+table+'"')] for table in tables}
                ddl=[dict(r) for r in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name')]
            return data,ddl
        with tempfile.TemporaryDirectory() as directory:
            database=str(Path(directory)/'existing.db')
            app=create_app(database,clock=lambda:now)
            with TestClient(app) as client:
                self.assertEqual(client.post('/api/v1/consentimentos/open-finance/ACC-02',json={'autorizar':True,'versao_esperada':0}).status_code,200)
                panel=client.get('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES').json()['dados']
                simulation=client.post('/api/v1/emprestimos/simular',json={'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12})
                self.assertEqual(simulation.status_code,200)
            before,ddl=snapshot(app)
            self.assertEqual(ddl,__import__('tests.evolution',fromlist=['expected_ddl']).expected_ddl())
            reopened=create_app(database,clock=lambda:now)
            self.assertEqual(snapshot(reopened),(before,ddl))
            with TestClient(reopened) as client:
                # Cached data must reuse the existing semantic execution after restart.
                response=client.get('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=MOTOR_CREDITO_RISCO')
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json()['dados'],panel)
            after,_=snapshot(reopened)
            original=before['audit_evidencias']
            self.assertEqual(after['audit_evidencias'][:len(original)],original)

    def test_chg06_ca05_ca07_assets_remain_identical_and_inline(self):
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        paths={'index.html':'templates/index.html','style.css':'static/css/style.css','app.js':'static/js/app.js',
               'nunito.ttf':'static/fonts/nunito/nunito.ttf','NUNITO-OFL.txt':'static/fonts/nunito/NUNITO-OFL.txt',
               'chart.umd.js':'static/vendor/chartjs/chart.umd.js'}
        # Explicit approved visual changes; historical CHG-05/07 hashes remain untouched.
        overrides=fixture('assets-chg07.json')
        self.assertEqual(set(overrides),{'style.css','app.js'})
        menu_overrides=fixture('assets-chg08.json')
        self.assertEqual(set(menu_overrides),{'style.css','index.html'})
        overrides.update(menu_overrides)
        flow_overrides=fixture('assets-chg09.json')
        self.assertEqual(set(flow_overrides),{'style.css','index.html','app.js'})
        overrides.update(flow_overrides)
        readability_overrides=fixture('assets-chg10.json')
        self.assertEqual(set(readability_overrides),{'style.css'})
        overrides.update(readability_overrides)
        decision_overrides=fixture('assets-chg11.json')
        self.assertEqual(set(decision_overrides),{'app.js'})
        overrides.update(decision_overrides)
        overrides.update(fixture('assets-chg12.json'))
        overrides.update(fixture('assets-chg13.json'))
        overrides.update(fixture('assets-chg14.json'))
        overrides.update(fixture('assets-chg15.json'))
        overrides.update(fixture('assets-chg16.json'))
        height_overrides=fixture('assets-chg18.json')
        self.assertEqual(set(height_overrides),{'style.css'})
        overrides.update(height_overrides)
        body_flow_overrides=fixture('assets-chg19.json')
        self.assertEqual(set(body_flow_overrides),{'style.css','app.js','index.html'})
        overrides.update(body_flow_overrides)
        title_overrides=fixture('assets-chg20.json')
        self.assertEqual(set(title_overrides),{'app.js'})
        overrides.update(title_overrides)
        clean_overrides=fixture('assets-chg21.json')
        self.assertEqual(set(clean_overrides),{'app.js','style.css'})
        overrides.update(clean_overrides)
        overrides.update(fixture('assets-chg23.json'))
        overrides.update(fixture('assets-chg24.json'))
        overrides.update(fixture('assets-chg25.json'))
        overrides.update(fixture('assets-chg26.json'))
        overrides.update(fixture('assets-chg27.json'))
        overrides.update(fixture('assets-chg28.json'))
        for old,digest in fixture('assets-chg05.json').items():
            if old=='VENDOR.md':continue  # Provenance documentation now records the new physical paths.
            target=ROOT/'app'/paths.get(old,'static/img/'+old)
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),overrides.get(old,digest),old)
            self.assertFalse((ROOT/'app/static'/old).exists(),old)
        self.assertEqual({p.name for p in (ROOT/'app/static/img').iterdir()},
                         {'fundo-desktop.jpg','fundo-app-menina.png','logo-app.png','logo-app-banestes.png','logo-sicoob.png','logo-app-dobra-verde.svg'})
        with tempfile.TemporaryDirectory() as directory:
            app=create_app(str(Path(directory)/'web.db'))
            with TestClient(app) as client:response=client.get('/')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertNotRegex(response.text,r'\{\{(?:CSS|JS|CHART|NUNITO_FONT|logo[^}]*|fundo[^}]*)\}\}')
        self.assertIn('data:font/ttf;base64,',response.text)
        self.assertIn('data:image/png;base64,',response.text)
        from app.modules.pix.catalog import DEFAULT_CNPJ
        self.assertIn((ROOT/'app/static/js/app.js').read_text(encoding='utf-8').replace('{{PIX_DEFAULT_CNPJ}}',DEFAULT_CNPJ),response.text)
        self.assertNotIn('material-apoio/',response.text)

    def test_chg06_ca07_vendor_installer_uses_organized_directory(self):
        from tools import fetch_vendor
        with tempfile.TemporaryDirectory() as directory:
            fake_tool=Path(directory)/'tools/fetch_vendor.py'
            data=b'/*! Chart.js 4.4.7 MIT */'+b' ' * 100000
            with patch.object(fetch_vendor,'__file__',str(fake_tool)),patch.object(fetch_vendor,'urlopen',return_value=io.BytesIO(data)) as download:
                fetch_vendor.install()
                fetch_vendor.install()
            self.assertEqual(download.call_count,1)
            destination=Path(directory)/'app/static/vendor/chartjs/chart.umd.js'
            self.assertEqual(destination.read_bytes(),data)
            self.assertIn('chart.js@4.4.7',download.call_args.args[0])


if __name__=='__main__':unittest.main()
