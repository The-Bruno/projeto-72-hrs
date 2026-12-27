"""CHG-10: restore the approved pre-resize sizes, keeping the current flow behavior."""
import hashlib
import json
import re
import unittest
from pathlib import Path

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class RestoredReadability(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def measurements(self):
        self.page.evaluate("Promise.all(document.getAnimations().filter(a=>a.effect?.target?.closest?.('#flow-blocks')).map(a=>a.finished.catch(()=>{})))")
        return self.page.evaluate('''() => {
          const selectors=['.simulator','#flow','.xray','#phone','.simulator .panel-heading','.flow-title .panel-heading',
            '.xray-heading .panel-heading','.endpoint-doc','.json-card header>strong','.json-card header>strong span',
            '.flow-label','.flow-block small','.offer-controls p','.login-card','.login-actions'];
          return Object.fromEntries(selectors.map(s=>{const e=document.querySelector(s),c=getComputedStyle(e),r=e.getBoundingClientRect();
            return [s,{font:c.fontSize,line:c.lineHeight,padding:c.padding,margin:c.margin,display:c.display,
              direction:c.flexDirection,box:[r.x,r.y,r.width,r.height]}]}));
        }''')

    def test_chg10_ca01_typography_equal_independent_legacy_reference(self):
        legacy=(ROOT/'tests/fixtures/style-pre-chg07.css').read_bytes()
        self.assertEqual(hashlib.sha256(legacy).hexdigest(),'4eb14c01407c8640433cb377068eaf1db04aebd1dda1e6efc8f25d509f94770b')
        current=self.page.locator('head>style').text_content()
        font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        reference=legacy.decode('utf-8').replace('{{NUNITO_FONT}}',font)
        self.page.evaluate("api('api/v1/motor/regras')")
        self.page.wait_for_function('flowPresentation.timer===null')
        measurements=[]
        for width,height in [(1920,1080),(1585,992),(1440,900),(1280,720),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.evaluate('document.fonts.ready')
            self.page.evaluate('window.scrollTo(0,0)')
            actual=self.measurements()
            self.page.screenshot(path=f'artifacts/browser/chg10-restored-{width}x{height}.png',full_page=True)
            try:
                self.page.evaluate("css=>{document.querySelector('head>style').textContent=css;document.querySelector('.workspace').classList.add('with-flow')}",reference)
                self.page.evaluate('document.fonts.ready')
                self.page.evaluate('window.scrollTo(0,0)')
                expected=self.measurements()
                # CHG-18 supersedes geometry, not the readable font sizes restored here.
                for selector in actual:
                    for property in ['font','line']:
                        self.assertEqual(actual[selector][property],expected[selector][property],f'{width}x{height}: {selector} {property}')
            finally:
                self.page.evaluate("css=>{document.querySelector('head>style').textContent=css;document.querySelector('.workspace').classList.remove('with-flow')}",current)
                self.page.evaluate('document.fonts.ready')
            measurements.append({'viewport':[width,height],'measured':actual})
        (ROOT/'artifacts/chg10-restored-measurements.json').write_text(json.dumps(measurements,indent=2),encoding='utf-8')

    def test_chg10_ca02_flow_and_menu_and_non_css_assets_preserved(self):
        hashes=json.loads((ROOT/'tests/fixtures/assets-chg09.json').read_text(encoding='utf-8'))
        # CHG-11 explicitly changes decision handling/status text in JS; HTML and CSS remain unchanged.
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg11.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg12.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg13.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg14.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg15.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg16.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg19.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg20.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg21.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg23.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg24.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg25.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg26.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg27.json').read_text(encoding='utf-8')))
        hashes.update(json.loads((ROOT/'tests/fixtures/assets-chg28.json').read_text(encoding='utf-8')))
        for name,path in [('app.js','app/static/js/app.js'),('index.html','app/templates/index.html')]:
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),hashes[name])
        self.page.locator('#android-home').click()
        self.page.wait_for_function('flowPresentation.timer===null')
        generation=self.page.evaluate('flowContext.id')
        labels=self.page.locator('.flow-label').all_text_contents()
        self.page.locator('.tools summary').click()
        self.assertEqual(self.page.locator('.tools nav>*').count(),7)
        self.assertEqual(self.page.locator('#close-flow,[data-tool=flow]').count(),0)
        self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function("selectedHTTP?.path==='/api/v1/motor/regras'")
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.page.locator('.flow-label').all_text_contents(),labels)
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        self.assertTrue(self.page.locator('#flow').is_visible())

    def test_chg10_ca03_page_scroll_and_full_inspection_remain_accessible(self):
        self.page.set_viewport_size({'width':1440,'height':900})
        self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollHeight'),901)
        self.assertEqual(self.page.locator('#phone').bounding_box()['height'],624)
        self.page.locator('[data-offer=SAQUE_FGTS]').scroll_into_view_if_needed()
        self.assertNotIn(self.page.evaluate('getComputedStyle(document.body).overflowY'),['hidden','clip'])
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function("selectedHTTP?.path==='/api/v1/motor/regras'")
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),self.page.evaluate('selectedHTTP.response'))
        self.page.keyboard.press('Escape')
        self.assertEqual(self.page.evaluate('document.activeElement.getAttribute("aria-label")'),'Ampliar Response')
        self.page.set_viewport_size({'width':390,'height':844})
        open_options(self.page)
        for selector in ['.android-nav button','#open-history']:
            self.page.locator(selector).last.scroll_into_view_if_needed()
        open_history(self.page)
        self.page.locator('#history-list button').last.scroll_into_view_if_needed()
        self.page.keyboard.press('Escape')
        self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'),391)


if __name__=='__main__':unittest.main()
