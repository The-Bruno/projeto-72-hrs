"""CHG-28: prova por procedimento, prazos SCR, legado e atualização Colab."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

from tests import test_acceptance_sdd as helpers

ROOT = Path(__file__).resolve().parents[1]


class EvidenciasObrigatorias(unittest.TestCase):
    setUp = helpers.HttpAcceptance.setUp
    tearDown = helpers.HttpAcceptance.tearDown
    call = helpers.HttpAcceptance.call
    consent = helpers.HttpAcceptance.consent
    preferences = helpers.HttpAcceptance.preferences
    simulate = helpers.HttpAcceptance.simulate
    pix = helpers.HttpAcceptance.pix

    def proofs(self):
        with self.app.state.store.connect() as db:
            return [dict(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')]

    def panel(self, force=False):
        return self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES' + ('&reprocessar=true' if force else ''))

    def test_ca78_01_accesses_do_not_create_proof(self):
        for path, method, body in [('/api/v1/sessao/entrar','POST',{'conta_id':'ACC-02'}),
            ('/api/v1/consentimentos/ofertas/ACC-02','GET',None),
            ('/api/v1/consentimentos/open-finance/ACC-02','GET',None),
            ('/api/v1/emprestimos/ACC-02','GET',None),
            ('/api/v1/auditoria/evidencias','GET',None),
            ('/api/v1/motor/regras','GET',None),('/api/v1/contas','GET',None)]:
            audit=self.call(path,method,body).json()['auditoria']
            self.assertFalse(audit['aplicavel'],path);self.assertFalse(audit['registrada'],path)
            self.assertIsNone(audit['retencao_efetiva_ate'])
        self.assertEqual(self.proofs(),[])

    def test_ca78_02_choices_are_versioned_and_conflict_is_not_a_choice(self):
        saved=self.preferences(False);self.assertEqual(saved.status_code,200)
        self.assertTrue(saved.json()['auditoria']['registrada'])
        self.assertEqual(saved.json()['auditoria']['fundamentos'][0]['norma'],'BCB 602/2026')
        before=self.proofs();self.assertEqual(self.preferences().status_code,409)
        self.call('/api/v1/consentimentos/ofertas/ACC-02')
        self.assertEqual(self.proofs(),before)
        self.consent()
        revoked=self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1','DELETE')
        self.assertTrue(revoked.json()['auditoria']['registrada'])

    def test_ca78_03_real_offer_refusal_and_technical_validation(self):
        denied=self.call('/api/v1/ofertas/disparar','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL'))
        self.assertEqual(denied.status_code,403,denied.text)
        self.assertTrue(denied.json()['auditoria']['registrada'])
        before=self.proofs()
        invalid=self.call('/api/v1/emprestimos/simular','POST',{'valor_brl':True})
        self.assertEqual(invalid.status_code,422);self.assertFalse(invalid.json()['auditoria']['aplicavel'])
        self.assertEqual(self.proofs(),before)

    def test_ca78_04_panel_cache_and_distinct_assessments(self):
        self.consent();first=self.panel();self.assertEqual(first.status_code,200,first.text)
        before=self.proofs();again=self.panel()
        self.assertEqual(self.proofs(),before)
        self.assertFalse(again.json()['auditoria']['registrada'])
        self.assertEqual(first.json()['auditoria']['evidencia_id'],again.json()['auditoria']['evidencia_id'])
        for amount in (1000,100000):
            result=self.simulate(amount);self.assertEqual(result.status_code,200,result.text)
            self.assertTrue(result.json()['auditoria']['registrada'])
            self.assertEqual(result.json()['dados']['aprovada'],amount==1000)
        docs=[json.loads(p['documento_canonico_json']) for p in self.proofs()]
        self.assertEqual(len({d['procedimento_id'] for d in docs}),len(docs))

    def test_ca78_05_scr_last_query_and_retry_preserve_original(self):
        from app.infrastructure.audit.evidencias import registrar_consulta_scr
        from app.infrastructure.http.context import Context
        saved=self.consent().json();consent=saved['dados']['consentimento_id']
        proof_id=saved['auditoria']['evidencia_id'];original=self.proofs()[0]
        for date in (datetime(2032,2,29,tzinfo=timezone.utc),datetime(2033,3,1,tzinfo=timezone.utc)):
            with patch('app.infrastructure.audit.evidencias.utcnow',return_value=date):
                result=self.client.get('/external/scr/v1/clientes/ACC-02/operacoes',headers=self.headers|{'X-Consentimento-ID':consent})
                self.assertEqual(result.status_code,200,result.text)
                self.assertFalse(result.json()['auditoria']['registrada'])
        with self.app.state.store.connect() as db:
            rows=[dict(r) for r in db.execute('SELECT * FROM audit_marcos_retencao')]
            self.assertEqual(len(rows),2)
            from app.infrastructure.persistence.database import canonical
            for marker in rows:
                self.assertEqual(hashlib.sha256(canonical({k:v for k,v in marker.items() if k!='hash_sha256'}).encode()).hexdigest(),marker['hash_sha256'])
        ctx=Context(self.app.state.store,self.session,'ACC-02');ctx.scr_autorizacao_id=consent;ctx.call_id=rows[-1]['procedimento_id']
        with self.app.state.store.transaction() as db:
            registrar_consulta_scr(db,ctx)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_marcos_retencao').fetchone()[0],2)
        audit=self.call('/api/v1/auditoria/evidencias').json()['dados']['itens'][0]
        self.assertEqual(audit['evidencia_id'],proof_id)
        self.assertEqual(datetime.fromisoformat(audit['retencao_efetiva_ate'].replace('Z','+00:00')),datetime(2038,3,1,tzinfo=timezone.utc))
        self.assertEqual(self.proofs()[0],original)
        self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1','DELETE')
        refused=self.client.get('/external/scr/v1/clientes/ACC-02/operacoes',headers=self.headers|{'X-Consentimento-ID':consent})
        self.assertEqual(refused.status_code,403)
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_marcos_retencao').fetchone()[0],2)

    def test_ca78_06_balance_is_financial_without_regulatory_copy(self):
        query=self.pix();self.call(f'/api/v1/pix/{query}/formas-pagamento')
        self.assertEqual(self.proofs(),[])
        body=dict(conta_id='ACC-02',consulta_id=query,forma_pagamento='SALDO',tipo_pix='IMEDIATO')
        first=self.call('/api/v1/pix/confirmar','POST',body,'chg28-saldo')
        self.assertEqual(first.status_code,201,first.text)
        self.assertFalse(first.json()['auditoria']['aplicavel'])
        self.assertEqual(first.json(),self.call('/api/v1/pix/confirmar','POST',body,'chg28-saldo').json())
        self.assertEqual(self.proofs(),[])
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_transacoes').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM idempotencia_requisicoes').fetchone()[0],1)

    def test_ca79_01_metadata_and_no_synthetic_flow_cards(self):
        self.consent();self.panel();again=self.panel().json()
        self.assertTrue(again['auditoria']['aplicavel']);self.assertFalse(again['auditoria']['registrada'])
        self.assertTrue(again['auditoria']['fundamentos'])
        source=(ROOT/'app/static/js/app.js').read_text(encoding='utf-8')
        self.assertIn("$('#retention').hidden=!audit?.aplicavel",source)
        self.assertIn('Evidência vinculada',source)
        for proof in self.proofs():
            document=json.loads(proof['documento_canonico_json'])
            self.assertNotIn('trace',document);self.assertNotIn('comprovante',proof['documento_canonico_json'])

    def test_ca79_02_required_audit_failure_rolls_back(self):
        # Garante rollback de consentimento quando a prova obrigatória não pode ser gravada.
        with self.app.state.store.transaction() as db:
            db.execute("CREATE TRIGGER fail_proof BEFORE INSERT ON audit_evidencias BEGIN SELECT RAISE(ABORT,'outage'); END")
        result=self.preferences();self.assertEqual(result.status_code,503,result.text)
        self.assertFalse(result.json()['auditoria']['registrada'])
        self.assertTrue(result.json()['auditoria']['aplicavel'])
        self.assertEqual(self.call('/api/v1/consentimentos/ofertas/ACC-02').json()['dados']['versao'],0)
        self.assertEqual(self.proofs(),[])
        # Ler/entrar continua funcionando sob falha apenas da auditoria, sem remover a exclusão.
        result=self.call('/api/v1/sessao/entrar','POST',{'conta_id':'ACC-02'})
        self.assertEqual(result.status_code,200,result.text)

    def test_ca79_03_migration_preserves_historical_proof_and_markers_immutable(self):
        self.consent();self.panel();before=self.proofs()
        with self.app.state.store.transaction() as db:
            for sql in ['UPDATE audit_marcos_retencao SET tipo_marco=tipo_marco','DELETE FROM audit_marcos_retencao']:
                with self.assertRaises(sqlite3.IntegrityError):db.execute(sql)
        from app.infrastructure.persistence.database import Store
        restored=Store(self.app.state.store.path)
        with restored.connect() as db:
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')],before)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
        # Uma base v5 de verdade recebe apenas a nova estrutura, mantendo seus documentos.
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'legacy.db'
            with self.app.state.store.connect() as source,closing(sqlite3.connect(path)) as target:source.backup(target)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('DROP TABLE audit_marcos_retencao');db.execute('DELETE FROM schema_migrations WHERE versao=6')
            upgraded=Store(path)
            with upgraded.connect() as db:
                self.assertEqual([dict(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')],before)
                self.assertEqual(db.execute('SELECT MAX(versao) FROM schema_migrations').fetchone()[0],6)
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_ca79_02_technical_conflict_preserves_real_evaluation(self):
        from app.shared.errors import DomainError
        self.consent()
        async def conflict(ctx, body):
            raise DomainError(409,'VERSAO_CONCORRENTE','Fixture: revisão alterada após a avaliação.')
        with patch.object(self.app.state.services.operacoes,'registrar_simulacao',side_effect=conflict):
            result=self.simulate()
        self.assertEqual(result.status_code,409,result.text)
        self.assertNotEqual(result.json()['motor_decisao']['resultado'],'NEGADO')
        self.assertFalse(result.json()['auditoria']['registrada'])
        proofs=self.proofs()
        self.assertTrue(any(p['acao']=='MOTOR_AVALIADO' for p in proofs))
        self.assertFalse(any(p['acao']=='CREDITO_SIMULADO_NEGADO' for p in proofs))

    def test_ca79_04_dates_hashes_and_openapi(self):
        from app.shared.finance import calendar_add
        self.assertEqual(calendar_add(datetime(2032,2,29,tzinfo=timezone.utc),years=5).date().isoformat(),'2037-02-28')
        self.preferences();self.consent();self.panel()
        for proof in self.proofs():
            self.assertEqual(hashlib.sha256(proof['documento_canonico_json'].encode()).hexdigest(),proof['hash_sha256'])
        schema=self.call('/openapi.json').json()
        from openapi_spec_validator import validate
        validate(schema);self.assertEqual(schema['openapi'],'3.0.3')
        self.assertTrue({'fundamentos','marco_retencao','retencao_efetiva_ate'} <= schema['components']['schemas']['Audit']['properties'].keys())

    def test_ca80_01_notebook_update_guard_and_inline(self):
        notebook=json.loads((ROOT/'colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
        codes=[''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
        for cell,source in zip((c for c in notebook['cells'] if c['cell_type']=='code'),codes):
            ast.parse(source);self.assertIsNone(cell['execution_count']);self.assertEqual(cell['outputs'],[])
        self.assertIn('https://github.com/jorgyan-lab/desafio-72-hrs-v2.git',codes[0])
        self.assertIn("'--ff-only'",codes[0]);self.assertIn("'main'",codes[0])
        # A guarda roda antes de pull/importar aplicação, protegendo o servidor antigo.
        tree=ast.parse(codes[0]);guard=next(n for n in tree.body if isinstance(n,ast.If) and 'sys.modules' in ast.unparse(n.test))
        import sys
        with self.assertRaisesRegex(RuntimeError,'Reiniciar sessão'):
            exec(compile(ast.Module(body=[guard],type_ignores=[]),'<guard>','exec'),{'sys':sys})
        response=self.call('/');self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertIn('data:image/',response.text)

    def test_ca80_02_publication_preconditions_and_private_exclusions(self):
        # Precondições locais. Push/SHA remoto são um gate de entrega, não simulados neste teste.
        ignored=(ROOT/'.gitignore').read_text(encoding='utf-8')
        for value in ['material-apoio/','AGENTS.md','*.db','.venv/']:self.assertIn(value,ignored)
        from subprocess import run
        result=run(['git','ls-files','AGENTS.md','material-apoio/'],cwd=ROOT,capture_output=True,text=True,check=True)
        self.assertEqual(result.stdout.strip(),'')
        remote=run(['git','remote','get-url','origin'],cwd=ROOT,capture_output=True,text=True,check=True)
        self.assertEqual(remote.stdout.strip(),'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git')


class AuditBrowser(unittest.TestCase):
    def test_ca79_browser_access_no_badge_choice_badge(self):
        from tests import test_browser as helpers_browser
        helper=helpers_browser.BrowserAcceptance();helper.setUp()
        try:
            page=helper.page
            page.get_by_role('button',name='Entrar',exact=True).click()
            page.locator('#offer-notice:visible').wait_for()
            page.wait_for_function('selectedHTTP?.response?.meta?.conta_id === "ACC-01"')
            self.assertFalse(page.locator('#retention').is_visible())
            self.assertFalse(page.evaluate('selectedHTTP.response.auditoria.aplicavel'))
            page.screenshot(path='artifacts/browser/chg28-entry-no-audit.png',full_page=True)
            page.locator('#offer-notice-continue').click()
            page.get_by_role('button',name='Salvar minhas escolhas',exact=True).click()
            page.wait_for_function('selectedHTTP?.response?.auditoria?.registrada===true')
            self.assertTrue(page.locator('#retention').is_visible())
            self.assertIn('BCB 602',page.locator('#retention').get_attribute('title'))
            page.screenshot(path='artifacts/browser/chg28-audit-choice.png',full_page=True)
        finally:
            try:helper.tearDown()
            finally:helper.doCleanups()
