"""Aceitação visual/funcional com servidor FastAPI real e Chromium."""
import importlib.util
import tempfile
import threading
import time
import unittest
from pathlib import Path
import socket

AVAILABLE=all(importlib.util.find_spec(n) for n in ['fastapi','httpx','uvicorn','playwright'])


@unittest.skipUnless(AVAILABLE,'Dependências do servidor/browser ausentes: aceitação visual integrada pendente')
class BrowserAcceptance(unittest.TestCase):
    def setUp(self):
        import uvicorn
        from app.main import create_app
        from playwright.sync_api import sync_playwright
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.app=create_app(str(Path(self.temp.name)/'ui.db'))
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        self.url=f'http://127.0.0.1:{port}'
        self.server=uvicorn.Server(uvicorn.Config(self.app,host='127.0.0.1',port=port,log_level='error'))
        self.thread=threading.Thread(target=self.server.run,daemon=True);self.thread.start()
        self.addCleanup(self.stop_server)
        for _ in range(100):
            if self.server.started:break
            time.sleep(.05)
        self.playwright=sync_playwright().start();self.addCleanup(self.playwright.stop)
        self.browser=self.playwright.chromium.launch();self.addCleanup(self.browser.close)
        self.page=self.browser.new_page(viewport={'width':1440,'height':1000})
        self.page.set_default_timeout(10000)
        self.page_errors=[];self.page.on('pageerror',lambda error:self.page_errors.append(str(error)))
        self.page.goto(self.url);self.page.get_by_role('button',name='Trocar',exact=True).wait_for()
        self.page.wait_for_function('state.accounts.length === 3')
        self.page.wait_for_function('state.rules !== null')
        self.page.locator('#flow-blocks').get_by_text('Login Banestes',exact=True).wait_for()

    def stop_server(self):
        self.server.should_exit=True;self.thread.join(5)

    def tearDown(self):
        directory=Path('artifacts/browser');directory.mkdir(parents=True,exist_ok=True)
        self.page.screenshot(path=str(directory/(self._testMethodName+'.png')),full_page=True)
        self.assertEqual(self.page_errors,[])

    def enter(self):
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.get_by_role('button',name='Salvar minhas escolhas').wait_for()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('.home-top').wait_for()

    def test_ca01_ca02_android_login_desktop_switch(self):
        self.assertTrue(self.page.get_by_text('Olá, Carlos Devedor',exact=True).is_visible())
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertEqual(self.page.locator('.desktop-apps button').count(),2)
        self.assertEqual(self.page.locator('.desktop-screen .account-option').count(),0)
        self.page.get_by_role('button',name='Multitarefa — alternar banco',exact=True).click()
        self.assertTrue(self.page.get_by_role('button',name='Contratar empréstimo externo').is_visible())

    def test_ca03_ca04_ca05_ca06_ui_preferences_home_menu(self):
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.get_by_role('button',name='Salvar minhas escolhas').wait_for()
        checkboxes=self.page.locator('.phone-body input[type=checkbox]');self.assertEqual(checkboxes.count(),8)
        self.assertTrue(all(not checkboxes.nth(i).is_checked() for i in range(8)))
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_text('Menu → Novidades → Preferências de Ofertas',exact=True).wait_for()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.assertEqual(self.page.locator('.home-top').evaluate('(e)=>getComputedStyle(e).backgroundColor'),'rgb(0, 82, 224)')
        self.page.locator('.fab').click();self.page.get_by_role('button',name='Empréstimos',exact=True).click()
        self.assertEqual(self.page.locator('.loan-list .menu-row').count(),8)
        self.assertEqual(self.page.locator('.phone-heading').evaluate('(e)=>getComputedStyle(e).backgroundColor'),'rgb(255, 255, 255)')

    def test_ca07_ca08_ui_pix_identification(self):
        self.enter();self.page.get_by_role('button',name='Pix',exact=True).click()
        self.page.get_by_role('button',name='Continuar',exact=True).click()
        self.page.get_by_text('É para esta pessoa?',exact=True).wait_for()
        self.assertEqual(self.page.locator('[data-payment]').count(),0)
        self.page.get_by_role('button',name='Sim, confirmar destinatário').click()
        self.page.locator('[data-payment=SALDO]').wait_for();self.assertEqual(self.page.locator('[data-payment=CREDITO]').count(),0)

    def test_ca13_ca22_ca23_ui_pipeline_and_flow(self):
        self.enter();self.page.get_by_role('button',name='Painel de Dívidas',exact=False).first.click()
        self.page.get_by_role('button',name='Autorizar e continuar').click()
        self.page.get_by_text('Contratos consolidados',exact=True).wait_for()
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.page.locator('#flow-blocks').get_by_text('Camada Semântica · Gold',exact=True).wait_for()
        self.assertIn('Gold',self.page.locator('#flow-blocks').inner_text())
        self.assertIn('API INTERNA',self.page.locator('#origin').inner_text())
        self.assertIn('arquitetura_dados',self.page.locator('#response-json').inner_text())

    def test_ca24_ui_tools_reset(self):
        self.page.locator('.tools summary').click();self.page.get_by_role('button',name='Resetar Demo',exact=True).click()
        self.page.get_by_role('button',name='Confirmar reinício').click()
        self.page.wait_for_function("state.screen === 'login'")
        self.assertTrue(self.page.get_by_role('button',name='Entrar',exact=True).is_visible())

    def select_account(self,account):
        self.page.get_by_role('button',name='Trocar',exact=True).click()
        self.page.locator(f'[data-account={account}]').click()

    def open_credit(self):
        self.page.locator('.fab').click()
        loans=self.page.get_by_role('button',name='Empréstimos',exact=True)
        if loans.get_attribute('aria-expanded')!='true':loans.click()
        self.page.locator('[data-product=CREDITO_PESSOAL]').click()
        self.page.locator('[data-form=simulate]').wait_for()

    def test_ca09_ca17_ca18_ca19_ca20_ui_credit_and_external_recheck(self):
        """Dada Mariana, quando contratar nos dois apps, então refletir dívida e negar novo crédito."""
        self.select_account('ACC-02');self.enter()
        self.page.locator('[data-action=debts]').click()
        self.page.get_by_role('button',name='Autorizar e continuar').click()
        self.page.get_by_text('Contratos consolidados',exact=True).wait_for()
        self.page.wait_for_function('state.charts.length === 2 && window.Chart !== undefined')
        self.page.get_by_role('button',name='Voltar',exact=True).first.click()
        self.open_credit()
        self.page.get_by_role('button',name='Simular',exact=True).click()
        self.page.locator('input[name=terms]').check()
        self.page.get_by_role('button',name='Contratar',exact=True).click()
        self.page.get_by_role('button',name='Visualizar parcelas',exact=True).click()
        self.page.wait_for_function("state.screen === 'installments'")
        self.assertEqual(self.page.locator('.phone-body .contract-item').count(),12)
        self.page.get_by_role('button',name='Multitarefa — alternar banco',exact=True).click()
        self.page.get_by_role('button',name='Contratar empréstimo externo').click()
        self.page.wait_for_function('!!state.externalMessage')
        self.assertIn('API EXTERNA',self.page.locator('#origin').inner_text())
        self.page.get_by_role('button',name='Multitarefa — alternar banco',exact=True).click()
        self.page.wait_for_function("state.screen === 'installments' && state.account === 'ACC-02'")
        self.page.get_by_role('button',name='Voltar',exact=True).first.click()
        self.page.locator('[data-action=home]').click()
        self.open_credit()
        self.page.get_by_role('button',name='Simular',exact=True).click()
        self.page.wait_for_function("state.screen === 'denied'")
        self.assertEqual(self.page.locator('#http-status').inner_text(),'403 NEGADO')
        self.page.locator('[data-action=debts]').click()
        self.page.wait_for_function("state.screen === 'debts' && state.debts.flag_vulnerabilidade_semantica === 'ALTA'")
        self.assertEqual(self.page.evaluate('state.debts.contratos.length'),4)

    def test_ca04_ca09_ui_offer_revocation_and_external_history(self):
        """Dado opt-in, quando revogar, então bloquear nova oferta sem nova notificação."""
        self.select_account('ACC-02')
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('input[name=CREDITO_PESSOAL]').check()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('[data-action=debts]').click()
        self.page.get_by_role('button',name='Autorizar e continuar').click()
        self.page.get_by_text('Contratos consolidados',exact=True).wait_for()
        self.page.locator('[data-offer=CREDITO_PESSOAL]').click()
        self.page.wait_for_function('state.notices.length === 1')
        self.page.locator('.history summary').click()
        self.page.locator('#history-list button').filter(has_text='/external/open-finance/').first.click()
        self.page.wait_for_function("state.flowMode === 'HTTP' && state.activeCorrelation === JSON.parse(document.querySelector('#response-json').textContent).meta.correlation_id")
        self.assertIn('API EXTERNA',self.page.locator('#origin').inner_text())
        self.page.get_by_role('button',name='Voltar',exact=True).first.click()
        self.page.locator('.fab').click()
        self.page.locator('[data-action=preferences]').click()
        self.page.locator('input[name=CREDITO_PESSOAL]').uncheck()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('[data-offer=CREDITO_PESSOAL]').click()
        self.page.wait_for_function("document.querySelector('#http-status').textContent === '403 NEGADO'")
        self.assertEqual(self.page.evaluate('state.notices.length'),1)

    def test_chg01_ca01_ca02_local_flow_is_visible_without_fake_http(self):
        """Dado o login, quando navegar localmente, então mostrar fluxo sem criar requisições."""
        self.page.wait_for_function("state.flowMode === 'LOCAL'")
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.assertIn('Login Banestes',self.page.locator('#flow-blocks').inner_text())
        previous=self.page.locator('#response-json').inner_text()
        history=self.page.evaluate('state.history.length')
        with self.app.state.store.connect() as db:proofs=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
        for scene,button in [('desktop','Home — Área de Trabalho'),('sicoob','Multitarefa — alternar banco')]:
            self.page.get_by_role('button',name=button,exact=True).click()
            self.page.wait_for_function('(scene)=>state.screen === scene',arg=scene)
            self.assertTrue(self.page.locator('#flow').is_visible())
            self.page.locator('#flow-blocks').get_by_text('Interface atualizada',exact=True).wait_for()
            self.assertEqual(self.page.locator('#flow-blocks .flow-block').count(),3)
            self.assertNotIn('Não aplicável',self.page.locator('#flow-blocks').inner_text())
            self.assertEqual(self.page.locator('#response-json').inner_text(),previous)
        self.assertEqual(self.page.evaluate('state.history.length'),history)
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],proofs)

    def test_chg01_ca03_internal_api_flow_and_local_form_choice(self):
        """Dada uma escolha local seguida de API interna, então distinguir seus caminhos."""
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('input[name=CREDITO_PESSOAL]').check()
        self.page.locator('#flow-blocks').get_by_text('Alterar Crédito pessoal',exact=True).wait_for()
        self.assertIn('Alterar Crédito pessoal',self.page.locator('#flow-blocks').inner_text())
        self.assertIn('sem requisição HTTP',self.page.locator('#flow-correlation').inner_text())
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').wait_for()
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.assertEqual(self.page.evaluate('state.flowMode'),'HTTP')
        self.assertIn('API INTERNA',self.page.locator('#origin').inner_text())
        self.page.locator('#flow-blocks').get_by_text('Auditoria · 5 anos',exact=True).wait_for()
        self.assertIn('Auditoria',self.page.locator('#flow-blocks').inner_text())
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function("state.flowMode === 'HTTP' && document.querySelector('#endpoint-path').textContent === '/api/v1/motor/regras'")
        self.assertTrue(self.page.locator('#flow').is_visible())

    def test_chg01_ca04_hide_survives_polling_next_interaction_reopens(self):
        """Dado fechamento manual, quando apenas consultar trace, então não reabrir sem interação."""
        self.page.locator('#close-flow').click()
        self.assertFalse(self.page.locator('#flow').is_visible())
        self.page.evaluate("readEvents('10000000-0000-4000-8000-000000000001')")
        self.assertFalse(self.page.locator('#flow').is_visible())
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.page.locator('#flow-blocks').get_by_text('Área de Trabalho',exact=True).wait_for()
        self.assertIn('Área de Trabalho',self.page.locator('#flow-blocks').inner_text())

    def test_visual_responsive_and_json_escaping(self):
        for width,height in [(1920,1080),(1440,900),(1280,720),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.assertTrue(self.page.locator('.phone').is_visible())
            self.assertLessEqual(self.page.locator('body').evaluate('(e)=>e.scrollWidth'),width+1)
        self.page.evaluate("document.querySelector('#response-json').innerHTML=highlight({teste:'<img src=x onerror=alert(1)>'})")
        self.assertEqual(self.page.locator('#response-json img').count(),0)


if __name__=='__main__':unittest.main()
