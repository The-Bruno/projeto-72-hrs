"""Jornadas visuais do Pix, com APIs reais e fontes preservadas."""
import unittest
from pathlib import Path
from unittest.mock import patch
from tests import test_browser as helpers
from app.shared.errors import DomainError


class PixBrowser23(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    tearDown=helpers.BrowserAcceptance.tearDown
    stop_server=helpers.BrowserAcceptance.stop_server
    select_account=helpers.BrowserAcceptance.select_account

    def ready(self):
        self.select_account('ACC-02')
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('#offer-notice-continue').click()  # CHG-27: configurar pelo aviso inicial.
        self.page.locator('form[data-form=preferences]').wait_for()
        for checkbox in self.page.locator('form[data-form=preferences] input').all():checkbox.check()
        self.page.get_by_role('button',name='Salvar minhas escolhas').click()
        self.page.get_by_role('button',name='Ir para o início').click()
        self.page.locator('.home-top').wait_for()

    def query(self,value=1000):
        self.page.get_by_role('button',name='Pix',exact=True).click()
        self.page.locator('form[data-form=pix-query] input[name=amount]').fill(str(value))
        self.page.get_by_role('button',name='Continuar',exact=True).click()
        self.page.get_by_role('button',name='Sim, confirmar destinatário').click()
        self.page.locator('[data-payment=SALDO]').wait_for()

    def authorize(self):
        self.page.get_by_role('button',name='Autorizar consulta para avaliação',exact=True).click()
        self.page.get_by_role('button',name='Autorizar e continuar',exact=True).click()
        self.page.locator('[data-payment=CARTAO]').wait_for()

    def quote(self):
        self.page.locator('[data-payment=CARTAO]').click()
        self.page.locator('form[data-form=card-simulate] select').select_option('6')
        self.page.get_by_role('button',name='Simular cartão',exact=True).click()
        self.page.locator('form[data-form=card-pay]').wait_for()

    def test_ca67_ca68_ui_three_forms_card_payment_and_parcels(self):
        self.ready();self.query()
        self.assertEqual(self.page.locator('[data-payment]').count(),1)
        self.authorize()
        self.assertEqual(self.page.locator('[data-payment]').count(),3)
        self.assertIn('Empréstimo para pagar o Pix',self.page.locator('#screen').inner_text())
        self.quote()
        self.page.locator('form[data-form=card-pay] input[name=terms]').check()
        self.page.get_by_role('button',name='Confirmar Pix no cartão',exact=True).click()
        self.page.get_by_role('button',name='Visualizar parcelas do cartão',exact=True).wait_for()
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertIn('Cartões',self.page.locator('#flow-blocks').inner_text())
        self.page.get_by_role('button',name='Visualizar parcelas do cartão',exact=True).click()
        self.page.wait_for_function("state.screen==='cardParcels'")
        self.assertEqual(self.page.locator('#screen .contract-item').count(),6)
        self.assertIn('Fatura',self.page.locator('#screen').inner_text())

    def test_ca66_ui_refuse_then_accept_and_expired_query(self):
        self.ready();self.query()
        self.page.get_by_role('button',name='Autorizar consulta para avaliação',exact=True).click()
        self.page.get_by_role('button',name='Agora não',exact=True).click()
        self.page.wait_for_function("state.screen==='payment'")
        self.assertEqual(self.page.locator('[data-payment]').count(),1)
        self.authorize()
        self.page.evaluate("state.query.expira_em='2000-01-01T00:00:00Z'")
        # A validade autoritativa vem do banco, não da data alterável no navegador.
        with self.app.state.store.transaction() as db:db.execute("UPDATE pix_consultas SET expira_em='2000-01-01T00:00:00Z'")
        self.page.evaluate('refreshPixForms()')
        self.page.wait_for_function("state.screen==='pix'")
        self.assertEqual(self.page.locator('[data-payment]').count(),0)

    def test_ca68_ui_pending_survives_browser_reload(self):
        self.ready();self.query();self.authorize();self.quote()
        original=self.app.state.transport.chamar
        async def lost(ctx,method,path,*args,**kwargs):
            result=await original(ctx,method,path,*args,**kwargs)
            if path=='/api/v1/operacoes/pix/efetivar':raise DomainError(503,'RESULTADO_A_CONFIRMAR','Resposta perdida.')
            return result
        with patch.object(self.app.state.transport,'chamar',lost):
            self.page.locator('form[data-form=card-pay] input[name=terms]').check()
            self.page.get_by_role('button',name='Confirmar Pix no cartão',exact=True).click()
            self.page.get_by_role('button',name='Verificar conclusão',exact=True).wait_for()
        self.page.reload();self.page.wait_for_function('state.accounts.length===3&&state.rules!==null')
        self.select_account('ACC-02')
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.locator('.home-top').wait_for()
        self.page.get_by_role('button',name='Pix',exact=True).wait_for()
        self.page.get_by_role('button',name='Pix',exact=True).click()
        self.page.get_by_role('button',name='Verificar conclusão',exact=True).click()
        self.page.get_by_role('button',name='Visualizar parcelas do cartão',exact=True).wait_for()
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_transacoes').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM cartoes_operacoes_pix').fetchone()[0],1)

    def test_ca68_responsive_fonts_and_new_screens(self):
        self.ready();self.query();self.authorize();self.quote()
        for width,height in ((1920,1080),(1600,900),(1366,768),(1280,800),(1024,768),(768,1024),(390,844)):
            with self.subTest(viewport=(width,height)):
                self.page.set_viewport_size({'width':width,'height':height})
                self.page.wait_for_timeout(60)
                geometry=self.page.evaluate('''()=>({overflow:document.documentElement.scrollWidth>innerWidth+1,
                    font:getComputedStyle(document.querySelector('.phone-body')).fontSize,
                    heading:getComputedStyle(document.querySelector('.phone-heading h2')).fontSize})''')
                self.assertFalse(geometry['overflow'],geometry)
                self.assertEqual(geometry['font'],'16px')
                self.assertEqual(geometry['heading'],'15px')
        self.page.set_viewport_size({'width':1920,'height':1080})
        self.page.screenshot(path='artifacts/browser/chg23-card-quote-1920.png',full_page=True)

    def test_browser_network_loss_before_and_after_payment(self):
        self.ready()
        for index,stage in enumerate(('before','after'),1):
            if index>1:
                self.page.get_by_role('button',name='Voltar ao início',exact=True).click()
                self.page.locator('.home-top').wait_for()
            self.query()
            if self.page.locator('[data-action=pix-authorize]').count():self.authorize()
            self.quote()
            def interrupted(route):
                if stage=='after':route.fetch()
                route.abort('failed')
            self.page.route('**/api/v1/pix/confirmar',interrupted)
            self.page.locator('form[data-form=card-pay] input[name=terms]').check()
            self.page.get_by_role('button',name='Confirmar Pix no cartão',exact=True).click()
            self.page.get_by_role('button',name='Verificar conclusão',exact=True).wait_for()
            self.page.unroute('**/api/v1/pix/confirmar',interrupted)
            with self.app.state.store.connect() as db:
                expected=index-1 if stage=='before' else index
                self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_transacoes').fetchone()[0],expected)
            self.page.get_by_role('button',name='Verificar conclusão',exact=True).click()
            self.page.get_by_role('button',name='Visualizar parcelas do cartão',exact=True).wait_for()
            with self.app.state.store.connect() as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_transacoes').fetchone()[0],index)


if __name__=='__main__':unittest.main()
