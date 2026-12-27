"""CHG-19: body presence and structured real HTTP cards, over TCP/Chromium."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class ConditionalBodiesFlow(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        result=self.page.evaluate('([p,m,b])=>api(p,m,b)',[path,method,body])
        self.page.wait_for_function('flowPresentation.timer===null')
        return result

    def visible_bodies(self,request,response):
        for kind,present in [('request',request),('response',response)]:
            card=self.page.locator('#'+kind+'-card')
            self.assertEqual(card.is_visible(),present,kind)
            self.assertEqual(card.locator('[data-expand-json]').is_disabled(),not present,kind)
            if not present:self.assertEqual(card.evaluate('e=>e.getBoundingClientRect().height'),0)

    def one_line(self,kind):
        self.assertTrue(self.page.locator('#'+kind+'-json').evaluate('''e=>{
          const c=getComputedStyle(e);return Math.abs(e.clientHeight-parseFloat(c.lineHeight)-parseFloat(c.paddingTop)-parseFloat(c.paddingBottom))<=1;
        }'''))

    def test_chg19_ca01_initial_cards_hidden_after_bootstrap(self):
        self.assertIsNone(self.page.evaluate('selectedHTTP'))
        self.visible_bodies(False,False)
        self.assertEqual(self.page.locator('#endpoint-path').inner_text(),'Aguardando uma ação no app')
        self.assertFalse(self.page.locator('#open-history').is_visible())
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)
        self.page.screenshot(path='artifacts/browser/chg19-initial.png',full_page=True)

    def test_chg19_ca02_real_get_has_response_and_no_request(self):
        result=self.call('api/v1/auditoria/evidencias?limite=5')
        self.assertEqual(result['status'],200)
        self.visible_bodies(False,True)
        self.assertIn('?limite=5',self.page.locator('#endpoint-path').inner_text())
        self.assertEqual(json.loads(self.page.locator('#response-json').inner_text()),result['body'])
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),result['body'])
        self.page.keyboard.press('Escape')
        self.page.evaluate("openJSON('request')")
        self.assertFalse(self.page.locator('#inspector-dialog').is_visible())
        self.call('api/v1/consentimentos/ofertas/ACC-01')
        self.assertEqual(self.page.locator('.flow-label').last.inner_text(),'Consentimentos')
        self.assertIn('Inspecionar Consentimentos',self.page.locator('.flow-block').last.get_attribute('aria-label'))

    def test_chg19_ca03_post_and_error_json_remain_complete(self):
        for path,body,status in [
            ('api/v1/sessao/entrar',{'conta_id':'ACC-01'},200),
            ('api/v1/ofertas/disparar',{'conta_id':'ACC-01','modalidade':'CREDITO_PESSOAL'},403)]:
            result=self.call(path,'POST',body)
            self.assertEqual(result['status'],status)
            self.visible_bodies(True,True)
            for kind,value in [('Request',body),('Response',result['body'])]:
                close_options(self.page)
                self.page.get_by_role('button',name='Ampliar '+kind,exact=True).click()
                self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),value)
                self.page.keyboard.press('Escape')

    def test_chg19_ca04_wire_presence_distinguishes_empty_null_false_and_zero(self):
        # Browser-only HTTP fixtures; no new backend route or contract is created.
        for index,value in enumerate([{},[],None,'','  ',False,0]):
            path=f'api/v1/demo/body-probe?n={index}'
            raw=json.dumps(value)
            sent=[]
            def fixture(route,request,raw=raw):
                sent.append(route.request.post_data)
                route.fulfill(status=200,content_type='application/json',body=raw)
            self.page.route('**/'+path,fixture)
            request_value={} if value is None else value
            self.page.evaluate('([p,b])=>inspectAPI(p,"POST",b)',[path,request_value])
            self.visible_bodies(True,True)
            self.assertEqual(json.loads(sent[0]),request_value)
            self.assertEqual(self.page.evaluate('selectedHTTP.response'),value)
            if value not in [False,0] or value is None:
                if value in [{},[],None,'','  ']:self.one_line('response')
            close_options(self.page)
            self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
            self.assertEqual(json.loads(self.page.locator('.inspector-json').inner_text()),value)
            self.page.keyboard.press('Escape')
        self.page.route('**/api/v1/demo/no-body',lambda route:route.fulfill(status=204,body=''))
        self.page.evaluate('inspectAPI("api/v1/demo/no-body","POST",null)')
        self.visible_bodies(False,False)
        self.assertEqual(self.page.evaluate('selectedHTTP.status'),204)

    def test_chg19_ca05_reset_cancel_failure_success_and_late_response(self):
        original=self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        selected=self.page.evaluate('structuredClone(selectedHTTP)')
        self.page.evaluate("tool('reset')");self.page.keyboard.press('Escape')
        self.assertEqual(self.page.evaluate('selectedHTTP'),selected)
        self.page.route('**/api/v1/demo/reset',lambda route:route.fulfill(status=503,content_type='application/json',body=json.dumps({'erro':{'mensagem':'Reset indisponível'},'dados':{}})))
        self.page.evaluate("tool('reset')")
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('document.querySelector("#global-toast").textContent==="Reset indisponível"')
        self.assertEqual(self.page.evaluate('selectedHTTP'),selected)
        self.page.keyboard.press('Escape');self.page.unroute('**/api/v1/demo/reset')
        held=[]
        self.page.route('**/api/v1/motor/regras',lambda route:held.append(route))
        with self.page.expect_request('**/api/v1/motor/regras'):
            self.page.evaluate('()=>{window.oldInspection=inspectAPI("api/v1/motor/regras")}')
        old_session=self.page.evaluate('state.session')
        with self.app.state.store.connect() as db:
            evidence={r[0] for r in db.execute('SELECT evidencia_id FROM audit_evidencias')}
        self.page.evaluate("tool('reset')")
        self.page.get_by_role('button',name='Confirmar reinício',exact=True).click()
        self.page.wait_for_function('(old)=>state.session!==old && state.screen==="login" && selectedHTTP===null',arg=old_session)
        self.visible_bodies(False,False)
        held[0].fulfill(status=200,content_type='application/json',body=json.dumps(original['body']))
        self.page.evaluate('oldInspection')
        self.visible_bodies(False,False)
        self.assertIsNone(self.page.evaluate('selectedHTTP'))
        with self.app.state.store.connect() as db:
            self.assertTrue(evidence.issubset({r[0] for r in db.execute('SELECT evidencia_id FROM audit_evidencias')}))

    def test_chg19_ca06_history_focus_and_no_replay(self):
        post=self.call('api/v1/consentimentos/open-finance/ACC-01','POST',{'autorizar':True,'versao_esperada':0})
        self.call('api/v1/motor/regras')
        flow=self.page.locator('#flow-blocks').inner_html()
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        open_history(self.page)
        index=self.page.evaluate('historySnapshot.findIndex(h=>h.response?.meta?.correlation_id==='+json.dumps(post['body']['meta']['correlation_id'])+' && h.path==="/api/v1/consentimentos/open-finance/ACC-01")')
        self.assertGreaterEqual(index,0)
        self.page.locator(f'#history-list [data-history="{index}"]').click()
        # Esperar o evento close devolver o foco antes de testar a próxima seleção.
        self.page.wait_for_function('!document.querySelector("#history-dialog").open && document.activeElement.id==="open-history"')
        self.visible_bodies(True,True)
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),flow)
        self.assertEqual(requests,[])
        self.page.get_by_role('button',name='Ampliar Request',exact=True).focus()
        self.call('api/v1/motor/regras')
        self.visible_bodies(False,True)
        self.assertEqual(self.page.evaluate('document.activeElement.id'),'endpoint-path')

    def test_chg19_ca07_real_chain_structured_fields_alignment_and_keyboard(self):
        self.page.set_viewport_size({'width':1920,'height':950})
        self.call('api/v1/sessao/entrar','POST',{'conta_id':'ACC-01'})
        calls=self.page.evaluate('state.events')
        self.assertGreaterEqual(len(calls),3)
        self.assertEqual(self.page.locator('.flow-block').count(),len(calls))
        self.assertEqual(self.page.locator('.flow-label').all_text_contents(),
                         ['Entrada','Entrada → Operações Bancárias','Entrada → Consentimentos'])
        positions=[]
        for call in calls:
            card=self.page.locator('[data-call-id="'+call['call_id']+'"]')
            self.assertEqual(card.get_attribute('data-parent-call-id'),call['parent_call_id'] or '')
            self.assertEqual(card.locator('.flow-method').inner_text(),call['metodo'])
            self.assertEqual(card.locator('.flow-endpoint').inner_text(),call['endpoint'])
            self.assertEqual(card.locator('.flow-http-label').inner_text(),'200 OK')
            self.assertEqual(card.locator('.flow-duration').inner_text(),str(call['duracao_ms'])+' ms')
            self.assertEqual(card.locator('.flow-duration use').get_attribute('href'),'#icon-clock')
            positions.append(card.bounding_box()['x'])
        self.assertLess(max(positions)-min(positions),1)
        self.page.screenshot(path='artifacts/browser/chg19-flow-1920x950.png',full_page=True)
        for width,height in [(1366,740),(390,844)]:
            self.page.set_viewport_size({'width':width,'height':height})
            self.page.screenshot(path=f'artifacts/browser/chg19-chain-{width}x{height}.png',full_page=True)
        requests=[];self.page.on('request',lambda request:requests.append(request.url))
        get_card=next(c for c in calls if c['metodo']=='GET')
        self.page.locator('[data-call-id="'+get_card['call_id']+'"]').focus();self.page.keyboard.press('Enter')
        self.visible_bodies(False,True)
        self.assertEqual(self.page.evaluate('selectedHTTP.path'),get_card['endpoint'])
        self.assertEqual(requests,[])

    def test_chg19_ca08_pending_error_decision_and_identity_are_truthful(self):
        self.call('api/v1/motor/regras')
        # Esta fixture de apresentação não pode ser substituída por um polling real já em voo.
        self.page.evaluate('cancelFlowPolling();flowContext.id=++flowGeneration;window.probeCall=structuredClone(state.events[0]);state.events=[probeCall];probeCall.estado="INICIADO";probeCall.status_http=null;probeCall.duracao_ms=null;probeCall.response=null;paintFlow()')
        card=self.page.locator('.flow-block')
        self.assertEqual(card.locator('.flow-http-label').inner_text(),'Em andamento')
        self.assertEqual(card.locator('.flow-duration').inner_text(),'—')
        card.focus();self.page.evaluate('window.originalCard=document.querySelector(".flow-block")')
        for status,expected in [(200,'200 OK'),(201,'201 Created'),(403,'403 Forbidden'),(422,'422 Unprocessable Content'),(None,'Sem resposta HTTP')]:
            self.page.evaluate('''status=>{probeCall.estado=status===null?'FALHOU':'CONCLUIDO';probeCall.status_http=status;
              probeCall.erro_transporte=status===null?'DEPENDENCIA_INDISPONIVEL':null;probeCall.duracao_ms=status===null?null:0;
              probeCall.response=status===200?{motor_decisao:{resultado:'NEGADO'}}:null;paintFlow()}''',status)
            self.assertEqual(card.locator('.flow-http-label').inner_text(),expected)
            self.assertEqual(card.locator('.flow-duration').inner_text(),'—' if status is None else '0 ms')
            self.assertEqual(card.locator('.flow-decision').is_visible(),status==200)
            self.assertTrue(self.page.evaluate('originalCard===document.querySelector(".flow-block") && originalCard===document.activeElement'))
            # Long status names must wrap inside the card on the narrow desktop.
            self.page.set_viewport_size({'width':1366,'height':740})
            self.assertTrue(card.evaluate('''e=>{const r=e.getBoundingClientRect();return [...e.querySelectorAll('.flow-http-status,.flow-duration')].every(b=>{const c=b.getBoundingClientRect();return c.left>=r.left && c.right<=r.right;});}'''))

    def test_chg19_ca09_cadence_cancellation_and_reduced_motion(self):
        # Reuse real login calls with a controlled browser clock; business HTTP is not delayed.
        self.page.clock.install(time='2026-12-24T12:00:00Z')
        self.page.clock.pause_at('2026-12-24T12:00:01Z')
        self.page.emulate_media(reduced_motion='reduce');self.page.reload()
        self.page.wait_for_function('state.rules!==null',polling=20)
        self.page.emulate_media(reduced_motion='no-preference')
        result=self.page.evaluate('api("api/v1/sessao/entrar","POST",{conta_id:"ACC-01"})')
        self.assertEqual(result['status'],200)
        self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.page.clock.run_for(119);self.assertEqual(self.page.locator('.flow-block').count(),1)
        self.page.clock.run_for(1);self.assertEqual(self.page.locator('.flow-block').count(),2)
        self.page.clock.run_for(120);self.assertEqual(self.page.locator('.flow-block').count(),3)
        self.page.evaluate("localFlow('Nova interação local')")
        self.page.clock.run_for(1000);self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.page.emulate_media(reduced_motion='reduce')
        self.page.evaluate('api("api/v1/sessao/entrar","POST",{conta_id:"ACC-01"})')
        self.assertEqual(self.page.locator('.flow-block').count(),self.page.evaluate('state.events.length'))
        self.assertEqual(self.page.locator('.flow-block.entering').count(),0)

    def test_chg19_ca10_fonts_responsive_long_endpoints_and_safe_text(self):
        baseline=(ROOT/'tests/fixtures/style-pre-chg19.css').read_bytes()
        expected=json.loads((ROOT/'tests/fixtures/assets-chg18.json').read_text(encoding='utf-8'))['style.css']
        self.assertEqual(hashlib.sha256(baseline).hexdigest(),expected)
        self.call('api/v1/motor/regras')
        self.page.evaluate('''state.events[0].endpoint='/api/v1/'+('contrato-longo/').repeat(25)+'<img src=x onerror="window.injected=true">';paintFlow();''')
        current=self.page.locator('head>style').text_content()
        font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        reference=baseline.decode('utf-8').replace('{{NUNITO_FONT}}',font)+'\n'+(ROOT/'app/static/css/cenarios.css').read_text(encoding='utf-8')
        style='''() => Object.fromEntries(['h1','.panel-heading','.flow-label','.flow-description','.flow-method','.flow-endpoint','#request-json','#response-json'].map(s=>[s,[...document.querySelectorAll(s)].map(e=>{const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.lineHeight]})]))'''
        measurements=[]
        for width,height in [(1920,1080),(1920,950),(1920,900),(1536,740),(1366,740),(1280,720),(1024,768),(768,1024),(390,844),(360,800),(850,900),(851,900),(1365,900),(1366,900)]:
            self.page.set_viewport_size({'width':width,'height':height});self.page.evaluate('document.fonts.ready');self.page.evaluate('scrollTo(0,0)')
            actual=self.page.evaluate(style)
            dimensions=self.page.evaluate('({width:innerWidth,height:innerHeight,scrollWidth:document.scrollingElement.scrollWidth,scrollHeight:document.scrollingElement.scrollHeight})')
            self.assertLessEqual(dimensions['scrollWidth'],width+1)
            if width>=1366 and height>=740:self.assertLessEqual(dimensions['scrollHeight'],height+1)
            self.assertEqual(self.page.locator('.flow-block img').count(),0)
            self.assertIsNone(self.page.evaluate('window.injected'))
            self.assertTrue(self.page.locator('.flow-block').evaluate('''e=>{
              const r=e.getBoundingClientRect();return [...e.querySelectorAll('.flow-request,.flow-endpoint,.flow-result,.flow-http-status,.flow-duration')].every(b=>{
                const c=b.getBoundingClientRect();return c.left>=r.left && c.right<=r.right;
              });}'''))
            self.page.locator('.flow-duration').scroll_into_view_if_needed()
            self.assertTrue(self.page.locator('.flow-duration').evaluate('''e=>{
              const c=e.getBoundingClientRect(),r=e.closest('#flow-blocks').getBoundingClientRect();return c.top>=r.top && c.bottom<=r.bottom;
            }'''))
            try:
                self.page.evaluate('css=>document.querySelector("head>style").textContent=css',reference)
                self.assertEqual(actual,self.page.evaluate(style),str((width,height)))
            finally:self.page.evaluate('css=>document.querySelector("head>style").textContent=css',current)
            measurements.append(dimensions)
            if (width,height) in [(1366,740),(390,844)]:self.page.screenshot(path=f'artifacts/browser/chg19-responsive-{width}x{height}.png',full_page=True)
        (ROOT/'artifacts/chg19-viewports.json').write_text(json.dumps(measurements,indent=2),encoding='utf-8')
        self.assertEqual(self.app.openapi()['openapi'],'3.0.3')
        self.assertEqual(len(self.app.openapi()['paths']),60)
        for path,item in self.app.openapi()['paths'].items():
            if 'get' in item:self.assertNotIn('requestBody',item['get'],path)


if __name__=='__main__':unittest.main()
