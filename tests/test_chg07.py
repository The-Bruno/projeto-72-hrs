"""CHG-07 coverage retained after CHG-10 restores readable sizes and page scrolling."""
import json
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

DESKTOPS=[(1280,640),(1280,720),(1366,657),(1440,900),(1536,730),(1585,992),(1920,900),(1920,1080)]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class ViewportBrowser(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        return self.page.evaluate('async ([p,m,b])=>await api(p,m,b)',[path,method,body])

    def viewport(self,width,height):
        self.page.set_viewport_size({'width':width,'height':height})
        self.page.evaluate('document.fonts.ready')
        self.page.evaluate('window.scrollTo(0,0)')

    def accessible_page(self):
        dimensions=self.page.evaluate('''() => ({width:innerWidth,height:innerHeight,
            scrollWidth:document.scrollingElement.scrollWidth,scrollHeight:document.scrollingElement.scrollHeight,
            overflow:getComputedStyle(document.body).overflowY,zoom:getComputedStyle(document.body).zoom,
            transform:getComputedStyle(document.body).transform})''')
        self.assertLessEqual(dimensions['scrollWidth'],dimensions['width']+1,dimensions)
        self.assertNotIn(dimensions['overflow'],['hidden','clip'],dimensions)
        self.assertEqual(dimensions['transform'],'none')
        self.assertIn(dimensions['zoom'],['1','normal'])

    def within(self,selector):
        viewport=self.page.viewport_size
        elements=self.page.locator(selector)
        self.assertGreater(elements.count(),0,selector)
        for element in elements.all():
            element.evaluate('(e)=>e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"})')
            box=element.bounding_box()
            self.assertIsNotNone(box,selector)
            self.assertGreaterEqual(box['x'],-1,selector)
            self.assertGreaterEqual(box['y'],-1,selector)
            self.assertLessEqual(box['x']+box['width'],viewport['width']+1,selector)
            self.assertLessEqual(box['y']+box['height'],viewport['height']+1,selector)
            self.assertTrue(element.evaluate('''el=>{const r=el.getBoundingClientRect();
                const top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                return top===el||el.contains(top)}'''),selector)

    def test_chg07_ca01_initial_viewport_matrix_and_reload(self):
        for width,height in DESKTOPS:
            with self.subTest(viewport=(width,height)):
                self.viewport(width,height)
                self.accessible_page()
                self.within('.workspace-header h1, .tools summary, #phone, .login-actions button, .login-footer button, .android-nav button, [data-offer], .flow-title, .xray-heading, .endpoint, .json-card header:visible, .stack, #open-history:visible, .correlation')
                self.assertTrue(self.page.locator('#screen').evaluate('(e)=>e.scrollHeight<=e.clientHeight+1'))
                self.page.screenshot(path=f'artifacts/browser/chg07-initial-{width}x{height}.png',full_page=True)
        self.viewport(1280,640)
        self.page.reload()
        self.page.wait_for_function('state.accounts.length===3 && state.rules!==null && flowPresentation.timer===null')
        self.accessible_page()
        self.assertEqual(self.page.evaluate('state.history.length'),0)
        self.assertEqual(self.page.locator('#retention').inner_text(),'Aguardando chamada')

    def test_chg07_ca02_proportional_phone_and_side_by_side_panels(self):
        for width,height in DESKTOPS:
            self.viewport(width,height)
            left,middle,right=[self.page.locator(s).bounding_box() for s in ['.simulator','#flow','.xray']]
            pairs=[(left,middle),(middle,right)] if width>=1366 else [(left,middle)]
            for a,b in pairs:
                self.assertLessEqual(a['x']+a['width'],b['x'])
                self.assertAlmostEqual(a['y'],b['y'],delta=1)
                self.assertAlmostEqual(a['height'],b['height'],delta=1)
            if width<1366:self.assertGreater(right['y'],left['y'])
            self.assertGreater(right['width'],middle['width'])
            phone=self.page.locator('#phone').bounding_box()
            # CHG-18 changes only the phone height to fit short desktop windows.
            self.assertEqual(phone['width'],300)
            self.assertGreaterEqual(phone['height'],480)
            self.assertLessEqual(phone['height'],624)
        small=self.page.locator('#phone').bounding_box()
        self.viewport(1280,640)
        self.assertLessEqual(self.page.locator('#phone').bounding_box()['height'],small['height'])

    def test_chg07_ca03_compact_controls_are_reachable_and_operate(self):
        self.viewport(1280,640)
        for element in self.page.locator('.android-nav button, .login-actions button').all():
            box=element.bounding_box()
            self.assertGreaterEqual(box['height'],44)
        self.page.get_by_role('button',name='Trocar',exact=True).click()
        self.page.locator('[data-account=ACC-02]').click()
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('#offer-notice-continue').click()  # CHG-27: configurar pelo aviso inicial.
        self.page.get_by_role('button',name='Salvar minhas escolhas').wait_for()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        for button in self.page.locator('[data-offer]').all():
            modality=button.get_attribute('data-offer')
            button.click()
            self.page.wait_for_function('(m)=>selectedHTTP.request?.modalidade===m',arg=modality)
            self.assertEqual(self.page.evaluate('selectedHTTP.status'),403)
            self.accessible_page()
        self.page.locator('#android-back').click()
        self.page.locator('#android-home').click()
        self.page.locator('.desktop-apps').wait_for()
        self.page.locator('#android-multi').click()
        self.page.get_by_role('button',name='Contratar empréstimo externo').wait_for()
        self.accessible_page()

    def test_chg07_ca04_long_json_flow_and_expanded_history(self):
        self.viewport(1280,640)
        self.call('api/v1/consentimentos/open-finance/ACC-01','POST',{'autorizar':True,'versao_esperada':0})
        self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertGreater(self.page.locator('.flow-block').count(),6)
        self.page.locator('#flow-blocks').evaluate('(e)=>e.scrollTop=e.scrollHeight')
        last=self.page.locator('.flow-block').last
        self.assertTrue(last.evaluate('(e)=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return a.bottom<=b.bottom+1}'))
        self.page.evaluate("""const response=structuredClone(selectedHTTP.response);
            response.leitura_demo=Array.from({length:400},(_,i)=>({i,texto:'conteudo ficticio '.repeat(10)}));
            response.ultimo_campo='FINAL_RESPONSE';
            const request={lista:response.leitura_demo,ultimo_campo:'FINAL_REQUEST'};
            showHTTP(selectedHTTP.path,'POST',request,response,200,1);""")
        for name,selector,field in [('Request','#request-json','FINAL_REQUEST'),('Response','#response-json','FINAL_RESPONSE')]:
            self.assertTrue(self.page.locator(selector).evaluate('(e)=>e.scrollHeight>e.clientHeight'))
            self.page.locator(selector).evaluate('(e)=>e.scrollTop=e.scrollHeight')
            self.assertGreater(self.page.locator(selector).evaluate('(e)=>e.scrollTop'),0)
            expected=json.loads(self.page.locator(selector).inner_text())
            self.page.get_by_role('button',name=f'Ampliar {name}',exact=True).click()
            self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),expected)
            self.page.locator('#inspector-content').evaluate('(e)=>e.scrollTop=e.scrollHeight')
            self.assertIn(field,self.page.locator('.inspector-json').inner_text())
            self.page.keyboard.press('Escape')
            self.assertEqual(self.page.evaluate('document.activeElement.getAttribute("aria-label")'),f'Ampliar {name}')
        open_history(self.page)
        self.accessible_page()
        self.within('#history-dialog .inspector-heading, #close-history')
        self.page.locator('#history-list').evaluate('(e)=>e.scrollTop=e.scrollHeight')
        self.page.locator('#history-list button').last.scroll_into_view_if_needed()
        self.page.screenshot(path='artifacts/browser/chg07-content-1280x640.png',full_page=True)

    def test_chg07_ca05_visible_flow_resize_preserves_session(self):
        original=self.page.evaluate('({session:state.session,account:state.account})')
        for width,height in DESKTOPS:
            self.viewport(width,height)
            before=self.page.locator('.workspace').bounding_box()
            self.page.locator('.tools summary').click()
            self.assertEqual(self.page.get_by_role('button',name='Mostrar/Ocultar Fluxograma',exact=True).count(),0)
            self.assertTrue(self.page.locator('#flow').is_visible())
            self.page.locator('.tools summary').click()
            self.assertEqual(self.page.locator('.workspace').bounding_box(),before)
            self.accessible_page()
        self.assertEqual(self.page.evaluate('({session:state.session,account:state.account})'),original)
        self.assertEqual(self.page.evaluate('state.history.length'),0)

    def test_chg07_ca06_small_viewports_reflow_without_horizontal_scroll(self):
        for width,height in [(390,844),(1024,768),(1280,600)]:
            self.viewport(width,height)
            self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),width+1)
            self.assertGreater(self.page.evaluate('document.scrollingElement.scrollHeight'),height)
            self.page.locator('[data-offer=SAQUE_FGTS]').scroll_into_view_if_needed()
            open_options(self.page);self.page.locator('#open-history').scroll_into_view_if_needed()
            self.page.locator('#android-home').click()
            self.page.locator('.desktop-apps').wait_for()
        self.assertNotIn('user-scalable=no',self.page.locator('meta[name=viewport]').get_attribute('content'))

    def test_chg07_ca07_prefix_proxy_keeps_inline_no_store(self):
        requests=[]
        def proxy(route):
            response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/'))
            route.fulfill(response=response)
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.on('request',lambda request:requests.append(request.url))
        self.viewport(1280,640)
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null && state.accounts.length===3')
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('link[rel=stylesheet],script[src],img[src^="http"]').count(),0)
        self.assertTrue(self.page.locator('.brand-logo').get_attribute('src').startswith('data:image/'))
        self.assertTrue(all(url.startswith(self.url+'/prefix/') for url in requests),requests)
        self.accessible_page()

    def test_chg07_ca08_opening_stays_technical_and_inspection_stays_complete(self):
        self.viewport(1280,640)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)
        result=self.call('api/v1/motor/regras')
        self.assertFalse(result['body']['auditoria']['aplicavel'])
        self.page.locator('#endpoint-path').click()
        self.page.locator('.api-doc-intro').wait_for()
        self.assertEqual(self.page.locator('#inspector-title').inner_text(),'Consultar regras do motor')
        self.page.keyboard.press('Escape')
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'endpoint-path')
        self.accessible_page()
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)


if __name__=='__main__':unittest.main()
