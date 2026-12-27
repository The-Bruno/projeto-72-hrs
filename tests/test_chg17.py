"""CHG-17: migration contracts exercised over real TCP and in Chromium."""
import ast
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import fastapi
import httpx2
from fastapi import APIRouter

from tests import test_acceptance_sdd as http_helpers
from tests import test_browser as browser_helpers
from tests.test_browser import open_history, open_options, close_options
from tests.http_server import LiveClient

ROOT=Path(__file__).resolve().parents[1]


class UpdatedStack(unittest.TestCase):
    def test_chg17_ca01_fixed_stack_and_no_dependency_conflicts(self):
        expected={'fastapi':'0.168.5','starlette':'1.11.2','httpx2':'2.18.2',
                  'pydantic':'2.10.4','uvicorn':'0.34.0','anyio':'4.16.0'}
        self.assertEqual({name:version(name) for name in expected},expected)
        result=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertGreaterEqual(sys.version_info,(3,11))

    def test_chg17_ca02_installed_skill_matches_the_selected_version(self):
        skill=Path(fastapi.__file__).parent/'.agents/skills/fastapi'
        text=(skill/'SKILL.md').read_text(encoding='utf-8')
        guide=(skill/'references/upgrading.md').read_text(encoding='utf-8')
        self.assertIn('name: fastapi',text)
        for topic in ['Annotated','iter_route_contexts','httpx2','Verify the migration']:
            self.assertIn(topic,guide)
        # The installed package is authoritative; no project symlink/ACL is required to read it.
        self.assertTrue((skill/'references/dependencies.md').is_file())


class UpdatedHttp(unittest.TestCase):
    setUp=http_helpers.HttpAcceptance.setUp
    tearDown=http_helpers.HttpAcceptance.tearDown
    call=http_helpers.HttpAcceptance.call
    consent=http_helpers.HttpAcceptance.consent
    preferences=http_helpers.HttpAcceptance.preferences
    simulate=http_helpers.HttpAcceptance.simulate

    def test_chg17_ca03_factories_isolate_and_close_resources_after_failure(self):
        from app.main import create_app
        with tempfile.TemporaryDirectory() as temporary:
            other=create_app(str(Path(temporary)/'second.db'))
            with self.assertRaisesRegex(RuntimeError,'deliberate'):
                with LiveClient(other) as client:
                    self.assertEqual(client.get('/api/v1/saude').status_code,200)
                    self.assertEqual(client.get('/api/v1/saude').status_code,200)
                    self.assertIsNot(self.app.state.transport.client,other.state.transport.client)
                    self.assertIsNot(self.app.state.services,other.state.services)
                    raise RuntimeError('deliberate')
            self.assertTrue(other.state.transport.client.is_closed)
            self.assertFalse(self.app.state.transport.client.is_closed)
            self.assertFalse(client.thread.is_alive())

    def test_chg17_ca04_included_prefixes_documentation_and_identifier_masking(self):
        from app.infrastructure.http.runtime import caminho_publico
        child=APIRouter()
        @child.get('/contas/{conta_id}/contratos/{contrato_id}')
        async def example(conta_id:str,contrato_id:str):return {}
        parent=APIRouter();parent.include_router(child,prefix='/nested')
        self.app.include_router(parent,prefix='/api/v1/probe')
        identifier=str(uuid4());base='/api/v1/probe/nested/contas/'
        self.assertEqual(caminho_publico(self.app,base+'ACC-02/contratos/'+identifier),base+'ACC-02/contratos/'+identifier)
        self.assertEqual(caminho_publico(self.app,base+'UNKNOWN/contratos/private'),base+'[CONTA_INVALIDA]/contratos/[ID_INVALIDO]')
        schema=self.app.openapi()
        self.assertIn(base+'{conta_id}/contratos/{contrato_id}',schema['paths'])
        operation=schema['paths']['/api/v1/emprestimos/simular']['post']
        self.assertEqual(operation['operationId'],'simulate_v1_post')
        self.assertIn('x-demo',operation)

    def test_chg17_ca05_query_defaults_and_constraints_preserve_the_envelope(self):
        for path in ['/api/v1/auditoria/evidencias','/api/v1/notificacoes/ACC-02']:
            self.assertEqual(self.call(path).status_code,200)
            for value in ['0','101','invalid']:
                response=self.call(path+'?limite='+value)
                self.assertEqual(response.status_code,422,response.text)
                self.assertEqual(response.json()['erro']['codigo'],'VALIDACAO')
        response=self.call('/api/v1/observabilidade/interacoes/'+str(uuid4())+'/chamadas?apos_cursor=-1')
        self.assertEqual(response.status_code,422)
        self.assertEqual(self.consent().status_code,200)
        path='/api/v1/consentimentos/open-finance/ACC-02'
        for suffix in ['', '?versao_esperada=-1']:
            self.assertEqual(self.call(path+suffix,'DELETE').status_code,422)
        self.assertEqual(self.call(path+'?versao_esperada=1','DELETE').status_code,200)
        operation=self.app.openapi()['paths']['/api/v1/auditoria/evidencias']['get']
        self.assertNotIn('requestBody',operation)
        limit=next(p for p in operation['parameters'] if p['name']=='limite')
        self.assertEqual(limit['schema']['default'],20)
        self.assertEqual(limit['schema']['minimum'],1)

    def test_chg17_ca06_omitted_null_invalid_json_and_money_never_commit(self):
        with self.app.state.store.connect() as db:
            initial=db.execute('SELECT COUNT(*) FROM contratos_credito').fetchone()[0]
        path='/api/v1/emprestimos/simular'
        valid={'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12}
        cases=[(None,{}),('null',{'Content-Type':'application/json'}),
               ('{',{'Content-Type':'application/json'}),
               (json.dumps(valid),{'Content-Type':'text/plain'}),
               (json.dumps(valid),{})]
        for body,extra in cases:
            response=self.client.post(path,content=body,headers={**self.headers,**extra})
            self.assertEqual(response.status_code,422,response.text)
            self.assertEqual(response.json()['erro']['codigo'],'VALIDACAO')
            self.assertIn('correlation_id',response.json()['meta'])
        for amount in [None,True,'1000',0,-1]:
            response=self.call(path,'POST',{**valid,'valor_brl':amount})
            self.assertEqual(response.status_code,422,response.text)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM contratos_credito').fetchone()[0],initial)

    def test_chg17_ca07_httpx2_failures_and_financial_replay(self):
        self.consent()
        with patch.object(self.app.state.transport.client,'request',side_effect=httpx2.ConnectError('fixture')):
            response=self.simulate()
        self.assertEqual(response.status_code,503,response.text)
        self.assertNotIn('fixture',response.text)
        simulation=self.simulate().json()['dados']
        self.assertTrue(simulation['aprovada'])
        body={'conta_id':'ACC-02','simulacao_id':simulation['simulacao_id'],'aceito_condicoes':True}
        path='/api/v1/emprestimos/contratar'
        first=self.call(path,'POST',body,'chg17-contract')
        second=self.call(path,'POST',body,'chg17-contract')
        self.assertEqual(first.status_code,201,first.text)
        self.assertEqual(first.json(),second.json())
        self.assertEqual(second.headers['Idempotency-Replayed'],'true')

    def test_chg17_ca08_three_profiles_and_seven_products_keep_decision_contract(self):
        from app.shared.contracts import Product
        from typing import get_args
        results={}
        for account in ['ACC-01','ACC-02','ACC-03']:
            self.headers['X-Conta-ID']=account
            response=self.call('/api/v1/consentimentos/open-finance/'+account,'POST',{'autorizar':True,'versao_esperada':0})
            self.assertEqual(response.status_code,200,response.text)
            results[account]=[]
            for product in get_args(Product):
                response=self.call('/api/v1/emprestimos/simular','POST',
                    {'conta_id':account,'modalidade':product,'valor_brl':1000,'prazo_meses':12})
                self.assertEqual(response.status_code,200,response.text)
                data=response.json()
                self.assertIn(data['dados']['resultado'],['APROVADO','APROVADO_COM_ALERTA','NEGADO'])
                self.assertIsNone(data['erro'])
                self.assertTrue(data['auditoria']['registrada'])
                results[account].append(data['dados']['aprovada'])
        self.assertFalse(any(results['ACC-01']))
        self.assertTrue(any(results['ACC-02']))
        self.assertTrue(any(results['ACC-03']))

    def test_chg17_ca09_openapi_303_and_only_reviewed_framework_metadata(self):
        from tests.test_chg06 import ModularArchitecture
        ModularArchitecture.test_chg06_ca02_entire_openapi_matches_pre_refactor_contract(self)
        schema=self.app.openapi()
        self.assertEqual(schema['openapi'],'3.0.3')
        self.assertEqual(len(schema['paths']),60)
        fields=schema['components']['schemas']['ValidationError']
        self.assertFalse({'input','ctx'} & set(fields['required']))
        self.assertEqual(fields['properties']['ctx'],{'type':'object','title':'Context'})

    def test_chg17_ca11_inline_docs_notebook_and_existing_schema(self):
        response=self.client.get('/')
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        for marker in ['<style>','data:font/ttf;base64,','data:image/','function showHTTP']:
            self.assertIn(marker,response.text)
        self.assertIn('openapi.json',self.client.get('/docs').text)
        notebook=json.loads((ROOT/'colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
        codes=[''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
        for code in codes:ast.parse(code)
        self.assertIn('sys.version_info < (3, 11)',codes[0])
        self.assertIn("'tools/check_colab_dependencies.py'",codes[0])
        self.assertIn("'pip', 'check'",(ROOT/'tools/check_colab_dependencies.py').read_text(encoding='utf-8'))
        with self.app.state.store.connect() as db:
            ddl=[dict(row) for row in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name')]
        self.assertEqual(ddl,__import__('tests.evolution',fromlist=['expected_ddl']).expected_ddl())


class UpdatedBrowser(unittest.TestCase):
    setUp=browser_helpers.BrowserAcceptance.setUp
    stop_server=browser_helpers.BrowserAcceptance.stop_server
    tearDown=browser_helpers.BrowserAcceptance.tearDown

    def test_chg17_ca10_browser_proxy_flow_history_inspector_and_scenarios(self):
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null')
        self.page.evaluate("api('api/v1/motor/regras')")
        self.page.wait_for_function('flowPresentation.timer===null && state.events.length>0')
        flow=self.page.locator('#flow-blocks').inner_html()
        self.assertTrue(self.page.locator('#request-json').evaluate("e=>e.closest('.json-card').classList.contains('is-empty')"))
        open_history(self.page);self.page.locator('#history-list button').first.click()
        self.page.wait_for_function("!document.querySelector('#history-dialog').open && document.activeElement.id==='open-history'")
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertIn('meta',json.loads(self.page.locator('.inspector-json').inner_text()))
        self.page.keyboard.press('Escape')
        self.page.locator('#endpoint-path').click();self.page.locator('.api-doc-intro').wait_for()
        self.page.keyboard.press('Escape')
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),flow)
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Fluxogramas por cenário',exact=True).click()
        self.page.locator('#scenario-canvas svg').wait_for()
        self.page.wait_for_function('!document.querySelector("#scenarios-download").disabled')
        with self.page.expect_download() as info:self.page.locator('#scenarios-download').click()
        self.assertTrue(Path(info.value.path()).read_bytes().startswith(b'%PDF'))
        self.page.keyboard.press('Escape')
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),flow)
        self.page.screenshot(path='artifacts/browser/chg17-updated.png',full_page=True)


if __name__=='__main__':unittest.main()
