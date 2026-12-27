"""CHG-03: composição renderizada e preservação dos contratos de interação."""
import json
import unittest
from pathlib import Path

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options


@unittest.skipUnless(helpers.AVAILABLE, 'Dependências HTTP/browser ausentes')
class RedesignBrowser(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        return self.page.evaluate('async ([p,m,b])=>await api(p,m,b)',[path,method,body])

    def test_chg03_ca01_ca02_geometry_and_header(self):
        self.page.set_viewport_size({'width':1585,'height':992})
        self.page.evaluate('document.fonts.ready')
        self.page.wait_for_function("state.flowMode==='LOCAL'")
        # CHG-10 restores the pre-CHG-07 dimensions; CHG-04 order remains.
        measured={s:self.page.locator(s).bounding_box() for s in ['.workspace-header','.simulator','#flow','.xray','#phone']}
        self.assertEqual(measured['.workspace-header'],{'x':0,'y':0,'width':1585,'height':60})
        panels=[measured[s] for s in ['.simulator','#flow','.xray']]
        for box in panels:
            # CHG-18 reduces the outer vertical spaces while retaining this column order.
            self.assertAlmostEqual(box['y'],72,delta=1)
            self.assertAlmostEqual(box['y']+box['height'],938,delta=1)
        self.assertAlmostEqual(panels[0]['x'],20,delta=1)
        for left,right in zip(panels,panels[1:]):
            self.assertAlmostEqual(right['x']-left['x']-left['width'],12,delta=1)
        self.assertGreater(panels[2]['width'],panels[1]['width']*1.7)
        phone=measured['#phone'];simulator=panels[0]
        self.assertAlmostEqual(phone['width']/phone['height'],25/52,delta=.002)
        self.assertAlmostEqual(phone['x']+phone['width']/2,simulator['x']+simulator['width']/2+4,delta=1)
        self.assertLess(phone['y']+phone['height'],simulator['y']+simulator['height'])
        self.assertEqual(self.page.locator('.chrome, #connector').count(),0)
        self.assertEqual(self.page.locator('.workspace-header h1').inner_text(),'simulador de app e raio-x da api')
        self.assertTrue(self.page.locator('.workspace-header').get_by_role('img',name='Banestes',exact=True).is_visible())
        self.page.locator('.tools summary').click()
        self.assertTrue(self.page.get_by_role('button',name='Regras do Motor',exact=True).is_visible())
        self.page.locator('.tools summary').click()
        self.page.screenshot(path='artifacts/browser/chg03-reference-1585.png',full_page=True)
        Path('artifacts/browser/chg03-geometry.json').write_text(json.dumps(measured,indent=2),encoding='utf-8')

    def test_chg03_ca03_ca05_offer_buttons_and_history(self):
        self.page.set_viewport_size({'width':1585,'height':992})
        buttons=self.page.locator('[data-offer]')
        boxes=[buttons.nth(i).bounding_box() for i in range(5)]
        self.assertEqual(len({round(b['y']) for b in boxes[:3]}),1)
        self.assertEqual(len({round(b['y']) for b in boxes[3:]}),1)
        self.assertGreater(boxes[3]['y'],boxes[0]['y'])
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        for i in range(5):
            buttons.nth(i).click()
            modality=buttons.nth(i).get_attribute('data-offer')
            self.page.wait_for_function('(m)=>selectedHTTP.request?.modalidade===m',arg=modality)
            self.assertEqual(self.page.evaluate('selectedHTTP.status'),403)
            with self.app.state.store.connect() as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM ofertas_eventos WHERE resultado='PERMITIDA'").fetchone()[0],0)
        previous=self.page.evaluate("structuredClone(state.history.find(h=>h.path==='/api/v1/ofertas/disparar'))")
        self.call('api/v1/motor/regras')
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/api/v1/ofertas/disparar').first.click()
        self.page.wait_for_function("selectedHTTP.path==='/api/v1/ofertas/disparar'")
        self.assertEqual(self.page.evaluate('selectedHTTP.request'),previous['request'])
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),previous['response'])
        self.assertIn(previous['response']['meta']['correlation_id'],self.page.locator('#correlation').inner_text())

    def test_chg03_ca04_ca06_real_timeline_and_states(self):
        self.page.wait_for_function("state.flowMode==='LOCAL'")
        self.assertEqual(self.page.locator('.flow-block.active').count(),0)
        # CHG-04 removes the five nonparticipant placeholders explicitly.
        self.assertEqual(self.page.locator('.flow-block[data-status=NAO_APLICAVEL]').count(),0)
        self.assertEqual(self.page.locator('.flow-dot').count(),0)
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.call('api/v1/consentimentos/open-finance/ACC-01','POST',{'autorizar':True,'versao_esperada':0})
        result=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertEqual(result['status'],200)
        self.page.wait_for_function("state.events.some(c=>c.endpoint.includes('/external/open-finance/')) && flowPresentation.timer===null")
        self.assertGreaterEqual(self.page.locator('.flow-block.active').count(),6)
        # CHG-14 removes the summary cards; the source data remains in Response.
        self.assertEqual(self.page.locator('.stack, .stack-grid').count(),0)
        self.assertGreater(result['body']['arquitetura_dados']['silver']['contratos_atuais_unicos'],0)
        denied=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-01','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12})
        self.assertEqual(denied['status'],200)
        self.assertFalse(denied['body']['dados']['aprovada'])
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertEqual(self.page.locator('.flow-block.blocked').count(),0)
        self.assertIn('Decisão NEGADO',self.page.locator('#flow-blocks').inner_text())
        self.assertEqual(self.page.locator('#http-status').inner_text(),'200 OK')
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.assertEqual(self.page.evaluate('flowContext.interaction'),denied['body']['meta']['interacao_id'])
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),denied['body'])
        self.page.screenshot(path='artifacts/browser/chg03-denied.png',full_page=True)

    def test_chg03_ca07_ca08_responsive_json_and_keyboard(self):
        self.call('api/v1/motor/regras')
        for width,height in [(1920,1080),(1585,992),(1440,900),(1280,720),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.evaluate('document.fonts.ready')
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),width+1)
            for selector in ['.phone','.xray','#flow','[data-offer=SAQUE_FGTS]']:
                self.assertTrue(self.page.locator(selector).is_visible())
            for selector in ['#android-back','#android-home','#android-multi','.login-actions button']:
                for box in self.page.locator(selector).all():
                    self.assertGreaterEqual(box.bounding_box()['height'],44)
            self.page.screenshot(path=f'artifacts/browser/chg03-login-{width}.png',full_page=True)
            opener=self.page.get_by_role('button',name='Ampliar Response',exact=True)
            opener.focus();self.page.keyboard.press('Enter')
            self.assertEqual(self.page.evaluate('document.activeElement.id'),'close-inspector')
            self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),self.page.evaluate('selectedHTTP.response'))
            self.page.keyboard.press('Escape')
            self.assertTrue(opener.evaluate('(e)=>e===document.activeElement'))
        self.page.locator('#endpoint-path').click()
        self.page.locator('.api-doc-intro').wait_for()
        self.assertEqual(self.page.locator('#inspector-title').inner_text(),'Consultar regras do motor')

    def test_chg03_ca09_inline_font_assets_under_proxy(self):
        requests=[]
        def proxy(route):
            response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/'))
            route.fulfill(response=response)
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.on('request',lambda request:requests.append(request.url))
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null')
        self.page.evaluate('document.fonts.ready')
        self.assertEqual(response.headers['cache-control'],'no-store')
        content=self.page.content()
        self.assertIn('data:font/ttf;base64,',content)
        self.assertNotIn('{{NUNITO_FONT}}',content)
        self.assertNotIn('material-apoio/',content)
        self.assertTrue(self.page.evaluate("document.fonts.check('900 30px Nunito')"))
        self.assertTrue(all(url.startswith(self.url+'/prefix/') or url.startswith('data:') for url in requests),requests)
        self.assertEqual(self.page_errors,[])


if __name__=='__main__':unittest.main()
