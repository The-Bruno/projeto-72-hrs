"""CHG-18: readable typography, viewport fit and responsive access to all content."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

ROOT=Path(__file__).resolve().parents[1]
DESKTOPS=[(2560,1320),(1920,1080),(1920,950),(1920,900),(1585,992),(1536,740),(1440,800),(1366,740)]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class ResponsiveReadability(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def viewport(self,width,height):
        self.page.set_viewport_size({'width':width,'height':height})
        self.page.evaluate('document.fonts.ready')
        self.page.evaluate('window.scrollTo(0,0)')

    def call(self,path,method='GET',body=None):
        result=self.page.evaluate('([p,m,b])=>api(p,m,b)',[path,method,body])
        self.page.wait_for_function('flowPresentation.timer===null')
        return result

    def no_outer_scroll(self):
        dimensions=self.page.evaluate('''() => ({width:innerWidth,height:innerHeight,
          scrollWidth:document.scrollingElement.scrollWidth,scrollHeight:document.scrollingElement.scrollHeight,
          overflow:getComputedStyle(document.body).overflowY})''')
        self.assertLessEqual(dimensions['scrollWidth'],dimensions['width']+1,dimensions)
        self.assertLessEqual(dimensions['scrollHeight'],dimensions['height']+1,dimensions)
        self.assertNotIn(dimensions['overflow'],['hidden','clip'])
        return dimensions

    def within(self,selector):
        viewport=self.page.viewport_size
        for element in self.page.locator(selector).all():
            box=element.bounding_box()
            self.assertIsNotNone(box,selector)
            self.assertGreaterEqual(box['x'],-1,selector)
            self.assertGreaterEqual(box['y'],-1,selector)
            self.assertLessEqual(box['x']+box['width'],viewport['width']+1,selector)
            self.assertLessEqual(box['y']+box['height'],viewport['height']+1,selector)
            self.assertTrue(element.evaluate('''e=>{const r=e.getBoundingClientRect(),top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return top===e||e.contains(top)}'''),selector)

    def test_chg18_ca01_desktop_fit_and_complete_login(self):
        measurements=[]
        for width,height in DESKTOPS:
            with self.subTest(viewport=(width,height)):
                self.viewport(width,height)
                dimensions=self.no_outer_scroll()
                self.within('h1,.tools summary,#phone,.login-actions button,.login-footer button,.android-nav button,[data-offer],.panel-heading,.json-card header:visible,#open-history:visible,.correlation')
                panels=[self.page.locator(s).bounding_box() for s in ['.simulator','#flow','.xray']]
                for left,right in zip(panels,panels[1:]):
                    self.assertLessEqual(left['x']+left['width'],right['x'])
                    self.assertAlmostEqual(left['y'],right['y'],delta=1)
                    self.assertAlmostEqual(left['height'],right['height'],delta=1)
                phone=self.page.locator('#phone').bounding_box()
                offers=self.page.locator('.offer-controls').bounding_box()
                heading=self.page.locator('.simulator>.panel-heading').bounding_box()
                self.assertLessEqual(heading['y']+heading['height'],phone['y'])
                self.assertLessEqual(phone['y']+phone['height'],offers['y'])
                self.assertLessEqual(offers['y']+offers['height'],panels[0]['y']+panels[0]['height'])
                self.assertTrue(self.page.locator('#screen').evaluate('e=>e.scrollHeight<=e.clientHeight+1'))
                measurements.append({'viewport':[width,height],'page':dimensions,'phone':phone,'panels':panels})
                self.page.screenshot(path=f'artifacts/browser/chg18-{width}x{height}.png',full_page=True)
        self.page.reload();self.page.wait_for_function('state.rules!==null && state.accounts.length===3')
        self.no_outer_scroll()
        (ROOT/'artifacts/chg18-desktop.json').write_text(json.dumps(measurements,indent=2),encoding='utf-8')

    def test_chg18_ca02_fonts_equal_independent_pre_change_reference(self):
        reference=(ROOT/'tests/fixtures/style-pre-chg18.css').read_bytes()
        expected_hash=json.loads((ROOT/'tests/fixtures/assets-chg16.json').read_text(encoding='utf-8'))['style.css']
        self.assertEqual(hashlib.sha256(reference).hexdigest(),expected_hash)
        current=self.page.locator('head>style').text_content()
        font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        baseline=reference.decode('utf-8').replace('{{NUNITO_FONT}}',font)+'\n'+(ROOT/'app/static/css/cenarios.css').read_text(encoding='utf-8')
        self.call('api/v1/motor/regras')
        measure='''() => Object.fromEntries(['h1','.panel-heading','.endpoint-doc','.json-card header strong','.json-card header strong span',
          '.flow-label','.flow-block small','.offer-controls p','.offer-controls button','.login-details strong','.login-actions button',
          '.login-footer button','.android-nav button','#request-json','#response-json','.history-link strong'].map(s=>[s,[...document.querySelectorAll(s)].map(e=>{
            const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.fontWeight,c.lineHeight,c.letterSpacing];})]))'''
        results=[]
        for width,height in DESKTOPS+[(1024,768),(390,844),(360,800)]:
            self.viewport(width,height)
            actual=self.page.evaluate(measure)
            try:
                self.page.evaluate("css=>document.querySelector('head>style').textContent=css",baseline)
                self.page.evaluate('document.fonts.ready')
                self.assertEqual(actual,self.page.evaluate(measure),f'{width}x{height}')
            finally:self.page.evaluate("css=>document.querySelector('head>style').textContent=css",current)
            results.append({'viewport':[width,height],'styles':actual})
        self.assertTrue(self.page.evaluate('''() => ['body','.window','.workspace','#phone'].every(s=>{
          const c=getComputedStyle(document.querySelector(s)),m=c.transform==='none'?new DOMMatrix():new DOMMatrix(c.transform);
          return m.a===1 && m.d===1 && ['1','normal'].includes(c.zoom);})'''))
        (ROOT/'artifacts/chg18-typography.json').write_text(json.dumps(results,indent=2),encoding='utf-8')

    def test_chg18_ca03_low_desktop_controls_and_offers_operate(self):
        self.viewport(1366,740)
        self.assertEqual(self.page.locator('#phone').bounding_box()['width'],300)
        self.assertGreaterEqual(self.page.locator('#phone').bounding_box()['height'],480)
        for element in self.page.locator('.android-nav button,.login-actions button').all():
            self.assertGreaterEqual(element.bounding_box()['height'],44)
        self.page.get_by_role('button',name='Trocar',exact=True).click()
        self.page.locator('[data-account=ACC-02]').click()
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('#offer-notice-continue').click()  # CHG-27: configurar pelo aviso inicial.
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        for button in self.page.locator('[data-offer]').all():
            modality=button.get_attribute('data-offer');button.click()
            self.page.wait_for_function('(m)=>selectedHTTP.request?.modalidade===m',arg=modality)
            self.assertEqual(self.page.evaluate('selectedHTTP.status'),403)
            self.no_outer_scroll()
        self.page.locator('#android-home').click();self.page.locator('.desktop-apps').wait_for()
        self.page.locator('#android-back').click()
        self.page.locator('#android-multi').click()
        self.page.get_by_role('button',name='Contratar empréstimo externo').wait_for()
        self.no_outer_scroll()

    def test_chg18_ca04_long_real_chain_and_complete_json(self):
        self.viewport(1366,740)
        self.assertEqual(self.call('api/v1/consentimentos/open-finance/ACC-01','POST',{'autorizar':True,'versao_esperada':0})['status'],200)
        self.assertEqual(self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')['status'],200)
        self.assertGreater(self.page.locator('.flow-block').count(),6)
        self.assertEqual(self.page.locator('.flow-block').count(),self.page.evaluate('state.events.length'))
        self.page.locator('#flow-blocks').evaluate('e=>e.scrollTop=e.scrollHeight')
        self.assertTrue(self.page.locator('.flow-block').last.evaluate('e=>e.getBoundingClientRect().bottom<=e.parentElement.getBoundingClientRect().bottom+1'))
        flow=self.page.locator('#flow-blocks').inner_html()
        self.page.evaluate("""const payload={lista:Array.from({length:400},(_,i)=>({i,texto:'Conteudo ficticio '.repeat(8)})),ultimo:'FINAL'};
          showHTTP(selectedHTTP.path,'POST',payload,payload,200,1);""")
        for name,selector,minimum in [('Request','#request-json',3),('Response','#response-json',6)]:
            area=self.page.locator(selector)
            visible=area.evaluate('e=>{const c=getComputedStyle(e);return (e.clientHeight-parseFloat(c.paddingTop)-parseFloat(c.paddingBottom))/parseFloat(c.lineHeight)}')
            self.assertGreaterEqual(visible,minimum)
            self.assertTrue(area.evaluate('e=>e.scrollHeight>e.clientHeight'))
            area.evaluate('e=>e.scrollTop=e.scrollHeight')
            self.assertGreater(area.evaluate('e=>e.scrollTop'),0)
            expected=json.loads(area.inner_text())
            close_options(self.page)
            self.page.get_by_role('button',name='Ampliar '+name,exact=True).click()
            self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),expected)
            self.page.keyboard.press('Escape')
            self.assertEqual(self.page.evaluate('document.activeElement.getAttribute("aria-label")'),'Ampliar '+name)
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),flow)
        self.no_outer_scroll();self.within('.json-card header,#open-history:visible,.correlation')
        self.page.screenshot(path='artifacts/browser/chg18-content-1366x740.png',full_page=True)

    def test_chg18_ca05_empty_cards_and_history_keep_independent_state(self):
        self.viewport(1536,740)
        for request,response in [(None,{}),({}, {'dados':{'lista':list(range(200))}}),({'dados':list(range(200))},None)]:
            self.page.evaluate('([a,b])=>showHTTP("/api/v1/motor/regras","POST",a,b,200,1)',[request,response])
            for selector,value in [('#request-json',request),('#response-json',response)]:
                if value is None:
                    self.assertFalse(self.page.locator(selector).is_visible())
                elif value=={}:
                    self.assertTrue(self.page.locator(selector).evaluate('e=>{const c=getComputedStyle(e);return e.closest(".json-card").classList.contains("is-empty")&&Math.abs(e.clientHeight-parseFloat(c.lineHeight)-parseFloat(c.paddingTop)-parseFloat(c.paddingBottom))<=1}'))
            self.no_outer_scroll()
        result=self.call('api/v1/motor/regras')
        before=self.page.locator('#flow-blocks').inner_html()
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        open_history(self.page)
        self.page.locator('#history-list button').first.click()
        self.assertEqual(self.page.evaluate('selectedHTTP.response'),result['body'])
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),before)
        self.assertEqual(requests,[])
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.page.keyboard.press('Escape');self.no_outer_scroll()

    def test_chg18_ca06_resize_and_tools_preserve_active_interaction(self):
        self.call('api/v1/motor/regras')
        state=self.page.evaluate('JSON.stringify({session:state.session,account:state.account,screen:state.screen,events:state.events,history:state.history,flow:flowContext})')
        for width,height in DESKTOPS:
            self.viewport(width,height);self.no_outer_scroll()
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        after=self.page.evaluate('JSON.stringify({session:state.session,account:state.account,screen:state.screen,events:state.events,history:state.history,flow:flowContext})')
        # Tools add a technical history entry; they must preserve the simulator/flow state.
        before=json.loads(state);after=json.loads(after)
        self.assertEqual({k:v for k,v in before.items() if k!='history'},{k:v for k,v in after.items() if k!='history'})
        self.assertGreaterEqual(len(after['history']),len(before['history']))
        self.assertEqual(self.page.locator('#close-flow,[data-tool=flow]').count(),0)

    def test_chg18_ca07_responsive_breakpoints_and_zoom_equivalent_area(self):
        for width,height in [(1280,720),(1024,768),(768,1024),(390,844),(360,800),(1366,650),(850,900),(851,900),(1365,900),(1366,900),(960,480)]:
            with self.subTest(viewport=(width,height)):
                self.viewport(width,height)
                self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),width+1)
                left,middle,right=[self.page.locator(s).bounding_box() for s in ['.simulator','#flow','.xray']]
                if width<=850:
                    self.assertLessEqual(left['y']+left['height'],middle['y'])
                    self.assertLessEqual(middle['y']+middle['height'],right['y'])
                elif width<1366:
                    self.assertLessEqual(left['x']+left['width'],middle['x'])
                    self.assertGreaterEqual(right['y'],max(left['y']+left['height'],middle['y']+middle['height']))
                else:self.assertLessEqual(middle['x']+middle['width'],right['x'])
                open_options(self.page)
                for selector in ['[data-offer=SAQUE_FGTS]','#open-history']:
                    self.page.locator(selector).scroll_into_view_if_needed();self.within(selector)
                self.assertNotIn(self.page.evaluate('getComputedStyle(document.body).overflowY'),['hidden','clip'])
                self.page.screenshot(path=f'artifacts/browser/chg18-responsive-{width}x{height}.png',full_page=True)
        self.assertNotIn('user-scalable=no',self.page.locator('meta[name=viewport]').get_attribute('content'))

    def test_chg18_ca08_proxy_inline_contract_and_data_schema(self):
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        self.viewport(1920,900)
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null && state.accounts.length===3')
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.no_outer_scroll()
        from openapi_spec_validator import validate
        schema=self.app.openapi();validate(schema)
        self.assertEqual(schema['openapi'],'3.0.3');self.assertEqual(len(schema['paths']),60)
        with self.app.state.store.connect() as db:
            ddl=[dict(r) for r in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name')]
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)
        self.assertEqual(ddl,__import__('tests.evolution',fromlist=['expected_ddl']).expected_ddl())


if __name__=='__main__':unittest.main()
