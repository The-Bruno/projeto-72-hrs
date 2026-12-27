"""CHG-02: documentação e visualização completa, sem reexecutar negócio."""
import json
import unittest

from tests import test_browser as browser_helpers
from tests.test_browser import open_history, open_options, close_options

AVAILABLE = browser_helpers.AVAILABLE


@unittest.skipUnless(AVAILABLE, 'Dependências de servidor/browser ausentes')
class DocumentationBrowser(unittest.TestCase):
    def setUp(self):
        browser_helpers.BrowserAcceptance.setUp(self)
        # CHG-05: a abertura não seleciona chamada HTTP; o teste documental a faz explicitamente.
        self.call('api/v1/motor/regras')
    stop_server = browser_helpers.BrowserAcceptance.stop_server
    tearDown = browser_helpers.BrowserAcceptance.tearDown

    def proofs(self):
        with self.app.state.store.connect() as db:
            return db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]

    def call(self, path, method='GET', body=None):
        return self.page.evaluate('async ([path, method, body]) => await api(path,method,body)', [path, method, body])

    def open_docs(self):
        self.page.locator('#endpoint-path').click()
        self.page.locator('#inspector-content .api-doc-intro').wait_for()

    def close(self):
        self.page.get_by_role('button', name='Fechar visualização', exact=True).click()
        self.page.wait_for_function("!document.querySelector('#inspector-dialog').open")

    def test_chg02_ca01_ca03_internal_post_rules_and_no_reexecution(self):
        self.call('api/v1/consentimentos/open-finance/ACC-01','POST',{'autorizar':True,'versao_esperada':0})
        result=self.call('api/v1/emprestimos/simular', 'POST', {'conta_id':'ACC-01','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12,'canal':'SOLICITACAO_CLIENTE'})
        self.assertEqual(result['status'],200)
        self.assertFalse(result['body']['dados']['aprovada'])
        self.assertEqual(result['body']['dados']['motivos'][0]['codigo'],'VULNERABILIDADE_ALTA')
        self.assertTrue(result['body']['motor_decisao']['aplicavel'])
        previous=self.page.evaluate('JSON.stringify(selectedHTTP)')
        count=self.proofs();history=self.page.evaluate('state.history.length')
        self.open_docs()
        content=self.page.locator('#inspector-content').inner_text()
        self.assertIn('Regras aplicáveis',content)
        self.assertIn('PRO_FORMA',content)
        self.assertIn('Resultado desta chamada',content)
        self.assertIn('aplicavel',content)
        self.assertEqual(self.page.locator('#inspector-title').inner_text(),'Simular crédito')
        self.assertEqual(self.proofs(),count)
        self.assertEqual(self.page.evaluate('state.history.length'),history)
        self.assertEqual(self.page.evaluate('JSON.stringify(selectedHTTP)'),previous)
        self.assertIn(result['body']['motor_decisao']['regras_versao'],content)
        self.close()
        self.page.evaluate("state.account='ACC-02'")
        self.call('api/v1/consentimentos/open-finance/ACC-02','POST',{'autorizar':True,'versao_esperada':0})
        approved=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12})
        self.assertEqual(approved['status'],200)
        self.open_docs()
        self.assertIn(approved['body']['motor_decisao']['resultado'],self.page.locator('#inspector-content').inner_text())

    def test_chg02_ca02_templates_external_history_and_literal_priority(self):
        self.call('api/v1/consentimentos/open-finance/ACC-01', 'POST', {'autorizar':True,'versao_esperada':0})
        self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/external/open-finance/').first.click()
        self.open_docs()
        self.assertIn('EXTERNA_OPEN_FINANCE',self.page.locator('#inspector-content').inner_text())
        self.assertIn('{conta_id}',self.page.locator('.api-doc-intro').inner_text())
        self.close()
        self.call('api/v1/capacidades/painel-dividas/catalogo/semantico?versao=SEM-1')
        self.open_docs()
        self.assertEqual(self.page.locator('#inspector-title').inner_text(),'Consultar catálogo semântico')
        matching=self.page.evaluate("findDocumentedOperation({paths:{'/x/{id}':{get:{operationId:'template'}},'/x/literal':{get:{operationId:'literal'}}}},'/x/literal?q=1','GET').operation.operationId")
        self.assertEqual(matching,'literal')

    def test_chg02_ca04_missing_schema_retry_and_swagger_link(self):
        self.page.route('**/openapi.json',lambda route:route.fulfill(status=503,body='unavailable'))
        self.page.locator('#endpoint-path').click()
        self.page.get_by_role('button',name='Tentar novamente').wait_for()
        self.page.unroute('**/openapi.json')
        self.page.get_by_role('button',name='Tentar novamente').click()
        link=self.page.get_by_role('link',name='Abrir no OpenAPI ↗',exact=True)
        link.wait_for();href=link.get_attribute('href')
        self.assertIn('/docs#/',href)
        self.assertIn('rules_v1_get',href)
        self.close()
        self.page.evaluate("showHTTP('/unknown','POST',null,selectedHTTP.response,404,1)")
        self.page.locator('#endpoint-path').click()
        self.page.get_by_text('Não foi possível carregar ou localizar o contrato desta operação.',exact=True).wait_for()

    def test_chg02_ca05_request_complete_and_get_without_body(self):
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        count=self.proofs()
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Request',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),{'conta_id':'ACC-01'})
        self.close()
        self.call('api/v1/motor/regras')
        count=self.proofs()
        # CHG-19: absence hides the card; it is no longer an inspectable placeholder.
        self.assertFalse(self.page.locator('#request-card').is_visible())
        self.assertTrue(self.page.locator('[data-expand-json=request]').is_disabled())
        self.assertEqual(self.proofs(),count)

    def test_chg02_ca06_ca07_response_full_snapshot_and_last_field(self):
        # Payload extenso sintético testa apresentação, preservando o envelope real.
        self.page.evaluate("const response=structuredClone(selectedHTTP.response); response.teste_leitura=Array.from({length:800},(_,i)=>({indice:i,texto:'texto fictício '.repeat(12)}));response.ultimo_campo='FINAL_DO_JSON';showHTTP('/api/v1/motor/regras','GET',null,response,422,1)")
        expected=self.page.evaluate('selectedHTTP.response')
        count=self.proofs()
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),expected)
        self.call('api/v1/contas')
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),expected)
        self.page.locator('#inspector-content').evaluate('(el)=>el.scrollTop=el.scrollHeight')
        self.assertIn('FINAL_DO_JSON',self.page.locator('.inspector-json').inner_text())
        self.assertGreater(self.page.locator('#inspector-content').evaluate('(el)=>el.scrollTop'),0)
        self.close()
        self.assertIn('/api/v1/contas',self.page.locator('#endpoint-path').inner_text())
        self.assertEqual(self.proofs(),count)

    def test_chg02_ca08_focus_escape_and_restoration(self):
        opener=self.page.get_by_role('button',name='Ampliar Response',exact=True)
        opener.focus();self.page.keyboard.press('Enter')
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-inspector')
        for key in ['Tab']*8+['Shift+Tab']*8:
            self.page.keyboard.press(key)
            self.assertTrue(self.page.evaluate("!!document.activeElement.closest('#inspector-dialog')"))
        self.page.keyboard.press('Escape')
        self.page.wait_for_function("!document.querySelector('#inspector-dialog').open")
        self.assertTrue(opener.evaluate('(el)=>el===document.activeElement'))
        self.page.locator('#endpoint-path').focus();self.page.keyboard.press('Enter')
        self.page.locator('.api-doc-intro').wait_for();self.page.keyboard.press('Escape')
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'endpoint-path')

    def test_chg02_ca09_responsive_inert_json_and_schema(self):
        payload='<img src=x onerror="window.executed=true">'+'x'*1500
        self.page.evaluate('(text)=>{const r=structuredClone(selectedHTTP.response);r.payload=text;showHTTP(selectedHTTP.path,selectedHTTP.method,null,r,200,1)}',payload)
        for width,height in [(1920,1080),(1440,900),(1280,720),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            close_options(self.page)
            self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
            self.assertEqual(self.page.locator('#inspector-dialog img').count(),0)
            self.assertFalse(self.page.evaluate('Boolean(window.executed)'))
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),width+1)
            self.assertLessEqual(self.page.locator('#inspector-content').evaluate('(el)=>el.scrollWidth'),self.page.locator('#inspector-content').evaluate('(el)=>el.clientWidth')+1)
            box=self.page.get_by_role('button',name='Fechar visualização').bounding_box()
            self.assertGreaterEqual(box['y'],0)
            self.assertLessEqual(box['y']+box['height'],height)
            self.page.screenshot(path=f'artifacts/browser/chg02-json-{width}.png')
            self.close()
        self.open_docs()
        safe=self.page.evaluate("schemaHTML({type:'string',description:'<img src=x onerror=alert(1)>'},{})")
        self.assertNotIn('<img',safe)
        self.assertIn('&lt;img',safe)
        recursive=self.page.evaluate("schemaHTML({$ref:'#/components/schemas/Node'},{components:{schemas:{Node:{type:'object',properties:{next:{$ref:'#/components/schemas/Node'}}}}}})")
        self.assertIn('Referência recursiva',recursive)

    def test_chg02_ca10_relative_prefix_and_no_documentary_history(self):
        def proxy(route):
            response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/'))
            route.fulfill(response=response)
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules !== null')
        self.call('api/v1/motor/regras')
        count=self.proofs();history=self.page.evaluate('state.history.length')
        self.open_docs()
        href=self.page.get_by_role('link',name='Abrir no OpenAPI ↗',exact=True).get_attribute('href')
        self.assertIn('/prefix/docs#/',href)
        self.assertEqual(self.proofs(),count)
        self.assertEqual(self.page.evaluate('state.history.length'),history)


@unittest.skipUnless(AVAILABLE, 'Dependências HTTP ausentes')
class DocumentationContract(unittest.TestCase):
    def test_chg02_all_operations_and_openapi_303_without_evidence(self):
        import tempfile
        from pathlib import Path
        from tests.http_server import LiveClient as TestClient
        from openapi_spec_validator import validate
        from app.main import create_app
        with tempfile.TemporaryDirectory() as directory:
            app=create_app(str(Path(directory)/'contract.db'))
            with app.state.store.connect() as db:before=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
            with TestClient(app) as client:spec=client.get('/openapi.json').json()
            validate(spec);self.assertEqual(spec['openapi'],'3.0.3')
            ids=[]
            for path,item in spec['paths'].items():
                for method,operation in item.items():
                    if method not in {'get','post','put','delete','patch'}:continue
                    ids.append(operation['operationId'])
                    self.assertTrue(operation['summary'])
                    self.assertTrue(operation['description'])
                    self.assertIn('x-demo',operation)
                    self.assertIn('auditoria',operation['x-demo'])
                    if path.startswith('/external/'):
                        self.assertTrue(operation['x-demo']['origem_api'].startswith('EXTERNA_'))
            self.assertEqual(len(ids),len(set(ids)))
            self.assertGreaterEqual(len(ids),29)
            with app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],before)


if __name__=='__main__':unittest.main()
