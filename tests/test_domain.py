"""BDD preservados: jornadas usam TCP; limites matemáticos e ETL têm testes unitários."""
import hashlib,json,sqlite3,unittest
from contextlib import closing
from datetime import datetime,timedelta,timezone
from pathlib import Path
from app.services.context import Context,Outcome
from app.shared.errors import DomainError
from app.modules.painel_dividas.catalog import semantic_catalog
from app.modules.painel_dividas.pipeline import Pipeline
from app.modules.motor_credito.decision import DecisionEngine
from app.modules.motor_credito import repository as motor_repo
from app.modules.consentimentos.service import ServicoConsentimentos
from app.modules.operacoes_bancarias.service import ServicoOperacoes
from app.shared.finance import calendar_add,cents,policy_metrics,schedule
from app.storage.database import PRODUCTS,RULES,canonical,row,rows
from tests import test_acceptance_sdd as api_helpers

class DomainAcceptance(unittest.TestCase):
    call=api_helpers.HttpAcceptance.call
    def setUp(self):
        api_helpers.HttpAcceptance.setUp(self)
        self.directory=self.temp;self.store=self.app.state.store
        self.ctx=Context(self.store,account='ACC-02')
        self.consents=ServicoConsentimentos(self.store,self.app.state.transport)
        self.financial=ServicoOperacoes(self.store,self.app.state.transport)
        self.engine=DecisionEngine()
    tearDown=api_helpers.HttpAcceptance.tearDown

    def authorize(self,ctx=None,all_offers=False):
        ctx=ctx or self.ctx;self.headers['X-Conta-ID']=ctx.account
        current=self.call(f'/api/v1/consentimentos/open-finance/{ctx.account}').json()['dados']
        if current['versao']==0:self.call(f'/api/v1/consentimentos/open-finance/{ctx.account}','POST',{'autorizar':True,'versao_esperada':0})
        if all_offers:
            preferences=self.call(f'/api/v1/consentimentos/ofertas/{ctx.account}').json()['dados']
            self.call(f'/api/v1/consentimentos/ofertas/{ctx.account}','PUT',dict(versao_esperada=preferences['versao'],modalidades={p:True for p in PRODUCTS},ofertas_credito_pix=True))

    def panel(self,ctx=None):
        ctx=ctx or self.ctx;self.authorize(ctx)
        result=self.call(f'/api/v1/capacidades/painel-dividas/{ctx.account}?consumidor=APP_PF_BANESTES')
        self.assertEqual(result.status_code,200,result.text)
        ctx.arch=result.json()['arquitetura_dados']
        return result.json()['dados']

    def simulate(self,product='CREDITO_PESSOAL',value=1000,n=12,ctx=None):
        ctx=ctx or self.ctx;self.authorize(ctx)
        result=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id=ctx.account,modalidade=product,valor_brl=value,prazo_meses=n,canal='SOLICITACAO_CLIENTE'))
        self.assertEqual(result.status_code,200,result.text)
        ctx.motor=result.json()['motor_decisao'];ctx.arch=result.json()['arquitetura_dados']
        return Outcome(result.json()['dados'],result.status_code)

    def prepare_engine(self,db,ctx,product,channel):
        ctx.contexto_conta=self.financial.account(db,ctx)
        version,_=motor_repo.regras(db)
        ctx.motor=dict(aplicavel=True,resultado='NAO_CONCLUIDA',regras_versao=version,fit_versao='FIT-DEMO-1',produto_versao='PROD-1',canal=channel,flag_vulnerabilidade=None,fit_produto=None,
            trilha_arvore=[dict(ordem=i,no=no,status='PASSOU' if i==1 else 'NAO_AVALIADO') for i,no in enumerate(['N1_GOVERNANCA','N2_VULNERABILIDADE','N3_FIT'],1)],prospectiva={'aplicavel':False})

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
            p=self.consents.preferences(db,self.ctx);self.assertFalse(any(p['modalidades'].values()))
            body=dict(versao_esperada=0,texto_versao='OFERTAS-1',modalidades={k:False for k in PRODUCTS},ofertas_credito_pix=False)
            self.consents.save_preferences(db,self.ctx,body)
            body.update(versao_esperada=1,ofertas_credito_pix=True);self.consents.save_preferences(db,self.ctx,body)
            self.assertEqual(self.consents.preferences(db,self.ctx)['versao'],2)
            self.assertEqual(self.consents.preferences(db,Context(self.store,account='ACC-03'))['versao'],0)
            self.assertEqual(db.execute('SELECT count(*) FROM consentimentos_ofertas').fetchone()[0],2)
            with self.assertRaises(DomainError):self.consents.save_preferences(db,self.ctx,body)


    def test_ca10_revocation_blocks_sources_and_cached_data(self):
        self.panel()
        self.assertEqual(self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1','DELETE').status_code,200)
        for route in ['/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES','/external/open-finance/v1/contas/ACC-02/contratos']:
            self.assertEqual(self.call(route).status_code,403)

    def test_ca11_source_failure_does_not_publish_gold(self):
        self.authorize();self.store.failed_sources={'SCR_BACEN'}
        self.assertEqual(self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES').status_code,503)
        with self.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM semantic_painel_dividas').fetchone()[0],0)

    def test_ca12_multi_consumer_same_gold_and_catalog(self):
        panel=self.panel()
        for consumer in ['APP_PF_BANESTES','MOTOR_CREDITO_RISCO','CRM_OFERTAS_602']:
            result=self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor='+consumer)
            self.assertEqual(result.json()['dados'],panel)
        self.assertEqual(len(semantic_catalog()['metricas']),6)

    def test_ca11_failed_attempt_preserves_bronze_and_invalidates_current_cache(self):
        self.panel();ctx=self.ctx
        with self.store.connect() as db:
            sources={r['fonte']:json.loads(r['payload_json']) for r in db.execute('SELECT * FROM datalake_bronze_raw')}
            ctx.autorizacao=self.consents.consent(db,ctx,True)
            ctx.contexto_conta=self.financial.account(db,ctx)|dict(revisao_dados=ctx.revisao(db))
            ctx.regras_versao,ctx.regras=motor_repo.regras(db)
        sources['OPEN_FINANCE']['contratos'][0]['currency']='USD'
        pipeline=Pipeline(self.store)
        with self.assertRaises(DomainError):pipeline.pipeline(ctx,sources)
        with self.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM semantic_painel_dividas').fetchone()[0],1)
            self.assertEqual(db.execute("SELECT count(*) FROM pipeline_execucoes WHERE status='FALHOU'").fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM datalake_bronze_raw').fetchone()[0],6)
            self.assertIsNone(pipeline.cached_panel(db,ctx))
        self.assertEqual(ctx.arch['completude'],'FALHOU')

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
                    self.assertEqual(r.status,200)
                    self.assertEqual(r.data['aprovada'],account!='ACC-01')
                    if account=='ACC-01':self.assertEqual(r.data['motivos'][0]['codigo'],'VULNERABILIDADE_ALTA')
                    if account=='ACC-03' and product=='CREDITO_PESSOAL':self.assertTrue(r.data['exige_ciencia_alerta'])


    def test_ca16_prospective_denial_does_not_create_contract(self):
        ctx=Context(self.store,account='ACC-03');r=self.simulate(value=100000,ctx=ctx)
        self.assertEqual(r.status,200);self.assertFalse(r.data['aprovada']);self.assertEqual(r.data['parcela_maxima_segura'],2480)
        self.assertGreater(r.data['depois']['indice_comprometimento_renda_pct'],35)
        with self.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM contratos_credito WHERE conta_id=?',('ACC-03',)).fetchone()[0],2)


    def test_ca16_exact_safe_amount_and_minimum(self):
        p=self.panel()
        with self.store.connect() as db:
            self.prepare_engine(db,self.ctx,'CONSIGNADO','SOLICITACAO_CLIENTE')
            self.assertTrue(self.engine.evaluate(db,self.ctx,'CONSIGNADO',p,150000).aprovada)
            denied=self.engine.evaluate(db,self.ctx,'CONSIGNADO',p,150001)
            self.assertFalse(denied.aprovada)
            self.assertEqual(denied.motivos[0].codigo,'PRO_FORMA_EXCEDE_CAPACIDADE')
        self.assertEqual(policy_metrics(80000,10000,0,RULES)['margem_centavos'],10000)


    def test_ca15_moderate_and_ca17_sem_fit(self):
        p=self.panel();p['flag_vulnerabilidade_semantica']='MODERADA'
        with self.store.connect() as db:
            for product in PRODUCTS:
                self.prepare_engine(db,self.ctx,product,'SOLICITACAO_CLIENTE')
                result=self.engine.evaluate(db,self.ctx,product,p)
                self.assertEqual(result.aprovada,product in ['CONSIGNADO','SAQUE_FGTS'])
        with self.store.transaction() as db:db.execute('UPDATE contas SET elegibilidades_json=? WHERE sessao_id=? AND conta_id=?',('{}',self.ctx.session,self.ctx.account))
        r=self.simulate();self.assertFalse(r.data['aprovada']);self.assertEqual(r.data['motivos'][0]['codigo'],'PRODUTO_SEM_FIT')


    def test_ca09_offer_requires_optin_not_voluntary_credit(self):
        self.authorize()
        self.assertEqual(self.call('/api/v1/ofertas/disparar','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL')).status_code,403)
        self.assertTrue(self.simulate().data['aprovada'])

    def test_ca17_contract_and_installments(self):
        simulation=self.simulate()
        result=self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=simulation.data['simulacao_id'],aceito_condicoes=True),'domain-contract')
        self.assertEqual(result.status_code,201,result.text)
        with self.store.connect() as db:
            parcels=rows(db,'SELECT * FROM parcelas_credito WHERE contrato_id=?',(result.json()['dados']['contrato_id'],))
            self.assertEqual(len(parcels),12);self.assertEqual(sum(r['amortizacao_centavos'] for r in parcels),100000)
            self.assertEqual(parcels[-1]['saldo_apos_centavos'],0)
            self.assertEqual(self.financial.account(db,self.ctx)['saldo_centavos'],420000)

    def test_ca18_expired_or_consumed_simulation(self):
        simulation=self.simulate();self.now+=timedelta(minutes=11)
        response=self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=simulation.data['simulacao_id'],aceito_condicoes=True),'expired')
        self.assertEqual(response.status_code,409);self.assertEqual(response.json()['erro']['codigo'],'SIMULACAO_EXPIRADA')

    def test_ca19_ca20_external_debt_revalidates_old_simulation(self):
        simulation=self.simulate()
        self.assertEqual(self.call('/external/banco-externo/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',valor_brl=24000,prazo_meses=12),'external-domain').status_code,201)
        panel=self.panel();self.assertEqual(panel['divida_total_consolidada_brl'],33000);self.assertEqual(panel['parcela_mensal_consolidada_brl'],2600)
        self.assertEqual(panel['flag_vulnerabilidade_semantica'],'ALTA');self.assertEqual(len(panel['contratos']),3)
        response=self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=simulation.data['simulacao_id'],aceito_condicoes=True),'old-domain')
        self.assertEqual(response.status_code,422);self.assertEqual(response.json()['erro']['codigo'],'VULNERABILIDADE_ALTA')

    def test_ca21_hash_triggers_and_leap_day(self):
        with self.store.transaction() as db:
            _,result=self.ctx.finish(db,'CONSENTIMENTO_OFERTAS_SALVO',Outcome({'ficticio':True}))
            saved=row(db,'SELECT * FROM audit_evidencias')
        self.assertEqual(hashlib.sha256(saved['documento_canonico_json'].encode()).hexdigest(),result['auditoria']['hash_sha256'])
        for command in ['UPDATE audit_evidencias SET acao=acao','DELETE FROM audit_evidencias']:
            with self.store.transaction() as db:
                with self.assertRaises(sqlite3.IntegrityError):db.execute(command)
        leap=datetime(2024,2,29,tzinfo=timezone.utc);self.assertEqual(calendar_add(leap,years=5).date().isoformat(),'2029-02-28')


    def test_ca24_reset_preserves_evidence_and_history(self):
        with self.store.transaction() as db:
            self.ctx.finish(db,'CONSENTIMENTO_OFERTAS_SALVO',{'ok':True});db.execute('UPDATE demo_sessoes SET ativa=0');new=self.store.seed_session(db)
            self.assertNotEqual(new,self.ctx.session);self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM contas').fetchone()[0],6)


    def test_ca26_consistent_backup_restoration(self):
        self.store.backup_path=Path(self.directory.name)/'drive'/ 'backup.db'
        with self.store.transaction() as db:self.ctx.finish(db,'CONSENTIMENTO_OFERTAS_SALVO',{'ok':True})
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
