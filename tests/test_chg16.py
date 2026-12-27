"""CHG-16: compact JSON bodies and a history dialog without replaying calls."""
import json
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class CompactJsonHistory(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path):
        result=self.page.evaluate('(p)=>api(p)',path)
        self.page.wait_for_function('flowPresentation.timer===null')
        return result

    def flow(self):
        return self.page.evaluate('JSON.stringify({context:flowContext,events:state.events,order:flowPresentation.order,screen:state.screen})')

    def compact(self,selector):
        return self.page.locator(selector).evaluate('''e=>{const c=getComputedStyle(e);return {
          empty:e.closest('.json-card').classList.contains('is-empty'),height:e.getBoundingClientRect().height,
          line:parseFloat(c.lineHeight),padding:parseFloat(c.paddingTop)+parseFloat(c.paddingBottom),font:c.fontSize}}''')

    def assert_one_line(self,selector):
        measured=self.compact(selector)
        self.assertTrue(measured['empty'])
        self.assertAlmostEqual(measured['height'],measured['line']+measured['padding'],delta=1)
        self.assertEqual(measured['font'],'12px')

    def test_chg16_ca01_initial_bodies_hidden_by_chg19(self):
        self.assertIsNone(self.page.evaluate('selectedHTTP'))
        for selector in ['#request-card','#response-card']:
            self.assertFalse(self.page.locator(selector).is_visible())
        self.assertEqual(self.page.locator('details.history').count(),0)
        self.assertEqual(self.page.locator('.json-card header').count(),2)
        self.page.screenshot(path='artifacts/browser/chg16-initial.png',full_page=True)

    def test_chg16_ca02_absent_and_empty_bodies_keep_original_payload(self):
        for value in [None,{},[],'','  \n ']:
            self.page.evaluate("v=>showHTTP('/api/v1/motor/regras','GET',v,v,200,1,{hasRequestBody:true,hasResponseBody:true})",value)
            for selector in ['#request-json','#response-json']:
                self.assert_one_line(selector)
                self.assertEqual(json.loads(self.page.locator(selector).inner_text()),value)
            self.assertEqual(self.page.evaluate('selectedHTTP.response'),value)
        self.page.evaluate("showHTTP('/api/v1/motor/regras','GET',undefined,undefined,204,1)")
        for selector in ['#request-json','#response-json']:
            self.assertFalse(self.page.locator(selector).is_visible())
            self.assertEqual(self.page.locator(selector).inner_text(),'Sem conteúdo')
        self.page.evaluate("openJSON('request')")
        self.assertFalse(self.page.locator('#inspector-dialog').is_visible())

    def test_chg16_ca03_populated_and_empty_states_switch_independently(self):
        for value in [False,0,{'dados':{}},{'dados':None},{'erro':{'mensagem':'Negado'}},[1],'texto']:
            self.page.evaluate("v=>showHTTP('/api/v1/motor/regras','GET',null,v,200,1)",value)
            self.assertFalse(self.page.locator('#request-card').is_visible())
            self.assertFalse(self.compact('#response-json')['empty'])
            self.assertGreaterEqual(self.compact('#response-json')['height'],self.compact('#response-json')['line'])
            self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),value)
            self.page.evaluate("v=>showHTTP('/api/v1/motor/regras','POST',v,{},200,1)",value)
            self.assert_one_line('#response-json')
            self.assertFalse(self.compact('#request-json')['empty'])
            # CHG-18 adapts filled areas; empty bodies still keep exactly one line.
            measured=self.compact('#request-json')
            self.assertGreaterEqual((measured['height']-measured['padding'])/measured['line'],.95)
            self.assertLessEqual(measured['height'],125)

    def test_chg16_ca04_empty_history_opens_without_http_or_flow_change(self):
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        before=self.flow()
        open_history(self.page)
        self.assertTrue(self.page.locator('#history-dialog').is_visible())
        self.assertTrue(self.page.locator('#history-empty').is_visible())
        self.assertEqual(self.page.locator('#history-list button').count(),0)
        self.assertEqual(self.flow(),before)
        self.assertEqual(requests,[])
        self.page.get_by_role('button',name='Fechar histórico',exact=True).click()
        self.page.wait_for_function("document.activeElement.id==='open-history'")
        self.assertIsNone(self.page.evaluate('selectedHTTP'))

    def test_chg16_ca05_keyboard_focus_escape_and_close(self):
        self.call('api/v1/motor/regras')
        before=self.flow();selected=self.page.evaluate('structuredClone(selectedHTTP)')
        for key in ['Enter','Space']:
            open_options(self.page);self.page.locator('#open-history').focus();self.page.keyboard.press(key)
            self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-history')
            self.page.keyboard.press('Shift+Tab')
            self.assertTrue(self.page.locator('#history-list button').last.evaluate('e=>e===document.activeElement'))
            self.page.keyboard.press('Tab')
            self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-history')
            self.page.keyboard.press('Escape')
            self.page.wait_for_function("document.activeElement.id==='open-history'")
            self.assertEqual(self.page.evaluate('historySnapshot.length'),0)
        self.assertEqual(self.flow(),before)
        self.assertEqual(self.page.evaluate('selectedHTTP'),selected)
        # A close event queued for the previous inspector must not clear a new one.
        self.page.evaluate("openJSON('response',document.querySelector('[data-expand-json=response]'));closeInspector();openEndpointDocumentation(document.querySelector('#endpoint-path'))")
        self.page.locator('.api-doc-intro').wait_for()
        self.page.keyboard.press('Escape')
        self.page.wait_for_function("document.activeElement.id==='endpoint-path'")

    def test_chg16_ca06_history_selection_is_read_only_and_inspectable(self):
        earlier=self.call('api/v1/motor/regras')
        self.call('api/v1/consentimentos/ofertas/ACC-01')
        before=self.flow();requests=[];self.page.on('request',lambda request:requests.append(request.url))
        with self.app.state.store.connect() as db:proofs=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/api/v1/motor/regras').first.click()
        self.page.wait_for_function("!document.querySelector('#history-dialog').open && document.activeElement.id==='open-history'")
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),earlier['body'])
        self.assertFalse(self.page.locator('#request-card').is_visible())
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),earlier['body'])
        self.page.keyboard.press('Escape')
        self.assertEqual(self.flow(),before)
        self.assertEqual(requests,[])
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],proofs)
        self.page.locator('#endpoint-path').click();self.page.locator('.api-doc-intro').wait_for()
        self.assertIn('Consultar regras do motor',self.page.locator('#inspector-title').inner_text())

    def test_chg16_ca07_new_calls_do_not_replace_snapshot_items_and_reset_closes(self):
        earlier=self.call('api/v1/motor/regras')
        open_history(self.page)
        listed=self.page.locator('#history-list button').all_text_contents()
        self.call('api/v1/consentimentos/ofertas/ACC-01')
        self.assertEqual(self.page.locator('#history-list button').all_text_contents(),listed)
        self.assertEqual(self.page.locator('#history-count').text_content(),'2 chamadas')
        self.page.locator('#history-list button').first.click()
        self.page.wait_for_function("!document.querySelector('#history-dialog').open && document.activeElement.id==='open-history'")
        self.assertEqual(self.page.evaluate('selectedHTTP.response'),earlier['body'])
        open_history(self.page)
        self.assertIn('/api/v1/consentimentos/ofertas/ACC-01',self.page.locator('#history-list button').first.inner_text())
        self.page.evaluate("tool('reset')")
        self.assertFalse(self.page.locator('#history-dialog').is_visible())
        self.assertEqual(self.page.evaluate('historySnapshot.length'),0)
        old=self.page.evaluate('state.session')
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('old=>state.session!==old',arg=old)
        self.assertFalse(self.page.locator('#history-dialog').is_visible())

    def test_chg16_ca08_proxy_mobile_and_large_history_are_accessible(self):
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null')
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertIn('data:font/ttf;base64,',self.page.content())
        self.page.evaluate("for(let i=0;i<205;i++)remember({callId:'demo-'+i,path:'/api/v1/motor/regras?exemplo='+i,method:'GET',request:null,response:{dados:{i}},status:200,elapsed:1})")
        self.assertEqual(self.page.evaluate('state.history.length'),200)
        for width,height in [(1585,992),(1280,640),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            open_history(self.page)
            box=self.page.locator('#history-dialog').bounding_box()
            self.assertGreaterEqual(box['x'],0);self.assertGreaterEqual(box['y'],0)
            self.assertLessEqual(box['x']+box['width'],width+1);self.assertLessEqual(box['y']+box['height'],height+1)
            self.assertEqual(self.page.locator('#history-list button').count(),200)
            self.assertTrue(self.page.locator('#history-list').evaluate('e=>e.scrollHeight>e.clientHeight'))
            self.page.locator('#history-list button').last.scroll_into_view_if_needed()
            self.page.screenshot(path=f'artifacts/browser/chg16-history-{width}.png',full_page=False)
            self.page.keyboard.press('Escape')
        self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),391)


if __name__=='__main__':unittest.main()
