"""Aceitação HTTP real. Testes sem dependências não são contabilizados como aprovados."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

AVAILABLE=all(importlib.util.find_spec(n) for n in ['fastapi','httpx2'])


@unittest.skipUnless(AVAILABLE,'FastAPI/httpx2 não instalados neste ambiente: aceitação HTTP pendente')
class HttpAcceptance(unittest.TestCase):
    def setUp(self):
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        self.temp=tempfile.TemporaryDirectory()
        self.now=datetime(2026,12,24,12,tzinfo=timezone.utc)
        self.app=create_app(str(Path(self.temp.name)/'test.db'),clock=lambda:self.now)
        self.client=TestClient(self.app)
        self.client.__enter__()
        self.session=self.client.get('/api/v1/demo/estado').json()['dados']['sessao_id']
        self.headers={'X-Demo-Session-ID':self.session,'X-Conta-ID':'ACC-02'}

    def tearDown(self):
        self.client.__exit__(None,None,None);self.temp.cleanup()

    def call(self,path,method='GET',body=None,key=None):
        headers=dict(self.headers)
        if key:headers['Idempotency-Key']=key
        return self.client.request(method,path,headers=headers,json=body)

    def consent(self):
        return self.call('/api/v1/consentimentos/open-finance/ACC-02','POST',{'autorizar':True,'texto_versao':'OF-1','versao_esperada':0})

    def preferences(self,enable=True):
        from app.storage.database import PRODUCTS
        return self.call('/api/v1/consentimentos/ofertas/ACC-02','PUT',{'texto_versao':'OFERTAS-1','versao_esperada':0,'modalidades':{p:enable for p in PRODUCTS},'ofertas_credito_pix':enable})

    def simulate(self,value=1000):
        return self.call('/api/v1/emprestimos/simular','POST',{'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL','valor_brl':value,'prazo_meses':12,'canal':'SOLICITACAO_CLIENTE'})

    def pix(self,value=50):
        q=self.call('/api/v1/pix/destinatarios/consultar','POST',{'conta_id':'ACC-02','chave_pix':'destino.demo@example.invalid','valor_brl':value}).json()['dados']['consulta_id']
        self.assertEqual(self.call('/api/v1/pix/destinatarios/confirmar','POST',{'conta_id':'ACC-02','consulta_id':q,'confirmo_destinatario':True}).status_code,200)
        return q

    def test_ca02_account_context_isolation(self):
        items=self.call('/api/v1/contas').json()['dados']['itens'];self.assertEqual(len(items),3)
        r=self.call('/api/v1/consentimentos/ofertas/ACC-03');self.assertEqual(r.status_code,409)

    def test_ca03_ca04_versions_and_invalid_extra(self):
        self.assertEqual(self.preferences(False).status_code,200)
        self.assertEqual(self.preferences(True).status_code,409)
        r=self.call('/api/v1/sessao/entrar','POST',{'conta_id':'ACC-02','campo_inesperado':'não persistir'})
        self.assertEqual(r.status_code,422);self.assertFalse(r.json()['auditoria']['registrada'])

    def test_ca07_confirm_recipient_before_payment(self):
        q=self.call('/api/v1/pix/destinatarios/consultar','POST',{'conta_id':'ACC-02','chave_pix':'destino.demo@example.invalid','valor_brl':50}).json()['dados']
        self.assertFalse(q['confirmado'])
        self.assertEqual(self.call(f"/api/v1/pix/{q['consulta_id']}/formas-pagamento").status_code,409)
        unknown=self.call('/api/v1/pix/destinatarios/consultar','POST',{'conta_id':'ACC-02','chave_pix':'nao-cadastrado@example.invalid','valor_brl':50})
        self.assertEqual(unknown.status_code,404)
        audit=self.call('/api/v1/auditoria/evidencias?limite=100').text
        self.assertNotIn('nao-cadastrado@example.invalid',audit)

    def test_ca08_pix_balance_idempotency_and_no_credit_without_optin(self):
        q=self.pix();forms=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']
        self.assertEqual([f['tipo'] for f in forms],['SALDO'])
        body={'conta_id':'ACC-02','consulta_id':q,'forma_pagamento':'SALDO','tipo_pix':'IMEDIATO'}
        first=self.call('/api/v1/pix/confirmar','POST',body,'pix-1');again=self.call('/api/v1/pix/confirmar','POST',body,'pix-1')
        self.assertEqual(first.status_code,201);self.assertEqual(first.json(),again.json())
        self.assertEqual(first.json()['dados']['valor_recebido_brl'],50)
        self.assertEqual(first.json()['dados']['novo_saldo_brl'],3150)

    def test_ca08_pix_credit_full_flow(self):
        self.consent();self.preferences();q=self.pix(1000)
        forms=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas'];self.assertEqual([f['tipo'] for f in forms],['SALDO','CARTAO','CREDITO'])
        simulation=self.call('/api/v1/emprestimos/simular','POST',{'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12,'canal':'PIX','consulta_pix_id':q})
        self.assertEqual(simulation.status_code,200)
        r=self.call('/api/v1/pix/confirmar','POST',{'conta_id':'ACC-02','consulta_id':q,'forma_pagamento':'CREDITO','tipo_pix':'IMEDIATO','simulacao_id':simulation.json()['dados']['simulacao_id'],'aceito_condicoes':True,'ciencia_alerta':False},'pix-credit')
        self.assertEqual(r.status_code,201);self.assertEqual(r.json()['dados']['novo_saldo_brl'],3200)

    def test_ca08_reference_24_hours(self):
        self.app.state.store.mode='REFERENCIA';self.consent();self.preferences()
        q=self.pix();self.now+=timedelta(hours=23,minutes=59)
        # Consulta Pix expira em 10min: emitir uma nova consulta, sem alterar o consentimento.
        q=self.pix();self.assertEqual(len(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']),1)
        self.now+=timedelta(minutes=1);q=self.pix()
        self.assertEqual(len(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']),2)

    def test_ca09_offer_notifications(self):
        body={'conta_id':'ACC-02','modalidade':'CREDITO_PESSOAL'}
        self.assertEqual(self.call('/api/v1/ofertas/disparar','POST',body).status_code,403)
        self.preferences();self.consent()
        self.assertEqual(self.call('/api/v1/ofertas/disparar','POST',body).status_code,200)
        self.assertEqual(len(self.call('/api/v1/notificacoes/ACC-02').json()['dados']['itens']),1)

    def test_ca10_ca11_ca12_multi_consumer_and_failure(self):
        path='/api/v1/capacidades/painel-dividas/ACC-02?consumidor='
        self.assertEqual(self.call(path+'APP_PF_BANESTES').status_code,403);self.consent()
        results=[self.call(path+c).json() for c in ['APP_PF_BANESTES','MOTOR_CREDITO_RISCO','CRM_OFERTAS_602']]
        self.assertEqual(len({r['dados']['execucao_id'] for r in results}),1)
        self.assertEqual(results[0]['dados']['parcela_mensal_consolidada_brl'],600)
        self.app.state.store.failed_sources={'SCR_BACEN'}
        self.assertEqual(self.call(path+'APP_PF_BANESTES&reprocessar=true').status_code,503)

    def test_ca16_ca17_ca18_contract_and_replay(self):
        self.consent();r=self.simulate();self.assertEqual(r.status_code,200)
        body={'conta_id':'ACC-02','simulacao_id':r.json()['dados']['simulacao_id'],'aceito_condicoes':True,'ciencia_alerta':False}
        first=self.call('/api/v1/emprestimos/contratar','POST',body,'loan1');replay=self.call('/api/v1/emprestimos/contratar','POST',body,'loan1')
        self.assertEqual(first.status_code,201);self.assertEqual(first.json(),replay.json())
        contract=first.json()['dados']['contrato_id']
        self.assertEqual(len(self.call(f'/api/v1/emprestimos/contratos/{contract}/parcelas').json()['dados']['parcelas']),12)
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',dict(body,ciencia_alerta=True),'loan1').status_code,409)

    def test_ca18_concurrent_contracts_recheck_margin(self):
        self.consent();simulations=[self.simulate(10000).json()['dados']['simulacao_id'] for _ in range(2)]
        def contract(pair):
            i,s=pair
            return self.call('/api/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','simulacao_id':s,'aceito_condicoes':True,'ciencia_alerta':False},f'concurrent-{i}').status_code
        with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(contract,enumerate(simulations)))
        self.assertEqual(sorted(statuses),[201,422])

    def test_ca19_ca20_external_change_blocks_old_approval(self):
        self.consent();simulation=self.simulate().json()['dados']['simulacao_id']
        r=self.call('/external/banco-externo/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','valor_brl':24000,'prazo_meses':12},'ext1')
        self.assertEqual(r.status_code,201);self.assertEqual(r.json()['meta']['origem_api'],'EXTERNA_BANCO_SICOOB')
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','simulacao_id':simulation,'aceito_condicoes':True},'old').status_code,422)

    def test_ca21_ca22_ca23_real_trace_and_hash(self):
        self.consent();r=self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES').json()
        self.assertEqual(len(r['chamadas_externas']),2)
        trace=self.call('/api/v1/observabilidade/eventos?correlation_id='+r['meta']['correlation_id']).json()['dados']
        self.assertTrue(trace['finalizado']);stages={e['etapa'] for e in trace['itens']};self.assertTrue({'BRONZE','SILVER','GOLD','AUDITORIA'}.issubset(stages))
        proofs=self.call('/api/v1/auditoria/evidencias?limite=100').json()['dados']['itens']
        for p in proofs:self.assertEqual(hashlib.sha256(p['documento_canonico_json'].encode()).hexdigest(),p['hash_sha256'])

    def test_ca24_reset_replay_preserves_old_audit(self):
        self.consent();r=self.call('/api/v1/demo/reset','POST',{'confirmar':True},'reset1');self.assertEqual(r.status_code,200)
        self.assertEqual(r.json(),self.call('/api/v1/demo/reset','POST',{'confirmar':True},'reset1').json())
        self.assertTrue(self.call('/api/v1/auditoria/evidencias').json()['dados']['itens'])

    def test_ca25_openapi_30_and_uniform_validation(self):
        from openapi_spec_validator import validate
        schema=self.client.get('/openapi.json').json();self.assertEqual(schema['openapi'],'3.0.3');validate(schema)
        r=self.call('/api/v1/emprestimos/simular','POST',{'conta_id':'ACC-02','modalidade':'INVALIDA'})
        self.assertEqual(r.status_code,422);self.assertEqual(set(r.json()),{'meta','dados','erro','auditoria','motor_decisao','arquitetura_dados','chamadas_externas','trace'})
        money=schema['components']['schemas']['Simulation']['properties']['valor_brl']
        self.assertEqual(money['type'],'number');self.assertEqual(money['multipleOf'],0.01)
        self.assertTrue(money['exclusiveMinimum'])

    def test_ca09_ca14_all_products_profiles_and_revoked_optin(self):
        """Dadas 7 modalidades × 3 contas, quando alterar opt-in, então notificar apenas elegíveis."""
        from app.storage.database import PRODUCTS
        for account in ['ACC-01','ACC-02','ACC-03']:
            self.headers['X-Conta-ID']=account
            self.assertEqual(self.call(f'/api/v1/consentimentos/open-finance/{account}','POST',{'autorizar':True,'texto_versao':'OF-1','versao_esperada':0}).status_code,200)
            for version,enabled in enumerate([None,False,True,False]):
                if enabled is not None:
                    self.assertEqual(self.call(f'/api/v1/consentimentos/ofertas/{account}','PUT',{'texto_versao':'OFERTAS-1','versao_esperada':version-1,'modalidades':{p:enabled for p in PRODUCTS},'ofertas_credito_pix':enabled}).status_code,200)
                for product in PRODUCTS:
                    with self.subTest(conta=account,produto=product,optin=enabled,versao=version):
                        r=self.call('/api/v1/ofertas/disparar','POST',{'conta_id':account,'modalidade':product})
                        self.assertEqual(r.status_code,200 if enabled and account!='ACC-01' else 403)
            notices=self.call(f'/api/v1/notificacoes/{account}').json()['dados']['itens']
            self.assertEqual(len(notices),0 if account=='ACC-01' else 7)

    def test_ca08_denials_preserve_balance_and_contracts(self):
        """Dado saldo insuficiente ou crédito vedado, quando confirmar Pix, então não mutar valores."""
        before=self.call('/api/v1/contas').json()['dados']['itens']
        contracts=self.call('/api/v1/emprestimos/ACC-02').json()['dados']['itens']
        q=self.pix(4000)
        for kind,expected in [('SALDO',422),('CREDITO',403)]:
            body={'conta_id':'ACC-02','consulta_id':q,'forma_pagamento':kind}
            if kind=='CREDITO':body['simulacao_id']=q
            self.assertEqual(self.call('/api/v1/pix/confirmar','POST',body,'denied-'+kind).status_code,expected)
        for kind in ['AGENDADO','SAQUE','TROCO']:
            self.assertEqual(self.call('/api/v1/pix/confirmar','POST',{'conta_id':'ACC-02','consulta_id':q,'forma_pagamento':'CREDITO','simulacao_id':q,'tipo_pix':kind},kind).status_code,422)
        self.assertEqual(self.call('/api/v1/contas').json()['dados']['itens'],before)
        self.assertEqual(self.call('/api/v1/emprestimos/ACC-02').json()['dados']['itens'],contracts)

    def test_ca21_audit_failure_rolls_back_business_transaction(self):
        """Dada falha de persistência da evidência, quando contratar, então reverter contrato e saldo."""
        self.consent();s=self.simulate().json()['dados']['simulacao_id']
        before=self.call('/api/v1/contas').json()['dados']['itens']
        with self.app.state.store.transaction() as db:
            db.execute("CREATE TRIGGER test_audit_unavailable BEFORE INSERT ON audit_evidencias BEGIN SELECT RAISE(ABORT,'test outage'); END")
        try:
            r=self.call('/api/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','simulacao_id':s,'aceito_condicoes':True},'outage')
            self.assertEqual(r.status_code,503);self.assertFalse(r.json()['auditoria']['registrada'])
            # A falha não cria prova de contratação; pode referenciar autorização já confirmada.
            if r.json()['auditoria']['evidencia_id']:
                self.assertTrue(r.json()['auditoria']['evidencias_relacionadas'])
        finally:
            with self.app.state.store.transaction() as db:db.execute('DROP TRIGGER test_audit_unavailable')
        self.assertEqual(self.call('/api/v1/contas').json()['dados']['itens'],before)
        self.assertEqual(len(self.call('/api/v1/emprestimos/ACC-02').json()['dados']['itens']),2)
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',{'conta_id':'ACC-02','simulacao_id':s,'aceito_condicoes':True},'outage').status_code,201)

    def test_ca10_ca12_ca22_revoke_unknown_consumer_and_technical_polling(self):
        self.consent();path='/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES'
        self.assertEqual(self.call(path.replace('APP_PF_BANESTES','DESCONHECIDO')).status_code,422)
        r=self.call(path).json()
        with self.app.state.store.connect() as db:count=db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0]
        self.call('/api/v1/observabilidade/eventos?correlation_id='+r['meta']['correlation_id'])
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_evidencias').fetchone()[0],count)
        self.assertEqual(self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1','DELETE').status_code,200)
        denied=self.call(path);self.assertEqual(denied.status_code,403)
        self.assertEqual(denied.json()['chamadas_externas'],[])

    def test_ca17_ca18_pedro_alert_requires_explicit_acknowledgment(self):
        self.headers['X-Conta-ID']='ACC-03'
        self.call('/api/v1/consentimentos/open-finance/ACC-03','POST',{'autorizar':True,'versao_esperada':0})
        s=self.call('/api/v1/emprestimos/simular','POST',{'conta_id':'ACC-03','modalidade':'CREDITO_PESSOAL','valor_brl':1000,'prazo_meses':12}).json()['dados']
        self.assertTrue(s['exige_ciencia_alerta'])
        body={'conta_id':'ACC-03','simulacao_id':s['simulacao_id'],'aceito_condicoes':True}
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',body,'no-ack').status_code,422)
        body['ciencia_alerta']=True
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',body,'ack').status_code,201)

    def test_ca26_inline_colab_notebook(self):
        response=self.client.get('/');self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertIn('data:image/png;base64,',response.text);self.assertNotIn('/static/',response.text)
        notebook=json.loads(Path('colab/simulador_banestes.ipynb').read_text(encoding='utf-8'))
        source=''.join(''.join(c['source']) for c in notebook['cells'])
        self.assertIn('https://github.com/jorgyan-lab/desafio-72-hrs-v2.git',source)
        self.assertIn('serve_kernel_port_as_window(8000)',source)


class GovernanceAcceptance(unittest.TestCase):
    def test_ca27_pending_evidence_is_not_approval(self):
        source=Path('matriz-evidencias-areas.csv').read_text(encoding='utf-8')
        self.assertEqual(source.count('Pendente'),6)
        self.assertTrue(Path('sdd/aprovacao.md').exists())

    def test_ca28_traceable_criteria(self):
        spec=Path('sdd/02-spec.md').read_text(encoding='utf-8')
        for i in range(1,29):self.assertIn(f'**CA-{i:02}',spec)
        self.assertTrue(Path('tests/test_browser.py').exists())


if __name__=='__main__':unittest.main()
