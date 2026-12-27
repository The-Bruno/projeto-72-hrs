"""CHG-24: marca localizada e arestas de chamadas reais, TCP/Chromium."""
import base64
import json
from pathlib import Path
import re
import unittest
from tests import test_browser as helpers
from tests.test_browser import open_history, open_options, close_options

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class CausalFlow(unittest.TestCase):
    setUp=helpers.BrowserAcceptance.setUp
    stop_server=helpers.BrowserAcceptance.stop_server
    tearDown=helpers.BrowserAcceptance.tearDown

    def call(self,path,method='GET',body=None):
        result=self.page.evaluate('([p,m,b])=>api(p,m,b)',[path,method,body])
        self.page.wait_for_function('flowPresentation.timer===null')
        return result

    def entry(self):
        self.page.emulate_media(reduced_motion='reduce')
        self.call('api/v1/sessao/entrar','POST',dict(conta_id='ACC-01'))
        return self.page.evaluate('state.events')

    def edges(self):
        return self.page.locator('.flow-connections g').evaluate_all('(els)=>els.map(e=>[e.dataset.parentCallId,e.dataset.childCallId])')

    def project(self,calls):
        # Fixtures de apresentação são subconjuntos/variações de eventos TCP já capturados.
        self.page.evaluate('events=>{cancelFlowPolling();flowContext.id=++flowGeneration;state.events=events;paintFlow()}',calls)
        self.page.wait_for_function('flowPresentation.timer===null')

    def assert_geometry(self):
        measurements=self.page.locator('.flow-connections g').evaluate_all('''groups=>groups.map(g=>{
          const parent=document.querySelector('[data-call-id="'+g.dataset.parentCallId+'"]'),
                child=document.querySelector('[data-call-id="'+g.dataset.childCallId+'"]');
          const path=g.querySelector('.flow-edge'),matrix=path.getScreenCTM(),
                start=path.getPointAtLength(0).matrixTransform(matrix),
                end=path.getPointAtLength(path.getTotalLength()).matrixTransform(matrix),
                p=parent.getBoundingClientRect(),c=child.getBoundingClientRect();
          return {dx:start.x-(p.left-2),dy:start.y-(p.top+27),ex:end.x-(c.left-6),ey:end.y-(c.top+27),
                  points:path.getAttribute('d'),parent:g.dataset.parentCallId,child:g.dataset.childCallId};
        })''')
        for m in measurements:
            for axis in ('dx','dy','ex','ey'):self.assertLess(abs(m[axis]),1.1,m)
        return measurements

    def test_ca69_01_fold_only_original_pixels_preserved(self):
        original='data:image/png;base64,'+base64.b64encode((ROOT/'app/static/img/logo-app.png').read_bytes()).decode()
        comparison=self.page.evaluate('''async original=>{
          async function pixels(src){const image=new Image();image.src=src;await image.decode();const c=document.createElement('canvas');
            c.width=image.naturalWidth;c.height=image.naturalHeight;const ctx=c.getContext('2d');ctx.drawImage(image,0,0);return {w:c.width,h:c.height,data:ctx.getImageData(0,0,c.width,c.height).data};}
          const a=await pixels(original),b=await pixels(assets.logo);let outside=0,changed=0,green=0;
          for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){const i=(y*a.w+x)*4;
            if(a.data.slice(i,i+4).some((v,k)=>v!==b.data[i+k])){changed++;if(x<96||x>229||y<376||y>517)outside++;}
            if(b.data[i]===75&&b.data[i+1]===173&&b.data[i+2]===0&&b.data[i+3]===255)green++;}
          return {sameSize:a.w===b.w&&a.h===b.h,outside,changed,green,alt:document.querySelector('.brand-logo').alt,
            sameLogo:document.querySelector('.login-top img').src===assets.logo};
        }''',original)
        self.assertTrue(comparison['sameSize']);self.assertTrue(comparison['sameLogo'])
        self.assertEqual(comparison['outside'],0,comparison)
        self.assertGreater(comparison['green'],5000,comparison);self.assertEqual(comparison['alt'],'Banestes')
        self.page.set_viewport_size(dict(width=1920,height=1080))
        self.page.screenshot(path='artifacts/browser/chg24-logo-1920.png',full_page=True)
        # Zoom de inspeção do asset composto, sem editar o original raster.
        probe=self.browser.new_page(viewport=dict(width=600,height=600))
        probe.set_content('<body style="margin:0;background:#1400bd"><img style="display:block;max-width:none" src="'+self.page.evaluate('assets.logo')+'"></body>')
        probe.locator('img').evaluate('e=>e.decode()')
        probe.screenshot(path='artifacts/browser/chg24-fold-detail.png',clip=dict(x=70,y=330,width=170,height=205));probe.close()

    def test_ca69_02_logo_inline_proxy_and_sizes(self):
        requests=[];self.page.on('request',lambda r:requests.append(r.url))
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        response=self.page.goto(self.url+'/prefix/');self.page.wait_for_function('state.rules!==null && state.accounts.length===3')
        self.assertEqual(response.headers['cache-control'],'no-store')
        for w,h in ((1920,1080),(1024,768),(390,844)):
            self.page.set_viewport_size(dict(width=w,height=h))
            self.assertTrue(self.page.locator('.brand-logo').evaluate('e=>e.complete && e.naturalWidth===2172 && e.naturalHeight===724'))
            self.assertTrue(self.page.locator('.login-top img').evaluate('e=>e.complete && e.naturalWidth===2172'))
        self.assertTrue(self.page.evaluate('assets.logo.startsWith("data:image/svg+xml;base64,")'))
        self.assertFalse(any('/static/' in url or '.svg' in url or '.png' in url for url in requests),requests)
        self.assertEqual(self.page.locator('img[src^="http"],script[src],link[rel=stylesheet]').count(),0)

    def test_ca70_01_independent_roots_have_no_connector(self):
        self.call('api/v1/motor/regras');self.call('api/v1/consentimentos/ofertas/ACC-01')
        self.assertEqual(self.page.locator('.flow-block').count(),2)
        self.assertEqual(self.edges(),[])
        self.assertEqual(self.page.locator('.flow-connections').count(),0)
        self.assertTrue(self.page.locator('.flow-block').evaluate_all('els=>els.every(e=>getComputedStyle(e,"::before").content==="none")'))
        self.assertTrue(all('Chamada iniciada pelo App' in label for label in self.page.locator('.flow-block').evaluate_all('els=>els.map(e=>e.getAttribute("aria-label"))')))

    def test_ca70_02_nested_real_loan_chain(self):
        self.page.emulate_media(reduced_motion='reduce');self.page.evaluate('state.account="ACC-02";localFlow("Autorizar fontes")')
        self.call('api/v1/consentimentos/open-finance/ACC-02','POST',dict(autorizar=True,texto_versao='OF-1',versao_esperada=0))
        self.page.evaluate('localFlow("Simular empréstimo")')
        result=self.call('api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='SOLICITACAO_CLIENTE'))
        self.assertEqual(result['status'],200)
        calls=self.page.evaluate('state.events');expected={(c['parent_call_id'],c['call_id']) for c in calls if c['parent_call_id']}
        self.assertEqual({tuple(e) for e in self.edges()},expected)
        self.assertGreaterEqual(self.page.evaluate('Math.max(...projectHTTPFlow().map(c=>c.depth))'),3)
        self.assertEqual(len(self.assert_geometry()),len(expected))

    def test_ca70_03_siblings_and_another_root(self):
        calls=self.entry();root=next(c for c in calls if c['parent_call_id'] is None)
        children=[c for c in calls if c['parent_call_id']==root['call_id']]
        self.assertEqual(len(children),2)
        self.call('api/v1/motor/regras')
        self.assertEqual({tuple(e) for e in self.edges()},{(root['call_id'],c['call_id']) for c in children})
        self.assertEqual(self.page.locator('.flow-block').count(),4)
        paths=self.assert_geometry();self.assertEqual(len(paths),2)
        self.assertTrue(all('Chamada por POST /api/v1/sessao/entrar' in self.page.locator('[data-call-id="'+c['call_id']+'"]').get_attribute('aria-label') for c in children))
        self.page.set_viewport_size(dict(width=1920,height=1080));self.page.screenshot(path='artifacts/browser/chg24-siblings-1920.png',full_page=True)

    def test_ca70_04_repeated_routes_error_and_decision(self):
        calls=self.entry()
        root=next(c for c in calls if c['parent_call_id'] is None);children=[c for c in calls if c['parent_call_id']]
        root['response']['motor_decisao']['resultado']='NEGADO'
        children[0].update(status_http=422,estado='FALHOU');children[1].update(status_http=None,estado='FALHOU',erro_transporte='ReadTimeout')
        children[1]['endpoint']=children[0]['endpoint'];self.project(calls)
        self.assertEqual(len(self.edges()),2);self.assertEqual(self.page.locator('.flow-block').count(),3)
        self.assertEqual(self.page.locator('[data-call-id="'+root['call_id']+'"] .flow-decision').inner_text(),'Decisão NEGADO')
        self.assertIn('422',self.page.locator('[data-call-id="'+children[0]['call_id']+'"] .flow-http-label').inner_text())
        self.assertEqual(self.page.locator('[data-call-id="'+children[1]['call_id']+'"] .flow-http-label').inner_text(),'Sem resposta HTTP')
        self.assert_geometry()

    def test_ca70_05_orphan_late_parent_and_malformed_cycles(self):
        calls=self.entry();root=next(c for c in calls if c['parent_call_id'] is None);child=next(c for c in calls if c['parent_call_id'])
        self.project([child]);self.assertEqual(self.edges(),[])
        self.project([child,root]);self.assertEqual(self.edges(),[[root['call_id'],child['call_id']]])
        self.assertEqual(self.page.locator('.flow-block').first.get_attribute('data-call-id'),root['call_id'])
        left,right=[c for c in calls if c['parent_call_id']]
        left.update(parent_call_id=right['call_id'],servico_origem='consentimentos',servico_destino='operacoes_bancarias')
        right.update(parent_call_id=left['call_id'],servico_origem='operacoes_bancarias',servico_destino='consentimentos')
        self.project([root,left,right]);self.assertEqual(self.edges(),[]);self.assertEqual(self.page.locator('.flow-block').count(),3)
        left['parent_call_id']=left['call_id'];right['response']['meta']['sessao_id']='00000000-0000-0000-0000-000000000000'
        self.project([root,left,right]);self.assertEqual(self.edges(),[]);self.assertEqual(self.page.locator('.flow-block').count(),2)
        left['call_id']='id-invalido';self.project([root,left])
        self.assertEqual(self.edges(),[]);self.assertEqual(self.page.locator('.flow-block').count(),1)

    def test_ca70_06_reveal_cadence_and_clear_generation(self):
        self.page.clock.install(time='2026-12-24T12:00:00Z');self.page.clock.pause_at('2026-12-24T12:00:01Z')
        self.page.emulate_media(reduced_motion='reduce');self.page.reload();self.page.wait_for_function('state.rules!==null')
        self.page.emulate_media(reduced_motion='no-preference')
        self.page.evaluate('api("api/v1/sessao/entrar","POST",{conta_id:"ACC-01"})')
        self.assertEqual(self.page.locator('.flow-block').count(),1);self.assertEqual(self.edges(),[])
        self.page.clock.run_for(120);self.assertEqual(len(self.edges()),1)
        self.page.clock.run_for(120);self.assertEqual(len(self.edges()),2)
        self.page.evaluate('window.oldCalls=structuredClone(state.events);localFlow("Nova interação");state.events=oldCalls;paintFlow()')
        self.page.clock.run_for(1000);self.assertEqual(self.edges(),[]);self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertTrue(self.page.evaluate('flowConnections.frame===null && flowPresentation.timer===null'))
        self.page.emulate_media(reduced_motion='reduce');self.page.evaluate('state.events=[];api("api/v1/sessao/entrar","POST",{conta_id:"ACC-01"})')
        self.assertEqual(len(self.edges()),2);self.assertEqual(self.page.locator('.flow-block.entering').count(),0)

    def test_ca70_07_geometry_fonts_resize_scroll_and_focus(self):
        self.entry()
        self.page.evaluate('state.events[1].endpoint+="/"+"endpoint-longo/".repeat(20);paintFlow()')
        current=self.page.locator('head>style').text_content();font=re.search(r"src:url\('([^']+)'\)",current).group(1)
        baseline=(ROOT/'tests/fixtures/style-pre-chg24.css').read_text(encoding='utf-8').replace('{{NUNITO_FONT}}',font)
        styles='''()=>Object.fromEntries(['h1','.flow-label','.flow-description','.flow-endpoint','.flow-http-label','#response-json'].map(s=>[s,[...document.querySelectorAll(s)].map(e=>{const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.lineHeight]})]))'''
        for w,h in ((1920,1080),(1366,768),(1024,768),(768,1024),(390,844)):
            self.page.set_viewport_size(dict(width=w,height=h));self.page.evaluate('document.fonts.ready')
            self.page.wait_for_timeout(40);self.assert_geometry()
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),w+1)
            if w>=1366:self.assertLessEqual(self.page.evaluate('document.documentElement.scrollHeight'),h+1)
            actual=self.page.evaluate(styles);boxes=self.page.locator('.flow-block').evaluate_all('els=>els.map(e=>[e.getBoundingClientRect().left,e.offsetWidth])')
            try:
                self.page.evaluate('css=>document.querySelector("head>style").textContent=css',baseline)
                self.assertEqual(self.page.evaluate(styles),actual)
                self.assertEqual(self.page.locator('.flow-block').evaluate_all('els=>els.map(e=>[e.getBoundingClientRect().left,e.offsetWidth])'),boxes)
            finally:self.page.evaluate('css=>document.querySelector("head>style").textContent=css',current)
            self.page.locator('.flow-block').last.scroll_into_view_if_needed();self.assert_geometry()
            if w in (1366,390):self.page.screenshot(path=f'artifacts/browser/chg24-tree-{w}.png',full_page=True)
        card=self.page.locator('.flow-block').last;card.focus();self.page.keyboard.press('Enter')
        self.assertTrue(card.evaluate('e=>e===document.activeElement'))
        self.page.evaluate('paintFlow()');self.assertTrue(card.evaluate('e=>e===document.activeElement'))
        self.assertEqual(self.page.locator('.flow-connections').evaluate('e=>getComputedStyle(e).pointerEvents'),'none')

    def test_ca70_08_tools_history_and_json_do_not_change_edges(self):
        self.entry();before=self.page.locator('#flow-blocks').inner_html()
        self.page.evaluate('window.edgeMutations=0;window.edgeObserver=new MutationObserver(m=>edgeMutations+=m.length);edgeObserver.observe(document.querySelector(".flow-connections"),{attributes:true,childList:true,subtree:true});paintFlow()')
        self.page.wait_for_timeout(30);self.assertEqual(self.page.evaluate('edgeMutations'),0)
        self.page.evaluate('edgeObserver.disconnect()')
        self.page.locator('.tools summary').click();self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function('document.querySelector("#dialog-content").textContent!=="Carregando…"')
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),before);self.page.keyboard.press('Escape')
        calls=[];self.page.on('request',lambda request:calls.append(request.url))
        self.page.locator('.flow-block').last.click()
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click();self.page.keyboard.press('Escape')
        open_history(self.page);self.page.locator('[data-history]').first.click()
        self.page.wait_for_function('!document.querySelector("#history-dialog").open && document.activeElement.id==="open-history"')
        self.assertEqual(calls,[]);self.assertEqual(self.page.locator('#flow-blocks').inner_html(),before)


if __name__=='__main__':unittest.main()
