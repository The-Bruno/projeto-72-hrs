"""Doze BDD CHG-13: conteúdo, paridade TCP, PDF vetorial e isolamento de ferramentas."""
import asyncio
import copy
import hashlib
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx2
from pypdf import PdfReader
from tests import test_acceptance_sdd as api_helpers
from tests import test_browser as browser_helpers
from tests.test_browser import open_history, open_options, close_options

ROOT=Path(__file__).resolve().parents[1]


class CenariosHTTP(unittest.TestCase):
    setUp=api_helpers.HttpAcceptance.setUp
    tearDown=api_helpers.HttpAcceptance.tearDown
    call=api_helpers.HttpAcceptance.call
    consent=api_helpers.HttpAcceptance.consent
    preferences=api_helpers.HttpAcceptance.preferences
    simulate=api_helpers.HttpAcceptance.simulate
    pix=api_helpers.HttpAcceptance.pix

    def graph(self,sid,product=None):
        r=self.call(f'/api/v1/documentacao/cenarios/{sid}/fluxograma'+(f'?modalidade={product}' if product else ''))
        self.assertEqual(r.status_code,200,r.text)
        self.assertFalse(r.json()['auditoria']['registrada'])
        return r.json()['dados']

    def pdf(self,ids):return self.call('/api/v1/documentacao/cenarios/pdf','POST',dict(cenario_ids=ids))

    def snapshot(self):
        with self.app.state.store.connect() as db:
            tables=[r['name'] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name!='trace_eventos'")]
            return {t:[dict(r) for r in db.execute('SELECT * FROM "'+t+'" ORDER BY rowid')] for t in tables}

    def calls(self,r):
        interaction=r.json()['meta']['interacao_id']
        return self.call(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']

    def parity(self,g,r,endpoint,occurrence=0):
        from app.modules.documentacao.grafos import inventario
        from app.modules.documentacao.paridade import conferir_sequencia,trecho_http
        conferir_sequencia(trecho_http(g,endpoint,occurrence),self.calls(r),inventario(self.app.openapi()))

    def test_chg13_ca02_catalogo_sintetico_treze_cenarios_sete_modalidades(self):
        before=self.snapshot();r=self.call('/api/v1/documentacao/cenarios')
        self.assertEqual(r.status_code,200);d=r.json()['dados']
        self.assertEqual(len(d['cenarios']),13)
        self.assertEqual(len({p for c in d['cenarios'] for p in c['modalidades']}),7)
        self.assertTrue(all(c['demonstrativo'] and c['pre_condicoes'] for c in d['cenarios']))
        self.assertIn('não uma execução',d['aviso']);self.assertEqual(self.snapshot(),before)

    def test_chg13_ca03_devedor_interrompe_fit_proforma_e_paridade_tcp(self):
        g=self.graph('SC-02');motor=g['avaliacao']['motor_decisao']
        self.assertEqual(motor['resultado'],'NEGADO');self.assertEqual(motor['trilha_arvore'][2]['status'],'NAO_AVALIADO')
        self.assertFalse(motor['prospectiva']['aplicavel'])
        evaluated=[n['titulo'] for n in g['nos'] if n['tipo']=='DECISAO']
        self.assertEqual(len(evaluated),2)
        self.assertTrue(any('200 / NEGADO' in n['titulo'] for n in g['nos']))
        self.assertFalse(any(n['endpoint']=='/api/v1/emprestimos/contratar' for n in g['nos']))
        self.headers['X-Conta-ID']='ACC-01'
        self.call('/api/v1/consentimentos/open-finance/ACC-01','POST',dict(autorizar=True,versao_esperada=0))
        r=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-01',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12))
        self.parity(g,r,'/api/v1/emprestimos/simular')
        self.assertEqual(r.json()['dados']['resultado'],g['avaliacao']['resultado'])

    def test_chg13_ca04_mesmo_motor_produtos_pedro_moderado_e_politica(self):
        from app.modules.documentacao.catalogo import PRODUTOS
        self.consent()
        for product in PRODUTOS:
            g=self.graph('SC-03',product)
            r=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade=product,valor_brl=1000,prazo_meses=12))
            self.assertEqual(r.json()['dados']['resultado'],g['avaliacao']['resultado'])
            self.assertEqual(r.json()['dados']['parcela_pro_forma_brl'],g['avaliacao']['cotacao']['parcela_pro_forma_brl'])
        self.assertEqual(self.graph('SC-04')['avaliacao']['resultado'],'APROVADO_COM_ALERTA')
        high=self.graph('SC-05')['avaliacao'];self.assertFalse(high['aprovada'])
        self.assertEqual(high['motor_decisao']['prospectiva']['parcela_maxima_segura'],2480)
        self.assertTrue(self.graph('SC-13','CONSIGNADO')['avaliacao']['aprovada'])
        self.assertTrue(self.graph('SC-13','SAQUE_FGTS')['avaliacao']['aprovada'])
        self.assertFalse(self.graph('SC-13','CREDITO_PESSOAL')['avaliacao']['aprovada'])
        with self.app.state.store.transaction() as db:
            db.execute("UPDATE regras_motor_decisao SET valor_json='25' WHERE chave='limite_vulneravel_pct'")
        updated=self.graph('SC-05')['avaliacao']['motor_decisao']['prospectiva']
        self.assertEqual(updated['parcela_maxima_segura'],1680)

    def test_chg13_ca05_sicoob_ofertas_status_e_cadeia(self):
        self.consent();self.preferences()
        g=self.graph('SC-06')
        r=self.call('/external/banco-externo/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',valor_brl=24000,prazo_meses=12),'chg13-sicoob')
        self.assertEqual(r.status_code,201)
        r=self.simulate();self.assertEqual(r.status_code,200);self.assertFalse(r.json()['dados']['aprovada'])
        self.parity(g,r,'/api/v1/emprestimos/simular')
        self.assertEqual(g['avaliacao']['painel']['parcela_mensal_consolidada_brl'],2600)
        text=json.dumps(g,ensure_ascii=False);self.assertIn('422',text);self.assertIn('deduplic',text)
        no_opt=self.graph('SC-07')
        self.assertEqual([n['endpoint'] for n in no_opt['nos'] if n['tipo']=='HTTP'],
                         ['/api/v1/ofertas/disparar','/api/v1/consentimentos/avaliar'])
        allowed=self.graph('SC-08');self.assertTrue(allowed['avaliacao']['aprovada'])
        self.assertFalse(allowed['avaliacao']['motor_decisao']['prospectiva']['aplicavel'])

    def test_chg13_ca06_pix_fontes_confirmacao_atomicidade_e_paridade(self):
        g=self.graph('SC-09');q=self.pix()
        r=self.call(f'/api/v1/pix/{q}/formas-pagamento')
        self.parity(g,r,'/api/v1/pix/{consulta_id}/formas-pagamento')
        r=self.call('/api/v1/pix/confirmar','POST',dict(conta_id='ACC-02',consulta_id=q,forma_pagamento='SALDO',tipo_pix='IMEDIATO'),'chg13-pix')
        self.parity(g,r,'/api/v1/pix/confirmar')
        self.consent();self.preferences();q=self.pix(1000)
        g=self.graph('SC-10');r=self.call(f'/api/v1/pix/{q}/formas-pagamento')
        self.parity(g,r,'/api/v1/pix/{consulta_id}/formas-pagamento')
        r=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='PIX',consulta_pix_id=q))
        self.parity(g,r,'/api/v1/emprestimos/simular')
        payment=self.call('/api/v1/pix/confirmar','POST',dict(conta_id='ACC-02',consulta_id=q,forma_pagamento='CREDITO',tipo_pix='IMEDIATO',
            simulacao_id=r.json()['dados']['simulacao_id'],aceito_condicoes=True,ciencia_alerta=False),'chg13-pix-credit')
        self.assertEqual(payment.status_code,201,payment.text)
        self.parity(g,payment,'/api/v1/pix/confirmar')
        for sid,words in [('SC-11',('403','carência','SALDO')),('SC-12',('403','503','incompletos'))]:
            text=json.dumps(self.graph(sid),ensure_ascii=False)
            for word in words:self.assertIn(word,text)
        # Nova sessão isolada para comparar a recusa Pix, sem alterar a autorização financeira anterior.
        reset=self.call('/api/v1/demo/reset','POST',dict(confirmar=True),'chg13-parity-reset')
        self.headers['X-Demo-Session-ID']=reset.json()['dados']['nova_sessao_id']
        q=self.pix(1000);g=self.graph('SC-11')
        refused=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='PIX',consulta_pix_id=q))
        self.parity(g,refused,'/api/v1/emprestimos/simular')

    def test_chg13_ca07_invariancia_e_comprovante_educacional_recusado(self):
        self.consent();self.preferences();self.simulate()
        before=self.snapshot()
        for i in range(1,14):self.graph(f'SC-{i:02}')
        self.assertEqual(self.pdf(['SC-02','SC-03']).status_code,200)
        self.assertEqual(self.snapshot(),before)
        from app.modules.documentacao.clients import ClienteDocumentacao
        from app.infrastructure.http.context import Outcome
        async def attack(ctx,*args,**kw):
            response=await ClienteDocumentacao(self.app.state.transport).post(ctx,'/api/v1/motor/cenarios/avaliar',
                dict(cenario_id='SC-03',modalidade='CREDITO_PESSOAL'))
            self.assertEqual(response['dados']['finalidade'],'EDUCACIONAL')
            # Mesmo dentro da execução legítima e com o token verdadeiro, a finalidade não concede crédito.
            self.app.state.transport.conferir(ctx,response['comprovante'],'motor_credito')
            raise AssertionError('Comprovante educacional aceito como operacional')
        with patch.object(self.app.state.services.documentacao,'montar',side_effect=attack):
            r=self.call('/api/v1/documentacao/cenarios/SC-03/fluxograma')
        self.assertEqual(r.status_code,403);self.assertEqual(r.json()['erro']['codigo'],'COMPROVANTE_INVALIDO')
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.call('/api/v1/motor/cenarios/avaliar','POST',dict(cenario_id='SC-03')).status_code,403)

    def test_chg13_ca08_pdf_vetorial_paisagem_fontes_e_paginas_completas(self):
        ids=[f'SC-{i:02}' for i in range(1,14)]
        r=self.pdf(ids);self.assertEqual(r.status_code,200,r.text[:100] if r.status_code!=200 else '')
        self.assertEqual(r.headers['content-type'],'application/pdf');self.assertEqual(r.headers['cache-control'],'no-store')
        self.assertIn('attachment',r.headers['content-disposition'])
        reader=PdfReader(io.BytesIO(r.content));self.assertGreater(len(reader.pages),13)
        for page in reader.pages:
            self.assertAlmostEqual(float(page.mediabox.width),1190.551,places=2)
            self.assertAlmostEqual(float(page.mediabox.height),841.8898,places=2)
            self.assertEqual(list(page.images),[])
            def visitor(text,cm,tm,font,size):
                if not text.strip():return
                self.assertGreaterEqual(size,11)
                self.assertIn('/FontFile2',font['/FontDescriptor'])
            page.extract_text(visitor_text=visitor)
        output=ROOT/'output/pdf';output.mkdir(parents=True,exist_ok=True)
        (output/'fluxogramas-cenarios.pdf').write_bytes(r.content)

    def test_chg13_ca09_mesmo_modelo_pdf_previa_sem_ids_ficticios(self):
        from app.modules.documentacao.pdf import gerar_pdf
        from app.modules.documentacao.layout import svg
        g=self.graph('SC-04');reader=PdfReader(io.BytesIO(gerar_pdf([g])))
        self.assertEqual(len(reader.pages),len(g['paginas']))
        for page,model in zip(reader.pages,g['paginas']):
            text=page.extract_text()
            for element in model['elementos']:
                if element['tipo']=='texto':self.assertIn(element['texto'],text)
            rendered=svg(model);self.assertIn('<svg',rendered);self.assertNotIn('<script',rendered)
            for element in model['elementos']:
                if element['tipo']=='texto':
                    self.assertGreaterEqual(element['y'],0);self.assertLessEqual(element['y'],model['altura'])
        serialized=json.dumps(g)
        for forbidden in ('call_id','correlation_id','evidencia_id','duracao_ms','hash_sha256'):
            self.assertNotIn(forbidden,serialized)

    def test_chg13_ca10_erros_tipados_sem_auditoria_nem_pdf_parcial(self):
        before=self.snapshot()
        for path,method,body,status in [
            ('/api/v1/documentacao/cenarios/SC-99/fluxograma','GET',None,404),
            ('/api/v1/documentacao/cenarios/SC-04/fluxograma?modalidade=SAQUE_FGTS','GET',None,422),
            ('/api/v1/documentacao/cenarios?versao_catalogo=antiga','GET',None,409),
            ('/api/v1/documentacao/cenarios/SC-02/fluxograma?versao_politica=antiga','GET',None,409),
            ('/api/v1/documentacao/cenarios/pdf','POST',dict(cenario_ids=[]),422),
            ('/api/v1/documentacao/cenarios/pdf','POST',dict(cenario_ids=['SC-99']),404),
            ('/api/v1/documentacao/cenarios/pdf','POST',dict(cenario_ids=['SC-03'],renda=1),422)]:
            r=self.call(path,method,body);self.assertEqual(r.status_code,status,r.text)
            self.assertFalse(r.json()['auditoria']['registrada'])
        with patch.object(self.app.state.transport.client,'request',side_effect=httpx2.ConnectError('no details')):
            r=self.call('/api/v1/documentacao/cenarios/SC-03/fluxograma')
        self.assertEqual(r.status_code,503);self.assertNotIn('no details',r.text)
        with patch('app.modules.documentacao.pdf.gerar_pdf',side_effect=OSError('private path')):
            r=self.pdf(['SC-03'])
        self.assertEqual(r.status_code,503);self.assertNotIn('private path',r.text)
        self.assertEqual(self.snapshot(),before)
        self.graph('SC-03')

    def test_chg13_ca12_paridade_detecta_rota_ordem_status_e_resultado(self):
        from app.modules.documentacao.grafos import inventario,compor
        from app.modules.documentacao.catalogo import selecionar
        from app.modules.documentacao.paridade import trecho_http,conferir_sequencia
        from app.shared.errors import DomainError
        g=self.graph('SC-03');self.consent();r=self.simulate();observed=self.calls(r)
        contracts=inventario(self.app.openapi());expected=trecho_http(g,'/api/v1/emprestimos/simular')
        conferir_sequencia(expected,observed,contracts)
        for alteration in ('order','path','status'):
            bad=copy.deepcopy(observed)
            if alteration=='order':bad[1],bad[2]=bad[2],bad[1]
            if alteration=='path':bad[-1]['endpoint']='/api/v1/nao-existe'
            if alteration=='status':bad[-1]['status_http']=422
            with self.assertRaises(ValueError):conferir_sequencia(expected,bad,contracts)
        missing=dict(contracts);missing.pop('POST /api/v1/emprestimos/simular')
        with self.assertRaises(DomainError):compor(selecionar('SC-03')[0],'CREDITO_PESSOAL',g['avaliacao'],missing)
        self.assertEqual(g['avaliacao']['resultado'],r.json()['dados']['resultado'])
        self.assertEqual(g['avaliacao']['cotacao']['depois'],r.json()['dados']['depois'])
        contract=self.call('/api/v1/emprestimos/contratar','POST',
            dict(conta_id='ACC-02',simulacao_id=r.json()['dados']['simulacao_id'],aceito_condicoes=True),'chg13-contract')
        self.assertEqual(contract.status_code,201,contract.text)
        self.parity(g,contract,'/api/v1/emprestimos/contratar')
        schema=self.call('/openapi.json').json()
        from openapi_spec_validator import validate
        validate(schema)
        self.assertIn('application/pdf',schema['paths']['/api/v1/documentacao/cenarios/pdf']['post']['responses']['200']['content'])


class CenariosBrowser(unittest.TestCase):
    setUp=browser_helpers.BrowserAcceptance.setUp
    stop_server=browser_helpers.BrowserAcceptance.stop_server
    tearDown=browser_helpers.BrowserAcceptance.tearDown

    def open_tool(self):
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Fluxogramas por cenário',exact=True).click()
        self.page.locator('#scenario-canvas svg').wait_for()
        self.page.wait_for_function('!document.querySelector("#scenarios-download").disabled')

    def test_chg13_ca01_seis_opcoes_foco_e_fluxo_preservado(self):
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.wait_for_function("state.screen==='home' && !document.querySelector('#offer-notice').hidden && flowPresentation.timer===null && state.events.length>=3")
        self.page.evaluate("Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{})))")
        before=self.page.locator('#flow-blocks').inner_html();screen=self.page.evaluate('state.screen')
        self.open_tool()
        self.assertEqual(self.page.locator('.tools nav>*').count(),7)
        self.assertEqual(self.page.locator('[data-scenario-select]').count(),13)
        self.assertIn('não uma execução',self.page.locator('#scenarios-warning').inner_text())
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),before)
        self.assertEqual(self.page.evaluate('state.screen'),screen)
        self.page.keyboard.press('Escape')
        self.page.wait_for_function("document.activeElement===document.querySelector('[data-tool=scenarios]')")
        self.assertTrue(self.page.locator('[data-tool=scenarios]').evaluate('(e)=>document.activeElement===e'))

    def test_chg13_ca11_prefixo_zoom_teclado_pdf_e_erro_com_retry(self):
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.accounts.length===3 && state.rules!==null && flowPresentation.timer===null')
        self.open_tool();initial=self.page.locator('#scenario-zoom').inner_text()
        self.page.get_by_role('button',name='Aumentar zoom',exact=True).click()
        self.assertNotEqual(self.page.locator('#scenario-zoom').inner_text(),initial)
        self.page.locator('#scenario-canvas').focus();self.page.keyboard.press('ArrowRight')
        self.page.get_by_role('button',name='Próxima página',exact=True).click()
        self.assertIn('Página 2',self.page.locator('#scenario-page').inner_text())
        self.page.locator('#scenarios-all').check()
        self.page.wait_for_function('!document.querySelector("#scenarios-download").disabled')
        self.assertIn('13 cenário',self.page.locator('#scenarios-status').inner_text())
        with self.page.expect_download() as info:self.page.locator('#scenarios-download').click()
        download=info.value
        data=Path(download.path()).read_bytes();self.assertTrue(data.startswith(b'%PDF'))
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.evaluate('state.screen'),'login')
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],0)
        self.page.route('**/api/v1/documentacao/cenarios/pdf',lambda route:route.fulfill(status=503,content_type='application/json',body=json.dumps({'erro':{'mensagem':'Documento temporariamente indisponível'}})))
        self.page.wait_for_function('!ferramentaCenarios.ocupado')
        self.page.locator('#scenarios-download').click()
        self.page.get_by_text('Documento temporariamente indisponível',exact=True).wait_for()
        self.assertTrue(self.page.locator('#scenarios-retry').is_visible())
        self.page.unroute('**/api/v1/documentacao/cenarios/pdf')
        self.page.locator('#scenarios-retry').click();self.page.wait_for_function('!document.querySelector("#scenarios-download").disabled')
        self.page.screenshot(path='artifacts/browser/chg13-cenarios.png',full_page=True)
        self.page.keyboard.press('Escape')
        held=[]
        self.page.route('**/api/v1/documentacao/cenarios',lambda route:held.append(route))
        self.page.get_by_role('button',name='Fluxogramas por cenário',exact=True).click()
        self.page.wait_for_function('document.querySelector("#scenarios-all").disabled')
        self.assertTrue(self.page.locator('#scenario-product').is_disabled())
        self.assertTrue(self.page.locator('#scenarios-download').is_disabled())
        for _ in range(40):
            if held:break
            self.page.wait_for_timeout(25)
        self.assertTrue(held)
        held[0].fulfill(response=held[0].fetch(url=self.url+'/api/v1/documentacao/cenarios'))
        self.page.unroute('**/api/v1/documentacao/cenarios')
        self.page.wait_for_function('!document.querySelector("#scenarios-download").disabled')
        self.assertFalse(self.page.locator('#scenarios-all').is_disabled())
        self.page.keyboard.press('Escape')
