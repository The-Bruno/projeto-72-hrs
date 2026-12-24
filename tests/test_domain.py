"""BDD do domínio: banco e cálculos reais, sem mock do motor nem dependência HTTP."""
import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core import Context, Core, DomainError, Outcome, semantic_catalog
from app.finance import calendar_add, cents, policy_metrics, schedule
from app.storage.database import PRODUCTS, RULES, Store, canonical, row, rows


class DomainAcceptance(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.now=datetime(2026,12,24,12,tzinfo=timezone.utc)
        self.store=Store(Path(self.directory.name)/'test.db',clock=lambda:self.now)
        self.core=Core(self.store)
        self.ctx=Context(self.store,account='ACC-02')

    def tearDown(self):
        self.directory.cleanup()

    def authorize(self,ctx=None,all_offers=False):
        ctx=ctx or self.ctx
        with self.store.transaction() as db:
            if self.core.consent(db,ctx)['versao']==0:self.core.save_consent(db,ctx,True,0)
            if all_offers:self.core.save_preferences(db,ctx,dict(versao_esperada=self.core.preferences(db,ctx)['versao'],texto_versao='OFERTAS-1',modalidades={p:True for p in PRODUCTS},ofertas_credito_pix=True))

    def panel(self,ctx=None):
        ctx=ctx or self.ctx
        self.authorize(ctx)
        with self.store.connect() as db:sources={f:self.core.source(db,ctx,f) for f in ['CORE_BANESTES','OPEN_FINANCE','SCR_BACEN']}
        return self.core.pipeline(ctx,sources)

    def simulate(self,product='CREDITO_PESSOAL',value=1000,n=12,ctx=None):
        ctx=ctx or self.ctx
        p=self.panel(ctx)
        with self.store.transaction() as db:
            self.core.governance(db,ctx,product,'SOLICITACAO_CLIENTE')
            return self.core.simulation(db,ctx,dict(modalidade=product,valor_brl=value,prazo_meses=n,canal='SOLICITACAO_CLIENTE'),p)

    def test_ca02_ca11_ca13_three_seeds_medallion_dedupe(self):
        """Dadas três contas, quando consolidar três fontes, então não duplicar contratos."""
        for key,index,total,payment,flag in [('ACC-01',45,48000,1800,'ALTA'),('ACC-02',10,9000,600,'BAIXA'),('ACC-03',4,6000,320,'BAIXA')]:
            with self.subTest(conta=key):
                ctx=Context(self.store,account=key);p=self.panel(ctx)
                self.assertEqual(p['divida_total_consolidada_brl'],total);self.assertEqual(p['parcela_mensal_consolidada_brl'],payment)
                self.assertEqual(p['indice_comprometimento_renda_pct'],index);self.assertEqual(p['flag_vulnerabilidade_semantica'],flag)
                self.assertEqual(len(p['contratos']),2);self.assertEqual(len(p['evolucao_mensal']),12)
                self.assertEqual(ctx.arch['silver']['duplicatas_atuais_removidas'],1)
                with self.store.connect() as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM datalake_bronze_raw WHERE execucao_id=?',(p['execucao_id'],)).fetchone()[0],3)
                    self.assertEqual(db.execute('SELECT count(*) FROM datalake_silver_dividas WHERE execucao_id=?',(p['execucao_id'],)).fetchone()[0],12)
                    self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_ca03_ca04_preferences_no_preselection_versions(self):
        """Dado primeiro acesso, quando salvar e revogar, então preservar versões e isolamento."""
        with self.store.transaction() as db:
            p=self.core.preferences(db,self.ctx);self.assertFalse(any(p['modalidades'].values()))
            body=dict(versao_esperada=0,texto_versao='OFERTAS-1',modalidades={k:False for k in PRODUCTS},ofertas_credito_pix=False)
            self.core.save_preferences(db,self.ctx,body)
            body.update(versao_esperada=1,ofertas_credito_pix=True);self.core.save_preferences(db,self.ctx,body)
            self.assertEqual(self.core.preferences(db,self.ctx)['versao'],2)
            self.assertEqual(self.core.preferences(db,Context(self.store,account='ACC-03'))['versao'],0)
            self.assertEqual(db.execute('SELECT count(*) FROM consentimentos_ofertas').fetchone()[0],2)
            with self.assertRaises(DomainError):self.core.save_preferences(db,self.ctx,body)

    def test_ca10_revocation_blocks_sources_and_cached_data(self):
        self.panel()
        with self.store.transaction() as db:self.core.save_consent(db,self.ctx,False,1,True)
        with self.store.connect() as db:
            for fn in [lambda:self.core.source(db,self.ctx,'OPEN_FINANCE'),lambda:self.core.cached_panel(db,self.ctx)]:
                with self.assertRaises(DomainError) as failure:fn()
                self.assertEqual(failure.exception.status,403)

    def test_ca11_source_failure_does_not_publish_gold(self):
        self.authorize();self.store.failed_sources={'SCR_BACEN'}
        with self.store.connect() as db:
            with self.assertRaises(DomainError):self.core.source(db,self.ctx,'SCR_BACEN')
            self.assertEqual(db.execute('SELECT count(*) FROM semantic_painel_dividas').fetchone()[0],0)

    def test_ca12_multi_consumer_same_gold_and_catalog(self):
        p=self.panel()
        for consumer in ['APP_PF_BANESTES','MOTOR_CREDITO_RISCO','CRM_OFERTAS_602']:
            ctx=Context(self.store,account='ACC-02');ctx.consumer=consumer
            with self.store.connect() as db:cached=self.core.cached_panel(db,ctx)
            self.assertEqual(cached,p)
        self.assertEqual(len(semantic_catalog()['metricas']),6)

    def test_ca11_failed_attempt_preserves_bronze_and_invalidates_current_cache(self):
        self.panel()
        with self.store.connect() as db:sources={f:self.core.source(db,self.ctx,f) for f in ['CORE_BANESTES','OPEN_FINANCE','SCR_BACEN']}
        sources['OPEN_FINANCE']['contratos'][0]['currency']='USD'
        with self.assertRaises(DomainError):self.core.pipeline(self.ctx,sources)
        with self.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM semantic_painel_dividas').fetchone()[0],1)
            self.assertEqual(db.execute("SELECT count(*) FROM pipeline_execucoes WHERE status='FALHOU'").fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM datalake_bronze_raw').fetchone()[0],6)
            self.assertIsNone(self.core.cached_panel(db,self.ctx))
        self.assertEqual(self.ctx.arch['completude'],'FALHOU')

    def test_ca15_boundaries_exact_and_no_gap(self):
        for income,payment,delay,flag in [(100000,30000,0,'BAIXA'),(100000,30001,0,'MODERADA'),(100000,35000,0,'MODERADA'),(100000,35001,0,'ALTA'),(80000,20000,30,'BAIXA'),(80000,20001,0,'ALTA'),(80000,10000,31,'ALTA')]:
            with self.subTest(income=income,payment=payment,delay=delay):self.assertEqual(policy_metrics(income,payment,delay,RULES)['flag'],flag)
        with self.assertRaises(ValueError):policy_metrics(0,0,0,RULES)

    def test_ca14_ca17_seven_products_times_three_profiles(self):
        """Dadas sete modalidades e três contas, quando simular, então calcular risco/fit real."""
        for account in ['ACC-01','ACC-02','ACC-03']:
            for product in PRODUCTS:
                with self.subTest(conta=account,produto=product):
                    ctx=Context(self.store,account=account);r=self.simulate(product,1000,12,ctx)
                    self.assertEqual([n['no'] for n in ctx.motor['trilha_arvore'][:3]],['N1_GOVERNANCA','N2_VULNERABILIDADE','N3_FIT'])
                    self.assertEqual(r.status,403 if account=='ACC-01' else 200)
                    if account=='ACC-03' and product=='CREDITO_PESSOAL':self.assertTrue(r.data['exige_ciencia_alerta'])

    def test_ca16_prospective_denial_does_not_create_contract(self):
        ctx=Context(self.store,account='ACC-03');r=self.simulate(value=100000,ctx=ctx)
        self.assertEqual(r.status,422);self.assertEqual(r.data['parcela_maxima_segura'],2480)
        self.assertGreater(r.data['depois']['indice_comprometimento_renda_pct'],35)
        with self.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM contratos_credito WHERE conta_id=?',('ACC-03',)).fetchone()[0],2)

    def test_ca16_exact_safe_amount_and_minimum(self):
        p=self.panel()
        with self.store.connect() as db:
            self.core.governance(db,self.ctx,'CONSIGNADO','SOLICITACAO_CLIENTE')
            self.assertIsNone(self.core.evaluate(db,self.ctx,'CONSIGNADO',p,150000))
            self.assertEqual(self.core.evaluate(db,self.ctx,'CONSIGNADO',p,150001)[2],422)
        self.assertEqual(policy_metrics(80000,10000,0,RULES)['margem_centavos'],10000)

    def test_ca15_moderate_and_ca17_sem_fit(self):
        p=self.panel();p['flag_vulnerabilidade_semantica']='MODERADA'
        with self.store.connect() as db:
            for product in PRODUCTS:
                self.core.governance(db,self.ctx,product,'SOLICITACAO_CLIENTE')
                result=self.core.evaluate(db,self.ctx,product,p)
                self.assertEqual(result is None,product in ['CONSIGNADO','SAQUE_FGTS'])
        with self.store.transaction() as db:db.execute('UPDATE contas SET elegibilidades_json=? WHERE sessao_id=? AND conta_id=?',('{}',self.ctx.session,self.ctx.account))
        r=self.simulate();self.assertEqual(r.code,'PRODUTO_SEM_FIT')

    def test_ca09_offer_requires_optin_not_voluntary_credit(self):
        self.authorize()
        with self.store.connect() as db:
            with self.assertRaises(DomainError):self.core.governance(db,self.ctx,'CREDITO_PESSOAL','OFERTA_ATIVA')
            self.core.governance(db,self.ctx,'CREDITO_PESSOAL','SOLICITACAO_CLIENTE')
        self.assertEqual(self.simulate().status,200)

    def test_ca17_contract_and_installments(self):
        s=self.simulate();p=self.panel()
        with self.store.transaction() as db:
            self.core.governance(db,self.ctx,'CREDITO_PESSOAL','SOLICITACAO_CLIENTE')
            c=self.core.contract(db,self.ctx,dict(simulacao_id=s.data['simulacao_id'],aceito_condicoes=True),p)
            parcels=rows(db,'SELECT * FROM parcelas_credito WHERE contrato_id=?',(c['contrato_id'],))
            self.assertEqual(len(parcels),12);self.assertEqual(sum(r['amortizacao_centavos'] for r in parcels),100000)
            self.assertEqual(parcels[-1]['saldo_apos_centavos'],0)
            self.assertEqual(self.core.account(db,self.ctx)['saldo_centavos'],420000)

    def test_ca18_expired_or_consumed_simulation(self):
        s=self.simulate();self.now+=timedelta(minutes=11)
        with self.store.connect() as db:
            with self.assertRaises(DomainError) as failure:self.core.get_simulation(db,self.ctx,s.data['simulacao_id'])
            self.assertEqual(failure.exception.code,'SIMULACAO_EXPIRADA')

    def test_ca19_ca20_external_debt_revalidates_old_simulation(self):
        s=self.simulate()
        with self.store.transaction() as db:self.core.create_contract(db,self.ctx,'CREDITO_PESSOAL',2400000,schedule(2400000,0,12,self.now),'0','SICOOB')
        p=self.panel();self.assertEqual(p['divida_total_consolidada_brl'],33000);self.assertEqual(p['parcela_mensal_consolidada_brl'],2600)
        self.assertEqual(p['flag_vulnerabilidade_semantica'],'ALTA');self.assertEqual(len(p['contratos']),3)
        with self.store.transaction() as db:
            self.core.governance(db,self.ctx,'CREDITO_PESSOAL','SOLICITACAO_CLIENTE')
            with self.assertRaises(DomainError) as failure:self.core.contract(db,self.ctx,dict(simulacao_id=s.data['simulacao_id'],aceito_condicoes=True),p)
            self.assertEqual(failure.exception.code,'VULNERABILIDADE_ALTA')

    def test_ca21_hash_triggers_and_leap_day(self):
        with self.store.transaction() as db:
            _,result=self.ctx.finish(db,'CONSENTIMENTO_TESTE',Outcome({'ficticio':True}))
            saved=row(db,'SELECT * FROM audit_evidencias')
        self.assertEqual(hashlib.sha256(saved['documento_canonico_json'].encode()).hexdigest(),result['auditoria']['hash_sha256'])
        for command in ['UPDATE audit_evidencias SET acao=acao','DELETE FROM audit_evidencias']:
            with self.store.transaction() as db:
                with self.assertRaises(sqlite3.IntegrityError):db.execute(command)
        leap=datetime(2024,2,29,tzinfo=timezone.utc);self.assertEqual(calendar_add(leap,years=5).date().isoformat(),'2029-02-28')

    def test_ca24_reset_preserves_evidence_and_history(self):
        with self.store.transaction() as db:
            self.ctx.finish(db,'DEMO_ANTES_RESET',{'ok':True});db.execute('UPDATE demo_sessoes SET ativa=0');new=self.store.seed_session(db)
            self.assertNotEqual(new,self.ctx.session);self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM contas').fetchone()[0],6)

    def test_ca26_consistent_backup_restoration(self):
        self.store.backup_path=Path(self.directory.name)/'drive'/ 'backup.db'
        with self.store.transaction() as db:self.ctx.finish(db,'PERSISTENCIA_TESTE',{'ok':True})
        self.store.backup();self.assertEqual(self.store.backup_status,'SALVO')
        with closing(sqlite3.connect(self.store.backup_path)) as db:self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0],1)

    def test_financial_schedule_exact_and_reproducible(self):
        for product,(_,rate,minimum,maximum,_,_) in PRODUCTS.items():
            for term in [minimum,maximum]:
                cron=schedule(123456,rate,term,self.now)
                self.assertEqual(sum(r['amortizacao_centavos'] for r in cron),123456)
                self.assertEqual(cron[-1]['saldo_apos_centavos'],0)
                self.assertTrue(all(r['valor_centavos']==r['amortizacao_centavos']+r['juros_centavos'] for r in cron))
        self.assertEqual(cents('0.01'),1)
        with self.assertRaises(ValueError):cents('0.001')


if __name__=='__main__':unittest.main()
