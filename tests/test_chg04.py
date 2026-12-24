"""CHG-04: etapas observadas, identidade da interação e cadência independente do HTTP."""
import json
import unittest

from tests import test_browser as helpers


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class ContextualFlowBrowser(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None,key=None):
        return self.page.evaluate('async ([p,m,b,k])=>await api(p,m,b,k)',[path,method,body,key])

    def settled(self):
        self.page.wait_for_function("flowPresentation.order.length===document.querySelectorAll('#flow-blocks .flow-block').length && flowPresentation.timer===null")

    def keys(self):
        self.settled()
        return self.page.locator('#flow-blocks .flow-block').evaluate_all('(els)=>els.map(e=>e.dataset.step)')

    def consent(self,account='ACC-01'):
        self.page.evaluate('(a)=>state.account=a',account)
        self.call(f'api/v1/consentimentos/open-finance/{account}','POST',{'autorizar':True,'versao_esperada':0})

    def test_chg04_ca01_ca02_ca05_panel_order_and_responsive(self):
        for width,height in [(1920,1080),(1585,992),(1440,900),(1280,720),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.evaluate('document.fonts.ready');self.settled()
            order=self.page.locator('.workspace > section, .workspace > aside').evaluate_all('(els)=>els.map(e=>e.className)')
            self.assertEqual(order,['simulator','flow','xray'])
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),width+1)
            if width>1320:
                left=self.page.locator('.simulator').bounding_box();middle=self.page.locator('#flow').bounding_box();right=self.page.locator('.xray').bounding_box()
                self.assertLess(left['x'],middle['x']);self.assertLess(middle['x'],right['x']);self.assertGreater(right['width'],middle['width'])
            if width==390:
                self.assertLess(self.page.locator('.simulator').bounding_box()['y'],self.page.locator('#flow').bounding_box()['y'])
                self.assertLess(self.page.locator('#flow').bounding_box()['y'],self.page.locator('.xray').bounding_box()['y'])
            self.page.screenshot(path=f'artifacts/browser/chg04-layout-{width}.png',full_page=True)
        self.page.locator('#android-multi').focus();self.page.keyboard.press('Tab')
        self.assertTrue(self.page.evaluate("document.activeElement.hasAttribute('data-offer')"))

    def test_chg04_ca03_ca07_local_only_and_hide(self):
        before=self.page.evaluate('state.history.length')
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        self.assertNotIn('API',self.page.locator('#flow-blocks').inner_text())
        self.assertNotIn('Não aplicável',self.page.locator('#flow-blocks').inner_text())
        self.page.set_viewport_size({'width':1585,'height':992})
        old_width=self.page.locator('.xray').bounding_box()['width']
        self.page.locator('#close-flow').click()
        self.assertFalse(self.page.locator('#flow').is_visible())
        self.assertGreater(self.page.locator('.xray').bounding_box()['width'],old_width+300)
        self.page.evaluate("readEvents('10000000-0000-4000-8000-000000000001')")
        self.assertFalse(self.page.locator('#flow').is_visible())
        self.page.get_by_role('button',name='Multitarefa — alternar banco',exact=True).click()
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        self.assertTrue(self.page.locator('#flow').is_visible())
        self.assertEqual(self.page.evaluate('state.history.length'),before)

    def test_chg04_ca06_ca07_rules_and_trace_failure_without_invented_stages(self):
        self.page.route('**/api/v1/observabilidade/eventos?*',lambda route:route.fulfill(status=503,body='unavailable'))
        result=self.call('api/v1/motor/regras')
        self.assertEqual(result['status'],200)
        self.assertEqual(self.keys(),['APP','API:INTERNA','AUDITORIA'])
        self.assertIn('Rastro indisponível',self.page.locator('#flow-correlation').inner_text())
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),result['body'])
        self.assertEqual(self.page_errors,[])
        self.consent()
        panel=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertEqual(panel['status'],200)
        keys=self.keys()
        self.assertIn('API:EXTERNA_OPEN_FINANCE',keys);self.assertIn('API:EXTERNA_SCR',keys)
        for key in ['BRONZE','SILVER','GOLD']:self.assertNotIn(key,keys)

    def test_chg04_ca07_pipeline_then_cache_and_blocked_nodes(self):
        self.consent()
        first=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertEqual(first['status'],200)
        keys=self.keys()
        for key in ['API:EXTERNA_OPEN_FINANCE','API:EXTERNA_SCR','BRONZE','SILVER','GOLD','AUDITORIA']:self.assertIn(key,keys)
        self.assertEqual([key for key in keys if key in {'BRONZE','SILVER','GOLD'}],['BRONZE','SILVER','GOLD'])
        cached=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertTrue(cached['body']['arquitetura_dados']['aplicavel'])
        self.assertEqual(self.keys(),['APP','API:INTERNA','AUDITORIA'])
        denied=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-01','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12})
        self.assertEqual(denied['status'],403)
        keys=self.keys()
        self.assertIn('N1_GOVERNANCA',keys);self.assertIn('N2_VULNERABILIDADE',keys)
        for key in ['N3_FIT','PRO_FORMA','BRONZE','SILVER','GOLD']:self.assertNotIn(key,keys)
        self.assertEqual(self.page.locator('[data-step=N2_VULNERABILIDADE]').get_attribute('data-status'),'BLOQUEADO')
        self.assertEqual(self.page.locator('[data-status=NAO_AVALIADO], [data-status=NAO_APLICAVEL]').count(),0)
        self.page.screenshot(path='artifacts/browser/chg04-denied.png',full_page=True)

    def test_chg04_ca04_ca07_external_direct_and_history_scope(self):
        self.consent('ACC-02')
        self.call('api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES')
        result=self.call('external/banco-externo/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','valor_brl':24000,'prazo_meses':12},'chg04-external')
        self.assertEqual(result['status'],201)
        self.assertEqual(self.keys(),['APP','API:EXTERNA_BANCO_SICOOB','AUDITORIA'])
        self.page.locator('.history summary').click()
        self.page.locator('#history-list button').filter(has_text='/external/open-finance/').first.click()
        self.assertEqual(self.keys(),['APP','API:EXTERNA_OPEN_FINANCE','AUDITORIA'])
        self.assertEqual(self.page.locator('#flow-context-title').inner_text(),'Chamada do histórico')
        self.assertIn('API EXTERNA',self.page.locator('#origin').inner_text())

    def test_chg04_ca07_suitability_alert_and_prospective_block(self):
        self.consent('ACC-03')
        result=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-03','modalidade':'CREDITO_PESSOAL','valor_brl':100000,'prazo_meses':12})
        self.assertEqual(result['status'],422)
        nodes=[key for key in self.keys() if key.startswith('N') or key=='PRO_FORMA']
        self.assertEqual(nodes,['N1_GOVERNANCA','N2_VULNERABILIDADE','N3_FIT','PRO_FORMA'])
        self.assertEqual(self.page.locator('[data-step=N3_FIT]').get_attribute('data-status'),'ALERTA')
        self.assertEqual(self.page.locator('[data-step=PRO_FORMA]').get_attribute('data-status'),'BLOQUEADO')
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),result['body'])

    def install_clock(self):
        self.page.clock.install(time='2026-12-24T12:00:00Z')
        self.page.clock.pause_at('2026-12-24T12:00:01Z')
        self.page.emulate_media(reduced_motion='reduce')
        self.page.reload()
        self.page.wait_for_function('state.rules!==null',polling=20)
        self.page.emulate_media(reduced_motion='no-preference')

    def test_chg04_ca08_cadence_without_holding_business_result(self):
        self.install_clock()
        self.page.evaluate("window.entries=[];window.flowObserver=new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.nodeType===1&&n.matches('.flow-block'))entries.push({title:n.querySelector('.flow-label').textContent,time:performance.now()})});flowObserver.observe(document.querySelector('#flow-blocks'),{childList:true});document.querySelector('#android-home').click()")
        self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.assertEqual(self.page.evaluate('state.screen'),'desktop')
        self.page.clock.run_for(119);self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.page.evaluate('paintFlow();paintFlow()')
        self.page.clock.run_for(1);self.assertEqual(self.page.locator('.flow-block').count(),2)
        self.page.clock.run_for(119);self.assertEqual(self.page.locator('.flow-block').count(),2)
        self.page.clock.run_for(1);self.assertEqual(self.page.locator('.flow-block').count(),3)
        times=self.page.evaluate('entries.map(e=>e.time)')
        self.assertEqual([b-a for a,b in zip(times,times[1:])],[120,120])
        result=self.call('api/v1/motor/regras')
        self.assertEqual(result['status'],200)
        self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.assertEqual(self.page.evaluate('selectedHTTP.response.meta.correlation_id'),result['body']['meta']['correlation_id'])
        self.page.clock.run_for(240)
        self.assertEqual(self.page.locator('.flow-block').count(),3)

    def test_chg04_ca09_cancel_queue_late_response_polling_and_history(self):
        delayed=[]
        def hold(route):delayed.append((route,route.fetch()))
        self.page.route('**/api/v1/motor/regras',hold)
        with self.page.expect_request('**/api/v1/motor/regras'):
            self.page.evaluate("()=>{window.oldRequest=api('api/v1/motor/regras')}")
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        current=self.page.evaluate('flowContext.id')
        self.assertTrue(delayed)
        delayed[0][0].fulfill(response=delayed[0][1])
        response=self.page.evaluate('oldRequest')
        self.assertEqual(self.page.evaluate('flowContext.id'),current)
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        self.assertEqual(self.page.evaluate('state.flowMode'),'LOCAL')
        self.page.unroute('**/api/v1/motor/regras')
        self.page.locator('.history summary').click()
        self.page.locator('#history-list button').filter(has_text='/api/v1/motor/regras').first.click()
        self.assertEqual(self.keys(),['APP','API:INTERNA','AUDITORIA'])
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),response['body']['meta']['correlation_id'])
        self.page.locator('[data-step="API:INTERNA"]').evaluate('(e)=>e.identityMarker=42')
        for _ in range(3):self.page.evaluate('readEvents(state.activeCorrelation)')
        self.assertEqual(self.page.locator('[data-step="API:INTERNA"]').evaluate('(e)=>e.identityMarker'),42)
        self.assertEqual(self.keys(),['APP','API:INTERNA','AUDITORIA'])

    def test_chg04_ca09_late_poll_cannot_restore_previous_interaction(self):
        self.call('api/v1/motor/regras');self.settled()
        delayed=[]
        def hold(route):delayed.append((route,route.fetch()))
        self.page.route('**/api/v1/observabilidade/eventos?*',hold)
        with self.page.expect_request('**/api/v1/observabilidade/eventos?*'):
            self.page.evaluate('()=>{window.oldPoll=readEvents(state.activeCorrelation)}')
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        generation=self.page.evaluate('flowContext.id')
        self.assertTrue(delayed)
        delayed[0][0].fulfill(response=delayed[0][1]);self.page.evaluate('oldPoll')
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.keys(),['APP','LOCAL','INTERFACE'])
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),None)

    def test_chg04_ca09_ca10_fast_clicks_motion_and_focus(self):
        self.install_clock()
        self.page.locator('#android-home').focus()
        self.page.evaluate("document.querySelector('#android-home').click()")
        self.page.clock.run_for(119)
        self.page.evaluate("document.querySelector('#android-multi').click()")
        self.page.clock.run_for(240)
        self.assertEqual(self.page.locator('.flow-block').count(),3)
        self.assertIn('Banco Sicoob',self.page.locator('#flow-blocks').inner_text())
        self.assertNotIn('Área de Trabalho',self.page.locator('#flow-blocks').inner_text())
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'android-home')
        self.page.emulate_media(reduced_motion='reduce')
        self.page.evaluate("document.querySelector('#android-home').click()")
        self.assertEqual(self.page.locator('.flow-block').count(),3)
        self.assertEqual(self.page.locator('.flow-block.entering').count(),0)
        self.assertTrue(self.page.evaluate('flowPresentation.timer===null'))
        self.page.emulate_media(reduced_motion='no-preference')
        self.page.evaluate("document.querySelector('#android-multi').click();setFlow(false)")
        self.page.clock.run_for(2000)
        self.assertFalse(self.page.locator('#flow').is_visible())
        self.assertEqual(self.page.locator('.flow-block').count(),1)


if __name__=='__main__':unittest.main()
