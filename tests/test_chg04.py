"""CHG-04: etapas observadas, identidade da interação e cadência independente do HTTP."""
import json
import unittest

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options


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
            if width>=1366:
                left=self.page.locator('.simulator').bounding_box();middle=self.page.locator('#flow').bounding_box();right=self.page.locator('.xray').bounding_box()
                self.assertLess(left['x'],middle['x']);self.assertLess(middle['x'],right['x']);self.assertGreater(right['width'],middle['width'])
            if width==390:
                self.assertLess(self.page.locator('.simulator').bounding_box()['y'],self.page.locator('#flow').bounding_box()['y'])
                self.assertLess(self.page.locator('#flow').bounding_box()['y'],self.page.locator('.xray').bounding_box()['y'])
            self.page.screenshot(path=f'artifacts/browser/chg04-layout-{width}.png',full_page=True)
        self.page.locator('#android-multi').focus();self.page.keyboard.press('Tab')
        self.assertTrue(self.page.evaluate("document.activeElement.hasAttribute('data-offer')"))

    def test_chg04_ca03_ca07_local_only_and_always_visible(self):
        self.assertEqual(self.keys(),[])
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        history=self.page.evaluate('state.history.length')
        for name in ['Home — Área de Trabalho','Multitarefa — alternar banco']:
            self.page.get_by_role('button',name=name,exact=True).click()
            self.assertEqual(self.keys(),[]);self.assertTrue(self.page.locator('#flow').is_visible())
        self.assertEqual(self.page.evaluate('state.history.length'),history)
        self.assertEqual(self.page.locator('#close-flow,[data-tool=flow]').count(),0)

    def test_chg04_ca06_ca07_rules_and_trace_failure_without_invented_stages(self):
        self.page.route('**/api/v1/observabilidade/interacoes/*/chamadas',lambda route:route.fulfill(status=503,body='unavailable'))
        result=self.call('api/v1/motor/regras');self.assertEqual(result['status'],200)
        self.assertEqual(self.keys(),[])
        self.assertTrue(self.page.evaluate('flowContext.traceUnavailable'))
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),result['body'])

    def test_chg04_ca07_pipeline_then_cache_and_blocked_nodes(self):
        self.consent()
        self.page.evaluate("localFlow('Painel')")
        first=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertEqual(first['status'],200);self.keys()
        self.assertTrue(self.page.evaluate("state.events.some(c=>c.endpoint.includes('/external/open-finance/'))"))
        self.assertEqual(self.page.locator('[data-step=BRONZE],[data-step=SILVER],[data-step=GOLD],[data-step=AUDITORIA]').count(),0)
        self.page.evaluate("localFlow('Cache')")
        cached=self.call('api/v1/capacidades/painel-dividas/ACC-01?consumidor=APP_PF_BANESTES')
        self.assertEqual(cached['data']['execucao_id'],first['data']['execucao_id']);self.keys()
        self.assertFalse(self.page.evaluate("state.events.some(c=>c.endpoint.startsWith('/external/'))"))
        self.page.evaluate("localFlow('Simular')")
        denied=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-01','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12})
        self.assertEqual(denied['status'],200);self.assertFalse(denied['data']['aprovada']);self.keys()
        self.assertTrue(self.page.evaluate("state.events.some(c=>c.endpoint==='/api/v1/motor/avaliacoes'&&c.status_http===200)"))
        self.assertEqual(self.page.locator('[data-step=N2_VULNERABILIDADE]').count(),0)

    def test_chg04_ca04_ca07_external_direct_and_history_scope(self):
        self.consent('ACC-02')
        self.call('api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES')
        self.page.evaluate("localFlow('Sicoob')")
        result=self.call('external/banco-externo/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','valor_brl':24000,'prazo_meses':12},'chg04-external')
        self.assertEqual(result['status'],201);keys=self.keys();self.assertEqual(len(keys),2)
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/external/open-finance/').first.click()
        self.assertEqual(self.keys(),keys)
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),result['body']['meta']['correlation_id'])
        self.assertIn('API EXTERNA',self.page.locator('#origin').inner_text())

    def test_chg04_ca07_suitability_alert_and_prospective_block(self):
        self.consent('ACC-03')
        result=self.call('api/v1/emprestimos/simular','POST',{'conta_id':'ACC-03','modalidade':'CREDITO_PESSOAL','valor_brl':100000,'prazo_meses':12})
        self.assertEqual(result['status'],200);self.assertFalse(result['data']['aprovada']);self.keys()
        trail=result['body']['motor_decisao']['trilha_arvore']
        self.assertEqual(trail[2]['status'],'ALERTA');self.assertEqual(trail[3]['status'],'BLOQUEADO')
        self.assertEqual(self.page.locator('[data-step=N3_FIT],[data-step=PRO_FORMA]').count(),0)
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
        self.page.evaluate("window.entries=[];new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.nodeType===1&&n.matches('.flow-block'))entries.push(performance.now())}).observe(document.querySelector('#flow-blocks'),{childList:true})")
        result=self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        self.assertEqual(result['status'],200)
        self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.page.clock.run_for(119);self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.page.clock.run_for(1);self.assertEqual(self.page.locator('.flow-block').count(),2)
        self.page.clock.run_for(120);self.assertEqual(self.page.locator('.flow-block').count(),3)
        times=self.page.evaluate('entries');self.assertEqual([b-a for a,b in zip(times,times[1:])],[120,120])
        self.assertEqual(self.page.evaluate('selectedHTTP.status'),200)

    def test_chg04_ca09_cancel_queue_late_response_polling_and_history(self):
        delayed=[]
        def hold(route):delayed.append((route,route.fetch()))
        self.page.route('**/api/v1/motor/regras',hold)
        with self.page.expect_request('**/api/v1/motor/regras'):self.page.evaluate("()=>{window.oldRequest=api('api/v1/motor/regras')}")
        self.page.locator('#android-home').click();self.assertEqual(self.keys(),[])
        generation=self.page.evaluate('flowContext.id')
        delayed[0][0].fulfill(response=delayed[0][1]);response=self.page.evaluate('oldRequest')
        self.assertEqual(self.page.evaluate('flowContext.id'),generation);self.assertEqual(self.keys(),[])
        open_history(self.page);self.page.locator('#history-list button').filter(has_text='/api/v1/motor/regras').first.click()
        self.assertEqual(self.keys(),[])
        self.assertEqual(self.page.evaluate('selectedHTTP.response.meta.correlation_id'),response['body']['meta']['correlation_id'])

    def test_chg04_ca09_late_poll_cannot_restore_previous_interaction(self):
        self.call('api/v1/motor/regras');self.settled()
        delayed=[]
        def hold(route):delayed.append((route,route.fetch()))
        self.page.route('**/api/v1/observabilidade/interacoes/*/chamadas',hold)
        with self.page.expect_request('**/api/v1/observabilidade/interacoes/*/chamadas'):
            self.page.evaluate('()=>{window.oldPoll=readEvents(state.activeCorrelation)}')
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertEqual(self.keys(),[])
        generation=self.page.evaluate('flowContext.id')
        self.assertTrue(delayed)
        delayed[0][0].fulfill(response=delayed[0][1]);self.page.evaluate('oldPoll')
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.keys(),[])
        self.assertEqual(self.page.evaluate('state.activeCorrelation'),None)

    def test_chg04_ca09_ca10_fast_clicks_motion_and_focus(self):
        self.install_clock();self.page.locator('#android-home').focus()
        self.page.evaluate("document.querySelector('#android-home').click()")
        self.page.clock.run_for(119);self.page.evaluate("document.querySelector('#android-multi').click()")
        self.page.clock.run_for(240);self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'android-home')
        self.page.emulate_media(reduced_motion='reduce')
        result=self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        self.assertEqual(result['status'],200);self.assertEqual(self.page.locator('.flow-block').count(),3)
        self.assertEqual(self.page.locator('.flow-block.entering').count(),0)
        self.assertTrue(self.page.evaluate('flowPresentation.timer===null'))


if __name__=='__main__':unittest.main()
