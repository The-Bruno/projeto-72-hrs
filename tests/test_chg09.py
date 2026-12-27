"""CHG-09: origem das interações, inspeção independente e Fluxo sempre visível."""
import json
import unittest

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class SimulatorFlowBrowser(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        return self.page.evaluate('async ([p,m,b])=>await api(p,m,b)',[path,method,body])

    def settled(self):
        self.page.wait_for_function('flowPresentation.timer===null')

    def snapshot(self):
        self.settled()
        return self.page.evaluate('''() => ({generation:flowGeneration,context:structuredClone(flowContext),
          mode:state.flowMode,correlation:state.activeCorrelation,response:structuredClone(state.flowResponse),
          events:structuredClone(state.events),order:[...flowPresentation.order],html:document.querySelector('#flow-blocks').innerHTML})''')

    def open_tool(self,label):
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name=label,exact=True).click()
        self.page.wait_for_function("document.querySelector('#tool-dialog').open && document.querySelector('#dialog-content').textContent!=='Carregando…'")

    def proofs(self):
        with self.app.state.store.connect() as db:
            return [row[0] for row in db.execute('SELECT evidencia_id FROM audit_evidencias ORDER BY sequencia')]

    def test_chg09_ca01_inspection_clicks_and_escape_preserve_flow(self):
        # CHG-19 hides bodyless GET Request; use a real POST to inspect both bodies.
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        before=self.snapshot()
        self.page.evaluate("window.originalFlowNode=document.querySelector('.flow-block')")
        for _ in range(2):self.page.locator('.tools summary').click()
        self.assertEqual(self.snapshot(),before)
        for name,escape in [('Request',False),('Response',True)]:
            self.page.get_by_role('button',name=f'Ampliar {name}',exact=True).click()
            self.assertEqual(self.snapshot(),before)
            if escape:self.page.keyboard.press('Escape')
            else:self.page.get_by_role('button',name='Fechar visualização',exact=True).click()
            self.assertEqual(self.snapshot(),before)
        self.page.locator('#endpoint-path').click()
        self.page.locator('.api-doc-intro').wait_for()
        self.page.keyboard.press('Escape')
        open_history(self.page)
        self.page.locator('#history-list').evaluate('(e)=>e.scrollTop=e.scrollHeight')
        self.assertEqual(self.snapshot(),before)
        self.assertTrue(self.page.evaluate("originalFlowNode===document.querySelector('.flow-block')"))

    def test_chg09_ca02_tool_queries_pagination_and_errors_preserve_flow_and_audit(self):
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        before=self.snapshot()
        for label,path,audited in [('Camada Semântica','/api/v1/capacidades/painel-dividas/catalogo/semantico',False),
                                   ('Regras do Motor','/api/v1/motor/regras',False),
                                   ('Auditoria 5 Anos','/api/v1/auditoria/evidencias?limite=20',False)]:
            with self.subTest(tool=label):
                count=len(self.proofs())
                self.open_tool(label)
                self.assertEqual(self.page.evaluate('selectedHTTP.path'),path)
                self.assertEqual(self.page.evaluate('selectedHTTP.response.auditoria.registrada'),audited)
                self.assertEqual(len(self.proofs()),count+int(audited))
                self.assertEqual(self.snapshot(),before)
                if label=='Auditoria 5 Anos':
                    with self.page.expect_response('**/api/v1/auditoria/evidencias?*'):
                        self.page.get_by_role('button',name='Carregar próximas evidências',exact=True).click()
                    self.page.wait_for_function("selectedHTTP.path.includes('apos_sequencia=')")
                    self.assertEqual(self.snapshot(),before)
                self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        self.page.route('**/api/v1/motor/regras',lambda route:route.fulfill(status=503,json={'erro':{'mensagem':'Falha de teste da ferramenta'}}))
        self.open_tool('Regras do Motor')
        self.assertIn('Falha de teste',self.page.locator('#dialog-content').inner_text())
        self.assertEqual(self.page.evaluate('selectedHTTP.status'),503)
        self.assertEqual(self.snapshot(),before)

    def test_chg09_ca03_simulator_navigation_fields_forms_and_offers_update_flow(self):
        generation=self.page.evaluate('flowContext.id')
        for button,scene in [('Home — Área de Trabalho','desktop'),('Multitarefa — alternar banco','sicoob')]:
            self.page.get_by_role('button',name=button,exact=True).click()
            self.page.wait_for_function('(s)=>state.screen===s',arg=scene)
            self.settled()
            self.assertGreater(self.page.evaluate('flowContext.id'),generation)
            generation=self.page.evaluate('flowContext.id')
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.page.locator('#phone input[name=amount]').fill('1200')
        self.assertGreater(self.page.evaluate('flowContext.id'),generation)
        self.assertTrue(self.page.evaluate("state.localAction.startsWith('Alterar ')") )
        self.page.get_by_role('button',name='Contratar empréstimo externo',exact=True).click()
        self.page.wait_for_function("selectedHTTP?.path==='/external/banco-externo/v1/emprestimos/contratar' && selectedHTTP.status===201")
        # The selected HTTP response precedes the final trace fetch in api().
        self.page.wait_for_function('!state.busy')
        self.settled()
        self.assertEqual(self.page.locator('.flow-block').evaluate_all('(els)=>els.map(e=>e.dataset.step)'),self.page.evaluate('state.events.map(c=>c.call_id)'))
        external=self.page.locator('.flow-block').first
        self.assertEqual(external.locator('.flow-label').inner_text(),'App Sicoob → Fontes Externas · Simuladas')
        self.assertIn('Inspecionar App Sicoob → Fontes Externas · Simuladas',external.get_attribute('aria-label'))
        self.page.locator('[data-offer=CONSIGNADO]').click()
        self.page.wait_for_function("selectedHTTP?.path==='/api/v1/ofertas/disparar' && selectedHTTP.status===403")
        self.page.wait_for_function('!state.busy')
        self.settled()
        self.assertEqual(self.page.evaluate('flowContext.path'),'/api/v1/ofertas/disparar')
        self.assertTrue(self.page.evaluate("state.events.some(c=>c.endpoint==='/api/v1/consentimentos/avaliar')"))
        self.assertEqual(self.page.locator('[data-step=N1_GOVERNANCA]').count(),0)
        self.page.emulate_media(reduced_motion='reduce')
        self.page.locator('#android-home').click()
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.locator('.flow-block.entering').count(),0)
        self.assertTrue(self.page.evaluate('flowPresentation.timer===null'))

    def test_chg09_ca04_delayed_inspection_and_live_simulator_responses_are_isolated(self):
        held=[]
        def hold(route):held.append((route,route.fetch()))
        self.page.route('**/api/v1/motor/regras',hold)
        self.page.locator('.tools summary').click()
        with self.page.expect_request('**/api/v1/motor/regras'):
            self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        self.page.locator('#android-multi').click()
        current=self.snapshot()
        self.open_tool('Auditoria 5 Anos')
        selected=self.page.evaluate('JSON.stringify(selectedHTTP)')
        held[0][0].fulfill(response=held[0][1])
        self.page.wait_for_function("state.history.some(h=>h.path==='/api/v1/motor/regras')")
        self.assertEqual(self.snapshot(),current)
        self.assertEqual(self.page.evaluate('JSON.stringify(selectedHTTP)'),selected)
        self.assertEqual(self.page.locator('#dialog-title').inner_text(),'Auditoria • 5 anos')
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        self.page.unroute('**/api/v1/motor/regras')
        held.clear()
        self.page.route('**/api/v1/motor/regras',hold)
        with self.page.expect_request('**/api/v1/motor/regras'):
            self.page.evaluate("()=>{window.simulatorRequest=api('api/v1/motor/regras')}")
        generation=self.page.evaluate('flowContext.id')
        correlation=self.page.evaluate('state.activeCorrelation')
        self.open_tool('Camada Semântica')
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),correlation)
        selected=self.page.evaluate('JSON.stringify(selectedHTTP)')
        held[0][0].fulfill(response=held[0][1])
        self.page.evaluate('simulatorRequest')
        self.settled()
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),correlation)
        self.assertEqual(self.page.evaluate('JSON.stringify(selectedHTTP)'),selected)
        self.assertEqual(self.page.locator('.flow-block').evaluate_all('(els)=>els.map(e=>e.dataset.step)'),self.page.evaluate('state.events.map(c=>c.call_id)'))

    def test_chg09_ca05_history_selects_xray_snapshot_without_replay_or_flow_change(self):
        result=self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        self.page.locator('#android-home').click()
        before=self.snapshot()
        proofs=self.proofs()
        requests=[]
        self.page.on('request',lambda request:requests.append(request.url))
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/api/v1/sessao/entrar').first.click()
        self.assertEqual(self.page.evaluate('selectedHTTP.response'),result['body'])
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),result['body'])
        self.page.keyboard.press('Escape')
        self.page.locator('#endpoint-path').click()
        self.page.locator('.api-doc-intro').wait_for()
        self.page.keyboard.press('Escape')
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.proofs(),proofs)
        self.assertFalse(any('/api/v1/' in url or '/external/' in url for url in requests),requests)

    def test_chg09_ca06_five_tools_and_no_hidden_flow_controls(self):
        # CHG-13 aprovado acrescenta a documentação gráfica; os controles do Fluxo continuam ausentes.
        expected=['Histórico da sessão','Camada Semântica','Regras do Motor','Auditoria 5 Anos','Fluxogramas por cenário','OpenAPI /docs','Resetar Demo']
        self.assertEqual(self.page.locator('#close-flow, [data-tool=flow]').count(),0)
        self.assertFalse(self.page.evaluate("'flow' in state || typeof setFlow!=='undefined'"))
        for width,height in [(1280,640),(1536,730),(1920,1080),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.evaluate('window.scrollTo(0,0)')
            self.assertTrue(self.page.locator('#flow').is_visible())
            self.page.locator('.tools summary').click()
            self.assertEqual(self.page.locator('.tools nav > * > span').all_text_contents(),expected)
            self.assertEqual(self.page.locator('.tools nav use[href="#icon-tree"]').count(),0)
            self.page.screenshot(path=f'artifacts/browser/chg09-menu-{width}x{height}.png',full_page=True)
            self.page.locator('.tools summary').click()

    def test_chg09_ca07_reset_confirmation_clears_old_session_callbacks_to_neutral(self):
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        before=self.snapshot()
        self.open_tool('Resetar Demo')
        self.assertEqual(self.snapshot(),before)
        self.page.keyboard.press('Escape')
        self.assertEqual(self.snapshot(),before)
        held=[]
        def hold(route):held.append((route,route.fetch()))
        self.page.route('**/api/v1/observabilidade/interacoes/*/chamadas',hold)
        with self.page.expect_request('**/api/v1/observabilidade/interacoes/*/chamadas'):
            self.page.evaluate('()=>{window.oldPoll=readEvents(state.activeCorrelation)}')
        old_session=self.page.evaluate('state.session')
        proofs=self.proofs()
        self.open_tool('Resetar Demo')
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('(old)=>state.session!==old && state.screen==="login" && state.flowMode==="AGUARDANDO"',arg=old_session)
        self.assertIsNone(self.page.evaluate('flowContext'))
        self.assertTrue(self.page.evaluate('flowPollTimers.size===0 && flowPresentation.timer===null'))
        held[0][0].fulfill(response=held[0][1])
        self.page.evaluate('oldPoll')
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.assertTrue(set(proofs).issubset(self.proofs()))
        self.page.locator('#android-home').click()
        self.settled()
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.evaluate('flowContext.session'),self.page.evaluate('state.session'))

    def test_chg09_ca08_inline_prefix_layout_and_context_survive_tools(self):
        def proxy(route):
            response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/'))
            route.fulfill(response=response)
        self.page.route(self.url+'/prefix/**',proxy)
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.accounts.length===3 && state.rules!==null && flowPresentation.timer===null')
        before=self.snapshot()
        self.open_tool('Regras do Motor')
        self.assertEqual(self.snapshot(),before)
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.assertEqual(self.page.locator('a[href="docs"]').get_attribute('href'),'docs')
        for width,height in [(1280,640),(1280,720),(1366,657),(1440,900),(1536,730),(1585,992),(1920,900),(1920,1080)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),width+1)
            # CHG-10 permits vertical scrolling; permanent availability still applies.
            self.assertTrue(self.page.locator('#flow').is_visible())
        self.page.screenshot(path='artifacts/browser/chg09-prefix-desktop.png',full_page=True)


if __name__=='__main__':unittest.main()
