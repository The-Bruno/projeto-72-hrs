"""CHG-05: inicialização técnica não grava evidências; ações de domínio continuam auditadas."""
import hashlib
import json
import sqlite3
import unittest
from unittest.mock import patch
from uuid import uuid4

from tests import test_acceptance_sdd as http_helpers
from tests import test_browser as browser_helpers
from tests.test_browser import open_history, open_options, close_options


class AuditAssertions:
    def proofs(self):
        with self.app.state.store.connect() as db:
            return [dict(item) for item in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')]

    def assert_technical(self, response):
        body=response.json()
        audit=body['auditoria']
        self.assertFalse(audit['registrada']);self.assertFalse(audit['aplicavel'])
        for field in ['evidencia_id','timestamp_utc','retencao_ate','politica_retencao','hash_sha256']:
            self.assertIsNone(audit[field],field)
        self.assertEqual(audit['evidencias_relacionadas'],[])
        self.assertEqual(audit['correlation_id'],body['meta']['correlation_id'])
        self.assertEqual(response.headers['x-correlation-id'],body['meta']['correlation_id'])
        self.assertEqual(body['trace']['ultimo_cursor'],0)
        return body


@unittest.skipUnless(http_helpers.AVAILABLE,'Dependências HTTP ausentes')
class InitializationHttp(AuditAssertions, unittest.TestCase):
    setUp=http_helpers.HttpAcceptance.setUp
    tearDown=http_helpers.HttpAcceptance.tearDown
    call=http_helpers.HttpAcceptance.call
    consent=http_helpers.HttpAcceptance.consent
    preferences=http_helpers.HttpAcceptance.preferences
    simulate=http_helpers.HttpAcceptance.simulate

    def test_chg05_ca02_ca05_technical_reads_and_documentation(self):
        before=self.proofs()
        for path in ['/api/v1/contas','/api/v1/motor/regras','/api/v1/saude',
                     '/api/v1/demo/estado',f'/api/v1/observabilidade/eventos?correlation_id={uuid4()}']:
            with self.subTest(path=path):
                response=self.call(path)
                self.assertEqual(response.status_code,200)
                self.assert_technical(response)
        self.assertEqual(len(self.call('/api/v1/contas').json()['dados']['itens']),3)
        for path in ['/','/docs','/openapi.json']:
            self.assertEqual(self.client.get(path).status_code,200)
        spec=self.client.get('/openapi.json').json()
        self.assertEqual(spec['openapi'],'3.0.3')
        for path in ['/api/v1/contas','/api/v1/motor/regras']:
            operation=spec['paths'][path]['get']
            self.assertIn('não gera evidência regulatória',operation['description'])
            self.assertIn('não gera evidência regulatória',operation['x-demo']['auditoria'])
        self.assertEqual(self.proofs(),before)

    def test_chg05_ca03_errors_keep_technical_classification(self):
        from tests.http_server import LiveClient as TestClient
        before=self.proofs()
        cases=[('/api/v1/motor/regras?versao=INEXISTENTE',{},404),
               ('/api/v1/observabilidade/eventos',{},422),
               (f'/api/v1/observabilidade/eventos?correlation_id={uuid4()}&limite=0',{},422),
               ('/api/v1/contas',{'X-Correlation-ID':'invalido'},422),
               ('/api/v1/contas',{'X-Demo-Session-ID':str(uuid4())},404),
               ('/api/v1/motor/regras',{'X-Conta-ID':'ACC-INVALIDA'},404)]
        for path,extra,status in cases:
            with self.subTest(path=path,headers=extra):
                response=self.client.get(path,headers=self.headers|extra)
                self.assertEqual(response.status_code,status)
                self.assert_technical(response)
        from contextlib import nullcontext
        with nullcontext(self.client) as client:
            for error,status in [(RuntimeError('falha controlada'),500),
                                 (sqlite3.OperationalError('falha controlada'),503),
                                 (OSError('falha controlada'),503)]:
                with self.subTest(error=type(error).__name__):
                    from app.modules.motor_credito import repository as motor_repo
                    with patch.object(motor_repo,'regras',side_effect=error):
                        response=client.get('/api/v1/motor/regras',headers=self.headers)
                    self.assertEqual(response.status_code,status)
                    body=self.assert_technical(response)
                    if status==503:self.assertEqual(body['erro']['codigo'],'ARMAZENAMENTO_INDISPONIVEL')
            # Falha total de acesso ao SQLite antes de resolver a sessão de inicialização.
            with patch.object(self.app.state.store,'connect',side_effect=sqlite3.OperationalError('indisponível')):
                response=client.get('/api/v1/contas')
            self.assertEqual(response.status_code,503)
            self.assertIsNone(self.assert_technical(response)['meta']['sessao_id'])
        self.assertEqual(self.proofs(),before)

    def test_chg05_ca04_domain_evidence_and_no_client_optout(self):
        initial=self.call('/api/v1/sessao/entrar','POST',{'conta_id':'ACC-02'})
        self.assertFalse(initial.json()['auditoria']['registrada'])
        historical=self.proofs()
        self.assertEqual(self.preferences().status_code,200)
        self.assertEqual(self.consent().status_code,200)
        self.assertEqual(self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES').status_code,200)
        simulated=self.simulate()
        self.assertEqual(simulated.status_code,200)
        contracted=self.call('/api/v1/emprestimos/contratar','POST',{
            'conta_id':'ACC-02','simulacao_id':simulated.json()['dados']['simulacao_id'],
            'aceito_condicoes':True},'chg05-contract')
        self.assertEqual(contracted.status_code,201)
        denied=self.simulate(100000)
        self.assertEqual(denied.status_code,200)
        self.assertFalse(denied.json()['dados']['aprovada'])
        self.assertEqual(denied.json()['dados']['motivos'][0]['codigo'],'PRO_FORMA_EXCEDE_CAPACIDADE')
        self.assertTrue(denied.json()['auditoria']['registrada'])
        response=self.client.get('/api/v1/consentimentos/ofertas/ACC-02?technical=true&auditoria=false',
                                 headers=self.headers|{'X-Technical':'true','X-Auditoria':'false'})
        self.assertFalse(response.json()['auditoria']['registrada'])
        # Cabeçalhos do cliente não controlam a política; erros HTTP não são decisões regulatórias.
        response=self.call('/api/v1/motor/regras','POST',{})
        self.assertEqual(response.status_code,405)
        self.assertFalse(response.json()['auditoria']['registrada'])
        for path in ['/api/v1/contas','/api/v1/motor/regras']:
            self.assert_technical(self.call(path))
        proofs=self.proofs()
        self.assertGreater(len(proofs),len(historical))
        self.assertEqual(proofs[:len(historical)],historical)
        for proof in proofs:
            self.assertEqual(hashlib.sha256(proof['documento_canonico_json'].encode()).hexdigest(),proof['hash_sha256'])
            self.assertEqual(proof['politica_retencao'],'BCB_5_ANOS_IMUTAVEL')
        with self.app.state.store.transaction() as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM audit_evidencias')


@unittest.skipUnless(browser_helpers.AVAILABLE,'Dependências HTTP/browser ausentes')
class InitializationBrowser(AuditAssertions, unittest.TestCase):
    setUp=browser_helpers.BrowserAcceptance.setUp
    stop_server=browser_helpers.BrowserAcceptance.stop_server
    tearDown=browser_helpers.BrowserAcceptance.tearDown

    def settled(self):
        self.page.wait_for_function('state.rules!==null && flowPresentation.timer===null')

    def test_chg05_ca01_open_reload_and_no_transient_audit(self):
        self.assertEqual(self.proofs(),[])
        self.page.add_init_script("""window.seenAudit=false;
            new MutationObserver(()=>{if(document.querySelector('#flow-blocks [data-step=AUDITORIA]'))window.seenAudit=true;})
            .observe(document,{subtree:true,childList:true});""")
        for _ in range(2):
            self.page.reload();self.settled()
            self.assertEqual(self.proofs(),[])
            self.assertFalse(self.page.evaluate('window.seenAudit'))
            self.assertEqual(self.page.locator('#flow-blocks .flow-label').all_text_contents(),[])
            self.assertIsNone(self.page.evaluate('selectedHTTP'))
            self.assertEqual(self.page.evaluate('state.history.length'),0)
            self.assertEqual(self.page.locator('#retention').inner_text(),'Aguardando chamada')
            self.assertTrue(self.page.locator('#endpoint-path').is_disabled())
        self.page.screenshot(path='artifacts/browser/chg05-opening-no-audit.png',full_page=True)

    def test_chg05_ca05_manual_rules_docs_and_history(self):
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function("selectedHTTP?.path==='/api/v1/motor/regras'")
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertEqual(self.page.locator('#flow-blocks .flow-block').evaluate_all('(els)=>els.map(e=>e.dataset.step)'),[])
        self.assertFalse(self.page.locator('#retention').is_visible())
        self.assertFalse(self.page.evaluate('selectedHTTP.response.auditoria.registrada'))
        self.page.get_by_role('button',name='Fechar ferramenta',exact=True).click()
        history=self.page.evaluate('state.history.length')
        self.page.locator('#endpoint-path').click()
        self.page.locator('.api-doc-intro').wait_for()
        self.assertIn('Consulta técnica: não gera evidência regulatória.',self.page.locator('#inspector-content').inner_text())
        self.page.keyboard.press('Escape')
        close_options(self.page)
        self.page.get_by_role('button',name='Ampliar Response',exact=True).click()
        self.assertFalse(json.loads(self.page.locator('.inspector-json').inner_text())['auditoria']['registrada'])
        self.page.keyboard.press('Escape')
        open_history(self.page)
        self.page.locator('#history-list button').filter(has_text='/api/v1/motor/regras').first.click()
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.assertEqual(self.page.locator('[data-step=AUDITORIA]').count(),0)
        self.assertEqual(self.page.evaluate('state.history.length'),history)
        self.assertEqual(self.proofs(),[])
        self.page.screenshot(path='artifacts/browser/chg05-manual-rules-no-audit.png',full_page=True)

    def test_chg05_ca06_late_boot_preserves_presenter_action(self):
        delayed=[]
        def hold(route):delayed.append((route,route.fetch()))
        self.page.route('**/api/v1/contas',hold)
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('state.session!==null')
        self.page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
        self.assertTrue(delayed)
        generation=self.page.evaluate('flowContext.id')
        delayed[0][0].fulfill(response=delayed[0][1])
        self.settled()
        self.assertEqual(self.page.evaluate('flowContext.id'),generation)
        self.assertEqual(self.page.evaluate('state.screen'),'desktop')
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.locator('[data-step=AUDITORIA]').count(),0)
        self.assertEqual(self.page.evaluate('state.history.length'),0)
        self.assertEqual(self.proofs(),[])


if __name__=='__main__':unittest.main()
