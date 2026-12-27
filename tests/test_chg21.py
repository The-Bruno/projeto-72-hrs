"""CHG-21: remove inactive UI while preserving real banking demonstrations."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests import test_browser as helpers

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class FunctionalInterface(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown
    enter=helpers.BrowserAcceptance.enter
    select_account=helpers.BrowserAcceptance.select_account

    def settle(self):
        self.page.wait_for_function('!state.busy && flowPresentation.timer===null')

    def test_chg21_ca01_home_keeps_usable_controls_without_illustrations(self):
        self.enter()
        phone=self.page.locator('#phone')
        for name in ['Transferir','Pagar','Recarga de celular','Notificações']:
            self.assertEqual(phone.get_by_role('button',name=name,exact=True).count(),0)
        self.assertEqual(phone.get_by_text('Transações favoritas',exact=True).count(),0)
        self.assertEqual(phone.locator('.quick-actions button').count(),8)
        self.assertEqual(phone.locator('.quick-actions button span').first.inner_text(),'Pix')
        original=phone.locator('.balance strong').inner_text()
        phone.get_by_role('button',name='Ocultar ou exibir saldo').click()
        self.assertEqual(phone.locator('.balance strong').inner_text(),'R$ •••••')
        phone.get_by_role('button',name='Ocultar ou exibir saldo').click()
        self.assertEqual(phone.locator('.balance strong').inner_text(),original)
        phone.get_by_role('button',name='Pix',exact=True).click()
        self.page.wait_for_function('state.screen==="pix"')
        phone.get_by_role('button',name='Voltar',exact=True).first.click()
        phone.get_by_role('button',name='Menu',exact=True).click()
        phone.get_by_role('button',name='Voltar',exact=True).first.click()
        phone.locator('.debt-banner').click()
        self.page.wait_for_function('state.screen==="openFinance"')
        phone.get_by_role('button',name='Voltar',exact=True).first.click()
        phone.get_by_role('button',name='Sair',exact=True).click()
        self.page.get_by_role('button',name='Entrar',exact=True).wait_for()

    def test_chg21_ca02_menu_search_preferences_and_seven_loan_products(self):
        self.enter()
        self.assertEqual(self.page.locator('.quick-actions [data-product]').count(),6)
        self.page.locator('.fab').click()
        self.assertEqual(self.page.locator('.menu-body [data-product]').get_attribute('data-product'),'SAQUE_FGTS')
        self.assertEqual(self.page.locator('.menu-category,.menu-section,#menu-search').count(),0)
        self.page.locator('#android-back').click()
        self.page.locator('.quick-actions [data-action=preferences]').click()
        self.page.get_by_role('button',name='Salvar minhas escolhas').wait_for()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('[data-product=CREDITO_PESSOAL]').click()
        self.page.get_by_role('button',name='Autorizar e continuar').click()
        self.page.locator('[data-form=simulate]').wait_for()

    def test_chg21_ca03_login_account_pix_and_local_android_navigation(self):
        for name in ['BToken','Menu de acesso']:
            self.assertEqual(self.page.get_by_role('button',name=name,exact=True).count(),0)
        self.assertEqual(self.page.locator('.login-footer button').count(),2)
        self.select_account('ACC-03')
        self.assertIn('Pedro Poupador',self.page.locator('.login-details').inner_text())
        self.page.get_by_role('button',name='Alterar conta',exact=True).click()
        self.page.locator('[data-account=ACC-02]').click()
        self.page.get_by_role('button',name='Pix',exact=True).click()
        self.page.locator('#offer-notice-continue').click()
        self.page.get_by_role('button',name='Salvar minhas escolhas').wait_for()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        # Home só está pronta após a atualização assíncrona das contas.
        self.page.locator('.home-top').wait_for()
        self.settle()
        with self.app.state.store.connect() as db:
            proofs=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
        calls=[];self.page.on('request',lambda request:calls.append(request.url))
        self.page.locator('#android-home').click()
        self.page.locator('.desktop-apps').wait_for()
        self.page.locator('#android-multi').click()
        self.page.get_by_role('button',name='Contratar empréstimo externo').wait_for()
        self.page.locator('#android-multi').click()
        self.page.wait_for_function('state.screen==="home"')
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        # Polling already in flight may finish; local navigation must create no business call/evidence.
        self.assertTrue(all('/api/v1/observabilidade/' in url for url in calls),calls)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],proofs)

    def test_chg21_ca04_offers_persist_and_pix_works_without_notification_ui(self):
        self.select_account('ACC-02')
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('#offer-notice-continue').click()  # CHG-27: configurar pelo aviso inicial.
        self.page.locator('input[name=CREDITO_PESSOAL]').check()
        self.page.locator('input[name=pix]').check()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('.debt-banner').click()
        self.page.get_by_role('button',name='Autorizar e continuar').click()
        self.page.get_by_text('Contratos consolidados',exact=True).wait_for()
        self.page.get_by_role('button',name='Voltar',exact=True).first.click()
        self.settle()
        calls=[];self.page.on('request',lambda request:calls.append(request.url))
        self.page.locator('[data-offer=CREDITO_PESSOAL]').click()
        self.page.wait_for_function('selectedHTTP?.path==="/api/v1/ofertas/disparar" && selectedHTTP.status===200 && !state.busy')
        self.page.wait_for_function('document.querySelector("#phone-toast").textContent.includes("oferta autorizada")')
        self.assertIn('oferta autorizada',self.page.locator('#phone-toast').inner_text())
        with self.app.state.store.connect() as db:
            offers=db.execute("SELECT * FROM ofertas_eventos WHERE resultado='PERMITIDA'").fetchall()
            self.assertEqual(len(offers),1);self.assertIsNone(offers[0]['lida_em'])
        self.assertEqual(self.page.get_by_role('button',name='Notificações',exact=True).count(),0)
        self.page.get_by_role('button',name='Pix',exact=True).click()
        self.page.get_by_role('button',name='Continuar',exact=True).click()
        self.page.get_by_role('button',name='Sim, confirmar destinatário').click()
        self.page.locator('[data-payment=CARTAO]').wait_for()
        self.assertEqual(self.page.locator('[data-payment=CREDITO]').count(),0)  # R$50 fica abaixo do mínimo do empréstimo.
        self.page.locator('[data-payment=SALDO]').click()
        self.page.get_by_role('button',name='Confirmar Pix',exact=True).click()
        self.page.wait_for_function('state.screen==="success"')
        self.page.locator('[data-action=home]').click()
        self.page.locator('.quick-actions [data-action=preferences]').click()
        self.page.locator('input[name=CREDITO_PESSOAL]').uncheck()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('[data-offer=CREDITO_PESSOAL]').click()
        self.page.wait_for_function('selectedHTTP?.path==="/api/v1/ofertas/disparar" && selectedHTTP.status===403 && !state.busy')
        self.assertFalse(any('/api/v1/notificacoes/' in url for url in calls),calls)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ofertas_eventos WHERE resultado='PERMITIDA'").fetchone()[0],1)
            self.assertIsNone(db.execute("SELECT lida_em FROM ofertas_eventos WHERE resultado='PERMITIDA'").fetchone()[0])
            self.assertGreater(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)

    def test_chg21_ca05_readable_responsive_login_home_and_menu(self):
        self.enter()
        baseline=(ROOT/'tests/fixtures/style-pre-chg19.css').read_bytes()
        self.assertEqual(hashlib.sha256(baseline).hexdigest(),json.loads((ROOT/'tests/fixtures/assets-chg18.json').read_text())['style.css'])
        current=self.page.locator('head>style').text_content()
        font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        reference=baseline.decode('utf-8').replace('{{NUNITO_FONT}}',font)+'\n'+(ROOT/'app/static/css/cenarios.css').read_text(encoding='utf-8')
        styles='''()=>Object.fromEntries(['.login-details strong','.login-details small','.login-actions button','.login-footer button',
          '.home-top strong','.home-top small','.balance strong','.quick-actions button','.quick-actions i','.debt-banner strong',
          '.menu-row span','.search','.badge-new','.fab'].map(s=>[s,[...document.querySelectorAll(s)].map(e=>{
            const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.fontWeight,c.lineHeight,c.letterSpacing];})]))'''
        measurements=[]
        for width,height in [(1920,1080),(1920,950),(1920,900),(1366,740),(1280,720),(1024,768),(768,1024),(390,844),(360,800)]:
            self.page.set_viewport_size({'width':width,'height':height})
            for screen in ['login','home','menu']:
                self.page.evaluate('s=>go(s,false)',screen)
                self.page.evaluate('document.fonts.ready');self.page.evaluate('scrollTo(0,0)')
                actual=self.page.evaluate(styles)
                dimensions=self.page.evaluate('({width:innerWidth,height:innerHeight,scrollWidth:document.scrollingElement.scrollWidth,scrollHeight:document.scrollingElement.scrollHeight})')
                self.assertLessEqual(dimensions['scrollWidth'],width+1)
                if width>=1366 and height>=740:self.assertLessEqual(dimensions['scrollHeight'],height+1)
                self.assertEqual(self.page.locator('#phone [data-action=illustrative],#phone [data-action=notifications],#phone .favorites').count(),0)
                if screen=='home':
                    menu=self.page.locator('.fab').bounding_box()
                    pix=self.page.locator('.quick-actions [data-action=pix]').bounding_box()
                    debts=self.page.locator('.debt-banner').bounding_box()
                    self.assertLessEqual(pix['x']+pix['width'],menu['x'])
                    android=self.page.locator('.android-nav').bounding_box()
                    self.assertLessEqual(menu['y']+menu['height'],android['y'])
                    screen_box=self.page.locator('#screen').bounding_box()
                    self.assertLessEqual(screen_box['y']+screen_box['height'],menu['y'])
                try:
                    self.page.evaluate('css=>document.querySelector("head>style").textContent=css',reference)
                    self.assertEqual(actual,self.page.evaluate(styles),(width,height,screen))
                finally:self.page.evaluate('css=>document.querySelector("head>style").textContent=css',current)
                measurements.append({'viewport':[width,height],'screen':screen,'dimensions':dimensions,'typography':actual})
                if (width,height) in [(1920,950),(1366,740),(390,844)]:
                    self.page.screenshot(path=f'artifacts/browser/chg21-{screen}-{width}x{height}.png',full_page=True)
        (ROOT/'artifacts/chg21-viewports.json').write_text(json.dumps(measurements,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':unittest.main()
