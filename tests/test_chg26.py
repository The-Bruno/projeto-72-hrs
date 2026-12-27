"""CHG-26: atalhos reais, FAB do smartphone e partilha de altura por conteúdo."""
import json
from pathlib import Path
import re
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_history,close_options

ROOT=Path(__file__).resolve().parents[1]
PRODUCTS=['ANTECIPACAO_CREDITO','CONSIGNADO','EMPRESTIMO_CLT','CREDITO_IMOBILIARIO','CREDITO_PESSOAL','FINANCIAMENTO_VEICULOS_BENS']
NAMES=['Pix','Antecipação de crédito','Consignado','Empréstimo CLT','Crédito imobiliário','Crédito pessoal','Financiamento de Veículos/Bens','Preferências de Ofertas']

@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class HomeAndJson(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown
    enter=helpers.BrowserAcceptance.enter

    def settle(self):
        self.page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
        self.page.wait_for_function('jsonLayoutFrame===null && !state.busy')

    def show(self,request,response,presence=None):
        self.page.evaluate('([q,s,p])=>showHTTP("/api/v1/exemplo","POST",q,s,200,1,p||{})',[request,response,presence])
        self.settle()

    def dimensions(self):
        return self.page.evaluate('''()=>[...document.querySelectorAll('#json-panels>.json-card:not([hidden])')].map(c=>({height:c.getBoundingClientRect().height,body:c.querySelector('pre').clientHeight,scroll:c.querySelector('pre').scrollHeight}))''')

    def test_ca73_01_eight_shortcuts_three_accounts(self):
        self.enter()
        for account in ['ACC-01','ACC-02','ACC-03']:
            self.page.evaluate('a=>{state.account=a;go("home",false)}',account)
            self.assertEqual(self.page.locator('.quick-actions button span').all_text_contents(),NAMES)
            boxes=self.page.locator('.quick-actions button').evaluate_all('(es)=>es.map(e=>({x:e.offsetLeft,y:e.offsetTop}))')
            self.assertEqual(len({b['y'] for b in boxes}),2)
            self.assertEqual(len({b['x'] for b in boxes}),4)
            self.assertEqual(self.page.locator('.quick-actions [data-product=SAQUE_FGTS],.quick-actions [data-action=debts]').count(),0)
            self.assertEqual(self.page.locator('.debt-banner').count(),1)
        self.page.locator('.debt-banner').click()
        self.page.wait_for_function('state.screen==="openFinance"')

    def test_ca73_02_all_destinations_reuse_authorization(self):
        self.enter()
        for product in PRODUCTS:
            self.page.locator('.quick-actions [data-product='+product+']').click()
            self.page.wait_for_function('state.screen==="credit" || state.screen==="openFinance"')
            if self.page.evaluate('state.screen')=='openFinance':
                self.page.get_by_role('button',name='Autorizar e continuar',exact=True).click()
            self.page.locator('[data-form=simulate]').wait_for()
            self.assertEqual(self.page.evaluate('state.product'),product)
            self.page.locator('#android-back').click();self.page.wait_for_function('state.screen==="home"')
        self.page.locator('.quick-actions [data-action=pix]').click();self.page.locator('[data-form=pix-query]').wait_for()
        self.page.locator('#android-back').click()
        self.page.locator('.quick-actions [data-action=preferences]').click()
        self.page.locator('[data-form=preferences]').wait_for()

    def test_ca73_03_preferences_guidance_and_api(self):
        self.enter();self.page.locator('.quick-actions [data-action=preferences]').click()
        self.page.get_by_role('button',name='Salvar minhas escolhas',exact=True).click()
        self.page.get_by_text('Início → Preferências de Ofertas',exact=True).wait_for()
        self.page.get_by_role('button',name='Ir para o início',exact=True).click()
        result=self.page.evaluate('inspectAPI("api/v1/consentimentos/ofertas/ACC-01")')
        self.assertEqual(result['data']['caminho_alteracao'],'Início → Preferências de Ofertas')

    def test_ca74_01_fab_stays_in_phone_clear_footer(self):
        self.enter()
        for w,h in [(1920,1080),(1366,768),(390,650)]:
            self.page.set_viewport_size(dict(width=w,height=h))
            before=self.page.locator('.fab').bounding_box()
            for position in [0,10000,50]:
                self.page.locator('#screen').evaluate('(e,y)=>e.scrollTop=y',position)
                self.assertEqual(self.page.locator('.fab').bounding_box(),before)
                nav=self.page.locator('.android-nav').bounding_box();screen=self.page.locator('#screen').bounding_box()
                self.assertLessEqual(before['y']+before['height'],nav['y'])
                self.assertLessEqual(screen['y']+screen['height'],before['y'])
            self.page.locator('.fab').click();self.assertFalse(self.page.locator('.fab').is_visible())
            self.page.locator('#android-back').click()

    def test_ca74_02_menu_only_fgts_catalog_unchanged(self):
        self.enter();self.page.locator('.fab').click()
        self.page.screenshot(path='artifacts/browser/chg26-menu-fgts.png',full_page=True)
        self.assertEqual(self.page.locator('.menu-body button span').all_text_contents(),['Saque FGTS'])
        self.assertEqual(self.page.locator('.menu-category,.menu-section,#menu-search').count(),0)
        self.page.locator('[data-product=SAQUE_FGTS]').click()
        self.page.get_by_role('button',name='Autorizar e continuar',exact=True).click()
        self.page.locator('[data-form=simulate]').wait_for();self.assertEqual(self.page.evaluate('state.product'),'SAQUE_FGTS')
        self.assertEqual(self.page.evaluate('state.rules.produtos.length'),7)
        self.page.evaluate('go("loans",false)')
        self.assertEqual(self.page.locator('.loan-list [data-product]').count(),7)

    def test_ca75_01_two_long_cards_share_equally(self):
        long={'linhas':list(range(120))};self.show(long,long)
        for w,h in [(1920,1080),(1366,768),(390,844)]:
            self.page.set_viewport_size(dict(width=w,height=h));self.settle()
            dims=self.dimensions();self.assertAlmostEqual(dims[0]['height'],dims[1]['height'],delta=1)
            self.assertTrue(all(d['scroll']>d['body'] for d in dims))
            self.page.screenshot(path=f'artifacts/browser/chg26-json-equal-{w}.png',full_page=True)
        self.page.get_by_role('button',name='Ampliar Request',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),long)

    def test_ca75_02_short_cards_release_space(self):
        long={'linhas':list(range(120))};short={'ok':True}
        for q,s,small in [(short,long,0),(long,short,1)]:
            self.show(q,s);dims=self.dimensions()
            self.assertLess(dims[small]['height'],120);self.assertGreater(dims[1-small]['height'],400)
            self.assertLessEqual(dims[small]['scroll'],dims[small]['body']+1)
            self.page.screenshot(path=f'artifacts/browser/chg26-json-short-{small}.png',full_page=True)
        self.show(short,short);self.assertTrue(all(d['height']<120 for d in self.dimensions()))

    def test_ca75_03_absence_empty_single_and_reset(self):
        self.assertEqual(self.page.locator('.json-card:visible').count(),0)
        self.show(None,{'ok':True});self.assertFalse(self.page.locator('#request-card').is_visible())
        self.assertLess(self.dimensions()[0]['height'],120)
        self.show({},{});self.assertTrue(all(d['body']<35 for d in self.dimensions()))
        self.show({'linhas':list(range(120))},None);self.assertFalse(self.page.locator('#response-card').is_visible())
        self.assertGreater(self.dimensions()[0]['height'],400)
        self.page.evaluate('clearXray()');self.settle();self.assertEqual(self.page.locator('.json-card:visible').count(),0)

    def test_ca75_04_history_snapshot_relayouts_without_replay(self):
        self.page.evaluate('api("api/v1/motor/regras")');self.page.wait_for_function('flowPresentation.timer===null')
        flow=self.page.locator('#flow-blocks').inner_html()
        self.show({'linhas':list(range(120))},{'linhas':list(range(120))})
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        open_history(self.page);self.page.locator('#history-list button').first.click()
        self.page.wait_for_function('document.activeElement.id==="open-history"');close_options(self.page);self.settle()
        self.assertFalse(self.page.locator('#request-card').is_visible());self.assertEqual(requests,[])
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),flow)
        self.assertIn('dados',json.loads(self.page.locator('#response-json').inner_text()))

    def test_ca737475_05_fonts_responsive_proxy_and_inline(self):
        self.enter();current=self.page.locator('head>style').text_content()
        font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        old=(ROOT/'tests/fixtures/style-pre-chg26.css').read_text(encoding='utf-8').replace('{{NUNITO_FONT}}',font)
        measure='''()=>[...document.querySelectorAll('.quick-actions button,.quick-actions i,.fab,.balance strong,#request-json,#response-json')].map(e=>{const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.lineHeight]})'''
        for w,h in [(1920,1080),(1366,768),(1024,768),(768,1024),(390,844),(390,550)]:
            self.page.set_viewport_size(dict(width=w,height=h));self.page.evaluate('document.fonts.ready');self.settle()
            actual=self.page.evaluate(measure)
            try:
                self.page.evaluate('css=>document.querySelector("head>style").textContent=css',old)
                self.assertEqual(self.page.evaluate(measure),actual)
            finally:self.page.evaluate('css=>document.querySelector("head>style").textContent=css',current)
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),w+1)
            self.assertEqual(self.page.locator('.quick-actions button').count(),8)
            self.page.locator('.quick-actions button').last.focus();self.assertTrue(self.page.locator('.quick-actions button').last.evaluate('e=>e===document.activeElement'))
            self.page.locator('#screen').evaluate('e=>e.scrollTop=0')
            if w==1920:
                banner=self.page.locator('.debt-banner').bounding_box();screen=self.page.locator('#screen').bounding_box()
                self.assertLessEqual(banner['y']+banner['height'],screen['y']+screen['height']+1)
            if w in [1920,390]:self.page.screenshot(path=f'artifacts/browser/chg26-home-{w}x{h}.png',full_page=True)
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy);response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null')
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.assertEqual(self.app.openapi()['openapi'],'3.0.3');self.assertEqual(len(self.app.openapi()['paths']),60)
