"""CHG-25: Histórico no menu Opções, popup local e navegação acessível."""
import json
from pathlib import Path
import re
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_options, close_options, open_history

ROOT=Path(__file__).resolve().parents[1]
OPTIONS=['Histórico da sessão','Camada Semântica','Regras do Motor','Auditoria 5 Anos','Fluxogramas por cenário','OpenAPI /docs','Resetar Demo']


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class OptionsHistory(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        result=self.page.evaluate('([p,m,b])=>api(p,m,b)',[path,method,body])
        self.page.wait_for_function('flowPresentation.timer===null')
        return result

    def returned(self):
        self.page.wait_for_function('!document.querySelector("#history-dialog").open && document.querySelector(".tools").open && document.activeElement.id==="open-history"')

    def test_ca71_01_menu_location_empty_and_count(self):
        self.assertEqual(self.page.locator('.xray .history,.xray #open-history').count(),0)
        self.assertEqual(self.page.locator('#open-history').count(),1)
        self.assertEqual(self.page.locator('.tools nav>#open-history').count(),1)
        self.assertFalse(self.page.locator('#open-history').is_visible())
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        open_options(self.page)
        self.assertEqual(self.page.locator('#history-count').inner_text(),'0 chamadas')
        self.assertEqual(self.page.locator('#open-history').get_attribute('aria-controls'),'history-dialog')
        self.page.set_viewport_size(dict(width=1920,height=1080));self.page.screenshot(path='artifacts/browser/chg25-options-1920.png',full_page=True)
        self.page.locator('#open-history').click()
        self.assertFalse(self.page.locator('.tools').evaluate('e=>e.open'))
        self.assertTrue(self.page.locator('#history-empty').is_visible())
        self.assertEqual(self.page.locator('#history-list button').count(),0);self.assertEqual(requests,[])
        self.page.keyboard.press('Escape');self.returned();close_options(self.page)
        self.call('api/v1/motor/regras');open_options(self.page)
        self.assertEqual(self.page.locator('#history-count').inner_text(),'1 chamada')
        self.assertTrue(self.page.locator('#correlation').is_visible())

    def test_ca71_02_snapshot_selection_no_replay_or_flow_change(self):
        self.page.emulate_media(reduced_motion='reduce')
        self.call('api/v1/sessao/entrar','POST',dict(conta_id='ACC-01'))
        before=self.page.locator('#flow-blocks').inner_html()
        with self.app.state.store.connect() as db:proofs=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
        open_history(self.page);listed=self.page.locator('#history-list').inner_html()
        snapshot=self.page.evaluate('structuredClone(historySnapshot[0])')
        # Uma consulta de inspeção chega durante o popup: contador muda, snapshot e Fluxo não.
        self.page.evaluate('inspectAPI("api/v1/motor/regras")')
        self.assertEqual(self.page.locator('#history-list').inner_html(),listed)
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        self.page.locator('[data-history="0"]').click();self.returned()
        self.assertEqual(self.page.evaluate('selectedHTTP.response'),snapshot['response'])
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),snapshot['response'])
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),snapshot['response'])
        self.page.keyboard.press('Escape')
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),before);self.assertEqual(requests,[])
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],proofs)

    def test_ca71_03_focus_reopen_other_modals_and_reset(self):
        self.call('api/v1/motor/regras')
        for key in ('close','Escape'):
            open_history(self.page)
            if key=='close':self.page.locator('#close-history').click()
            else:self.page.keyboard.press(key)
            self.returned()
        self.page.evaluate('openHistory();closeHistory();openHistory()')
        self.page.wait_for_timeout(40)
        self.assertTrue(self.page.locator('#history-dialog').is_visible())
        self.assertFalse(self.page.locator('.tools').evaluate('e=>e.open'))
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-history')
        self.page.evaluate('closeHistory();tool("rules")')
        self.page.wait_for_function('document.querySelector("#dialog-content").textContent!=="Carregando…"')
        self.assertFalse(self.page.locator('.tools').evaluate('e=>e.open'))
        self.assertFalse(self.page.locator('#history-dialog').is_visible())
        self.page.locator('#close-dialog').click();open_options(self.page)
        self.page.locator('[data-tool=scenarios]').click();self.page.wait_for_function('ferramentaCenarios.catalogo!==null')
        self.page.evaluate('openHistory()');self.page.wait_for_timeout(40)
        self.assertFalse(self.page.locator('.tools').evaluate('e=>e.open'))
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-history')
        self.page.keyboard.press('Escape');self.returned()
        history=self.page.evaluate('state.history.map(h=>h.path)');old=self.page.evaluate('state.session')
        self.page.locator('[data-tool=reset]').click();self.page.locator('#close-dialog').click()
        self.assertEqual(self.page.evaluate('state.history.map(h=>h.path)'),history)
        # Reset recusado não limpa histórico; o comando falho pode acrescentar sua própria captura.
        self.page.route('**/api/v1/demo/reset',lambda route:route.fulfill(status=503,content_type='application/json',body=json.dumps({'erro':{'mensagem':'Falha de teste'}})))
        open_options(self.page);self.page.locator('[data-tool=reset]').click()
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('document.querySelector("#global-toast").textContent==="Falha de teste"')
        self.assertEqual(self.page.evaluate('state.session'),old)
        self.assertTrue(all(p in self.page.evaluate('state.history.map(h=>h.path)') for p in history))
        self.page.unroute('**/api/v1/demo/reset');self.page.locator('#close-dialog').click()
        with self.app.state.store.connect() as db:proofs=[tuple(r) for r in db.execute('SELECT evidencia_id,hash_sha256 FROM audit_evidencias')]
        open_options(self.page);self.page.locator('[data-tool=reset]').click()
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('old=>state.session!==old && state.screen==="login"',arg=old)
        self.assertEqual(self.page.evaluate('state.history.length'),0)
        self.assertEqual(self.page.locator('#history-count').text_content(),'0 chamadas')
        self.page.evaluate('old=>remember({callId:"old-response",path:"/api/v1/motor/regras",method:"GET",response:{meta:{sessao_id:old}},status:200})',old)
        self.assertEqual(self.page.evaluate('state.history.length'),0)
        with self.app.state.store.connect() as db:self.assertTrue(set(proofs).issubset({tuple(r) for r in db.execute('SELECT evidencia_id,hash_sha256 FROM audit_evidencias')}))

    def test_ca72_01_name_order_keyboard_and_existing_actions(self):
        self.assertEqual(self.page.locator('.tools summary').inner_text(),'Opções')
        self.assertEqual(self.page.locator('.tools nav').get_attribute('aria-label'),'Opções da apresentação')
        self.assertEqual(self.page.locator('.tools nav>*>span').all_text_contents(),OPTIONS)
        self.page.locator('.tools summary').focus();self.page.keyboard.press('Enter')
        for row in self.page.locator('.tools nav>*').all():
            self.page.keyboard.press('Tab');self.assertTrue(row.evaluate('e=>e===document.activeElement'))
        self.assertEqual(self.page.locator('[data-tool=reset]').evaluate('e=>getComputedStyle(e).borderTopWidth'),'1px')
        for tool in ('semantic','rules','audit'):
            open_options(self.page);self.page.locator('[data-tool='+tool+']').click()
            self.page.wait_for_function('document.querySelector("#dialog-content").textContent!=="Carregando…"')
            self.assertTrue(self.page.locator('#tool-dialog').is_visible());self.page.locator('#close-dialog').click()
        open_options(self.page);self.page.locator('[data-tool=scenarios]').click()
        self.page.wait_for_function('ferramentaCenarios.catalogo!==null');self.page.locator('#close-scenarios').click()
        self.page.wait_for_function('document.querySelector(".tools").open')
        link=self.page.get_by_role('link',name='OpenAPI /docs',exact=True)
        self.assertEqual(link.get_attribute('href'),'docs');self.assertEqual(link.get_attribute('target'),'_blank')
        self.assertIn('noopener',link.get_attribute('rel'))

    def test_ca72_02_responsive_space_fonts_proxy_and_inline(self):
        self.call('api/v1/motor/regras')
        current=self.page.locator('head>style').text_content();font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        baseline=(ROOT/'tests/fixtures/style-pre-chg25.css').read_text(encoding='utf-8').replace('{{NUNITO_FONT}}',font)
        styles='''()=>Object.fromEntries(['h1','.panel-heading','.flow-label','#request-json','#response-json','.phone-body','.tools nav>button>span'].map(s=>[s,[...document.querySelectorAll(s)].map(e=>{const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.lineHeight]})]))'''
        # O novo item usa a fonte dos itens atuais; comparar somente os seis consumidores anteriores.
        styles=styles.replace("'.tools nav>button>span'","'.tools nav>button[data-tool]>span'")
        for w,h in ((1920,1080),(1366,768),(1024,768),(768,1024),(390,844)):
            self.page.set_viewport_size(dict(width=w,height=h));self.page.evaluate('document.fonts.ready')
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),w+1)
            if w==1920:
                measured=self.page.locator('#response-json').bounding_box()['height']
                self.assertGreater(measured,json.loads((ROOT/'tests/fixtures/layout-pre-chg25.json').read_text())['response']+30)
            open_options(self.page)
            self.assertTrue(self.page.locator('#open-history').evaluate('e=>{const a=e.querySelector("span").getBoundingClientRect(),b=e.querySelector("small").getBoundingClientRect();return a.right<=b.left+1 || a.bottom<=b.top+1;}'))
            box=self.page.locator('.tools nav').bounding_box()
            self.assertGreaterEqual(box['x'],0);self.assertLessEqual(box['x']+box['width'],w+1)
            self.assertLessEqual(box['y']+box['height'],h+1)
            actual=self.page.evaluate(styles)
            try:
                self.page.evaluate('css=>document.querySelector("head>style").textContent=css',baseline)
                self.assertEqual(self.page.evaluate(styles),actual)
            finally:self.page.evaluate('css=>document.querySelector("head>style").textContent=css',current)
            if w in (1920,390):self.page.screenshot(path=f'artifacts/browser/chg25-menu-{w}.png',full_page=True)
            self.page.locator('#open-history').click();self.assertFalse(self.page.locator('.tools').evaluate('e=>e.open'))
            if w==390:self.page.screenshot(path='artifacts/browser/chg25-history-mobile.png',full_page=True)
            self.page.keyboard.press('Escape');self.returned();close_options(self.page)
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        response=self.page.goto(self.url+'/prefix/');self.page.wait_for_function('state.rules!==null')
        self.assertEqual(response.headers['cache-control'],'no-store');open_history(self.page)
        self.assertTrue(self.page.locator('#history-dialog').is_visible())
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.assertEqual(self.app.openapi()['openapi'],'3.0.3');self.assertEqual(len(self.app.openapi()['paths']),60)


if __name__=='__main__':unittest.main()
