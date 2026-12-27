"""CHG-27: popup local adiável, decisões explícitas e contexto assíncrono."""
import json
from pathlib import Path
import re
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_history,close_options

ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Em atendimento às Resoluções BCB 602 e 603, para receber ofertas de crédito é necessário autorizar, selecionando o que deseja receber.'
PRODUCTS=['ANTECIPACAO_CREDITO','CONSIGNADO','EMPRESTIMO_CLT','CREDITO_IMOBILIARIO','CREDITO_PESSOAL','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS']

@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class OfferNotice(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def enter(self):
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('#offer-notice:visible').wait_for()

    def defer(self):
        self.page.locator('#offer-notice-later').click()
        self.assertFalse(self.page.locator('#offer-notice').is_visible())

    def flow(self):
        self.page.wait_for_function('flowPresentation.timer===null')
        return self.page.locator('#flow-blocks').inner_html()

    def preferences(self):
        return self.page.evaluate('inspectAPI("api/v1/consentimentos/ofertas/"+state.account)')['data']

    def test_ca76_01_first_entry_local_popup(self):
        self.assertFalse(self.page.locator('#offer-notice').is_visible());self.enter()
        self.assertEqual(self.page.evaluate('state.screen'),'home')
        self.assertEqual(self.page.locator('#offer-notice-message').inner_text(),MESSAGE)
        self.assertEqual(self.page.locator('#screen [data-form=preferences]').count(),0)
        self.assertTrue(self.page.locator('#screen').evaluate('e=>e.inert'))
        self.assertTrue(self.page.locator('.tools summary').is_enabled())
        self.page.screenshot(path='artifacts/browser/chg27-first-entry.png',full_page=True)

    def test_ca76_02_continue_requires_explicit_save(self):
        self.enter();calls=[];self.page.on('request',lambda r:calls.append((r.method,r.url)))
        self.page.locator('#offer-notice-continue').click()
        self.page.locator('[data-form=preferences]').wait_for()
        self.assertTrue(all(not c.is_checked() for c in self.page.locator('[data-form=preferences] input').all()))
        self.assertFalse(any(m=='PUT' for m,_ in calls));self.assertEqual(self.preferences()['versao'],0)
        self.page.get_by_role('button',name='Salvar minhas escolhas',exact=True).click()
        self.page.get_by_text('Início → Preferências de Ofertas',exact=True).wait_for()
        self.assertEqual(self.preferences()['versao'],1)
        self.assertFalse(self.page.evaluate('state.preferencesPending'))
        self.assertTrue(any(m=='PUT' for m,_ in calls))

    def test_ca76_03_close_paths_preserve_pending_and_flow(self):
        self.enter()
        for mode in ['later','close','Escape','android']:
            if mode!='later':self.page.evaluate('showOfferNotice()')
            flow=self.flow();calls=[];listener=lambda r:calls.append(r.url);self.page.on('request',listener)
            with self.app.state.store.connect() as db:before=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
            if mode=='later':self.defer()
            elif mode=='close':self.page.locator('#offer-notice-close').click()
            elif mode=='Escape':self.page.keyboard.press('Escape')
            else:self.page.locator('#android-back').click()
            self.page.remove_listener('request',listener)
            self.assertEqual(calls,[]);self.assertFalse(self.page.locator('#offer-notice').is_visible())
            self.assertEqual(self.page.evaluate('state.screen'),'home');self.assertTrue(self.page.evaluate('state.preferencesPending'))
            self.assertEqual(self.flow(),flow);self.assertFalse(self.page.locator('#screen').evaluate('e=>e.inert'))
            with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],before)
        self.assertEqual(self.preferences()['versao'],0)

    def test_ca77_01_seven_products_represent_notice_before_sources(self):
        self.enter();self.defer();calls=[];self.page.on('request',lambda r:calls.append(r.url))
        for product in PRODUCTS:
            if product=='SAQUE_FGTS':self.page.locator('.fab').click()
            self.page.locator('[data-product='+product+']').click()
            self.page.locator('#offer-notice:visible').wait_for();self.defer()
            self.assertNotIn(self.page.evaluate('state.screen'),['credit','openFinance'])
            if product=='SAQUE_FGTS':self.page.locator('#android-back').click()
        self.assertEqual(calls,[])
        self.page.locator('[data-product=CREDITO_PESSOAL]').click()
        self.page.locator('#offer-notice-continue').click();self.page.locator('[data-form=preferences]').wait_for()

    def test_ca77_02_saved_refusal_is_not_pending(self):
        self.enter();self.page.locator('#offer-notice-continue').click()
        self.page.get_by_role('button',name='Salvar minhas escolhas',exact=True).click()
        self.page.get_by_role('button',name='Ir para o início',exact=True).click()
        self.assertFalse(any(self.preferences()['modalidades'].values()))
        self.page.locator('[data-product=CREDITO_PESSOAL]').click()
        self.page.get_by_role('button',name='Autorizar e continuar',exact=True).wait_for()
        self.assertFalse(self.page.locator('#offer-notice').is_visible())
        self.page.locator('#android-home').click();self.page.locator('#android-back').click()
        self.page.get_by_role('button',name='Entrar',exact=True).click();self.page.locator('.home-top').wait_for()
        self.assertFalse(self.page.locator('#offer-notice').is_visible())
        self.page.locator('.quick-actions [data-action=preferences]').click()
        self.page.locator('[data-form=preferences]').wait_for()

    def test_ca77_03_independent_accesses_and_tools(self):
        self.enter();flow=self.flow()
        open_history(self.page);self.page.keyboard.press('Escape')
        self.page.wait_for_function('document.activeElement.id==="open-history"');close_options(self.page)
        self.assertTrue(self.page.locator('#offer-notice').is_visible());self.assertEqual(self.flow(),flow)
        self.page.locator('#offer-notice-later').click()
        self.page.locator('.quick-actions [data-action=pix]').click()
        self.page.get_by_role('button',name='Continuar',exact=True).click()
        self.page.get_by_role('button',name='Sim, confirmar destinatário',exact=True).click()
        self.page.locator('[data-payment=SALDO]').wait_for()
        self.assertEqual(self.page.locator('[data-payment=CREDITO],[data-payment=CARTAO]').count(),0)
        self.page.locator('[data-payment=SALDO]').click();self.page.locator('[data-action=pay-balance]').wait_for()
        self.page.evaluate('go("home",false)');self.page.locator('.debt-banner').click()
        self.page.get_by_role('button',name='Autorizar e continuar',exact=True).wait_for()
        self.page.locator('#android-multi').click();self.page.locator('[data-form=sicoob]').wait_for()
        self.assertFalse(self.page.locator('#offer-notice').is_visible())

    def test_ca7677_04_late_context_and_failure_retry(self):
        self.enter();pending=[]
        self.page.evaluate('''()=>{window.heldPreference=false;window.finishedPreference=false;
          const original=openPreferences;openPreferences=async function(){try{return await original();}finally{window.finishedPreference=true;}};}''')
        def delay(route):
            pending.append((route,route.fetch()))
            self.page.evaluate('window.heldPreference=true')
        self.page.route('**/api/v1/consentimentos/ofertas/*',delay)
        self.page.locator('#offer-notice-continue').click()
        self.page.wait_for_function('window.heldPreference')
        self.page.locator('#android-home').click()
        self.assertTrue(pending)
        for route,response in pending:route.fulfill(response=response)
        self.page.unroute('**/api/v1/consentimentos/ofertas/*')
        self.page.wait_for_function('window.finishedPreference')
        self.assertEqual(self.page.evaluate('state.screen'),'desktop');self.assertFalse(self.page.locator('#offer-notice').is_visible())
        self.page.evaluate('go("home",false);showOfferNotice()')
        self.page.route('**/api/v1/consentimentos/ofertas/*',lambda r:r.fulfill(status=503,content_type='application/json',body=json.dumps({'erro':{'mensagem':'Falha de teste'}})))
        self.page.locator('#offer-notice-continue').click()
        self.page.wait_for_function('document.querySelector("#phone-toast").textContent==="Falha de teste" && !document.querySelector("#offer-notice").hidden')
        self.page.unroute('**/api/v1/consentimentos/ofertas/*')
        self.page.locator('#offer-notice-continue').click();self.page.locator('[data-form=preferences]').wait_for()
        self.page.route('**/api/v1/consentimentos/ofertas/*',lambda r:r.fulfill(status=409,content_type='application/json',body=json.dumps({'erro':{'mensagem':'Conflito de teste'}})))
        self.page.get_by_role('button',name='Salvar minhas escolhas',exact=True).click()
        self.page.wait_for_function('document.querySelector("#phone-toast").textContent==="Conflito de teste"')
        self.assertEqual(self.page.evaluate('state.screen'),'preferences');self.assertTrue(self.page.evaluate('state.preferencesPending'))
        self.page.unroute('**/api/v1/consentimentos/ofertas/*')
        self.page.evaluate('go("home",false);showOfferNotice()');self.page.locator('#android-multi').click()
        self.assertFalse(self.page.locator('#offer-notice').is_visible())
        self.page.evaluate('go("home",false);showOfferNotice()')
        self.page.evaluate('state.account="ACC-02";state.preferences=null;state.preferencesPending=null;go("login",false)')
        self.enter();self.assertTrue(self.page.evaluate('state.preferencesPending'))
        self.page.evaluate('tool("reset")');self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('state.screen==="login" && !state.busy');self.assertFalse(self.page.locator('#offer-notice').is_visible())

    def test_ca7677_05_responsive_keyboard_fonts_proxy(self):
        self.enter()
        for w,h in [(1920,1080),(1366,768),(1024,768),(768,1024),(390,844),(390,550)]:
            self.page.set_viewport_size(dict(width=w,height=h))
            modal=self.page.locator('#offer-notice section').bounding_box();phone=self.page.locator('#phone').bounding_box()
            self.assertGreaterEqual(modal['x'],phone['x']);self.assertLessEqual(modal['x']+modal['width'],phone['x']+phone['width'])
            self.assertLessEqual(modal['y']+modal['height'],phone['y']+phone['height']-44)
            self.assertEqual(self.page.locator('#offer-notice-message').evaluate('e=>getComputedStyle(e).fontSize'),'12px')
            self.page.locator('#offer-notice-later').focus();self.page.keyboard.press('Tab')
            self.assertEqual(self.page.evaluate('document.activeElement.id'),'offer-notice-close')
            self.page.keyboard.press('Shift+Tab');self.assertEqual(self.page.evaluate('document.activeElement.id'),'offer-notice-later')
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),w+1)
            if w in [1920,390]:self.page.screenshot(path=f'artifacts/browser/chg27-popup-{w}x{h}.png',full_page=True)
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy);response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.rules!==null');self.enter()
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.assertEqual(self.app.openapi()['openapi'],'3.0.3');self.assertEqual(len(self.app.openapi()['paths']),60)
