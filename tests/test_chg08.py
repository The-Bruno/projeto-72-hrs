"""CHG-08: menu Ferramentas conforme referência, com as ações existentes."""
import unittest

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

OPTIONS=['Histórico da sessão','Camada Semântica','Regras do Motor','Auditoria 5 Anos',
         'Fluxogramas por cenário','OpenAPI /docs','Resetar Demo']  # CHG-09 removes the visibility option.
ICONS=['icon-clock','icon-layers','icon-rules','icon-shield','icon-network','icon-code-file','icon-reset']


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class ToolsMenuBrowser(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def open_menu(self):
        if not self.page.locator('.tools').get_attribute('open') == '':
            self.page.locator('.tools summary').click()

    def test_chg08_ca01_menu_order_icons_and_divider(self):
        self.open_menu()
        rows=self.page.locator('.tools nav > *')
        self.assertEqual(rows.locator(':scope > span').all_text_contents(),OPTIONS)
        self.assertEqual(rows.locator(':scope > svg:first-child use').evaluate_all('(els)=>els.map(e=>e.getAttribute("href").slice(1))'),ICONS)
        self.assertTrue(all(svg.get_attribute('aria-hidden')=='true' for svg in rows.locator('svg').all()))
        self.assertEqual(self.page.locator('.tools nav [data-tool=reset]').evaluate('(e)=>getComputedStyle(e).borderTopWidth'),'1px')
        self.assertEqual(self.page.locator('.tools nav').evaluate('(e)=>getComputedStyle(e).backgroundColor'),'rgb(255, 255, 255)')
        self.assertGreaterEqual(float(self.page.locator('.tools nav').evaluate('(e)=>parseFloat(getComputedStyle(e).borderTopLeftRadius)')),12)
        self.page.screenshot(path='artifacts/browser/chg08-menu-1440.png',full_page=True)

    def test_chg08_ca02_existing_actions_and_reset_confirmation(self):
        for option,title in [('Camada Semântica','Camada Semântica'),('Regras do Motor','Regras do Motor'),('Auditoria 5 Anos','Auditoria • 5 anos')]:
            self.open_menu()
            self.page.get_by_role('button',name=option,exact=True).click()
            self.page.wait_for_function("document.querySelector('#tool-dialog').open && document.querySelector('#dialog-content').textContent!=='Carregando…'")
            self.assertEqual(self.page.locator('#dialog-title').inner_text(),title)
            self.assertIsNone(self.page.locator('.tools').get_attribute('open'))
            self.page.locator('#close-dialog').click()
        self.assertEqual(self.page.locator('#close-flow, [data-tool=flow]').count(),0)
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.open_menu()
        link=self.page.get_by_role('link',name='OpenAPI /docs',exact=True)
        self.assertEqual(link.get_attribute('href'),'docs')
        self.assertEqual(link.get_attribute('target'),'_blank')
        self.assertIn('noopener',link.get_attribute('rel'))
        self.page.context.route('**/docs',lambda route:route.fulfill(body='<title>Documentacao de teste</title>',content_type='text/html'))
        with self.page.expect_popup() as popup:
            link.click()
        documentation=popup.value
        documentation.wait_for_url(self.url+'/docs')
        documentation.close()
        original=self.page.evaluate('state.session')
        self.page.get_by_role('button',name='Resetar Demo',exact=True).click()
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).wait_for()
        self.assertEqual(self.page.evaluate('state.session'),original)
        self.page.locator('#close-dialog').click()

    def test_chg08_ca03_viewports_and_keyboard_reachability(self):
        for width,height in [(1280,640),(1536,730),(1920,1080),(390,844),(390,320)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.evaluate('window.scrollTo(0,0)')
            before=self.page.locator('.workspace').bounding_box()
            if self.page.locator('.tools').get_attribute('open') is not None:
                self.page.locator('.tools summary').click()
            self.page.locator('.tools summary').focus()
            self.page.keyboard.press('Enter')
            menu=self.page.locator('.tools nav').bounding_box()
            self.assertGreaterEqual(menu['x'],0)
            self.assertGreaterEqual(menu['y'],0)
            self.assertLessEqual(menu['x']+menu['width'],width+1)
            self.assertLessEqual(menu['y']+menu['height'],height+1)
            for row in self.page.locator('.tools nav > *').all():
                self.page.keyboard.press('Tab')
                self.assertTrue(row.evaluate('(e)=>document.activeElement===e'))
                row.scroll_into_view_if_needed()
                box=row.bounding_box()
                self.assertGreaterEqual(box['height'],44)
                self.assertGreaterEqual(box['y'],menu['y']-1)
                self.assertLessEqual(box['y']+box['height'],menu['y']+menu['height']+1)
            self.assertEqual(self.page.locator('.workspace').bounding_box(),before)
            self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),width+1)
            # CHG-10 allows vertical page scrolling to restore the original type sizes.
            self.page.screenshot(path=f'artifacts/browser/chg08-menu-{width}x{height}.png',full_page=True)

    def test_chg08_ca04_proxy_menu_is_inline_and_opening_has_no_http(self):
        def proxy(route):
            response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/'))
            route.fulfill(response=response)
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.set_viewport_size({'width':1280,'height':640})
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.accounts.length===3 && state.rules!==null && flowPresentation.timer===null')
        self.page.evaluate('document.fonts.ready')
        requests=[]
        self.page.on('request',lambda request:requests.append(request.url))
        self.open_menu()
        self.assertEqual(self.page.locator('.tools nav > *').count(),7)
        self.assertEqual(self.page.locator('.tools nav svg use[href^="#"]').count(),8)
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet]').count(),0)
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(requests,[])
        self.assertEqual(self.page.evaluate('state.history.length'),0)
        self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),1281)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)


if __name__=='__main__':unittest.main()
