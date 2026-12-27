"""Aceites CHG-12: TCP real, propriedade, causalidade, falhas e efeitos financeiros."""
import ast
import asyncio
import hashlib
import json
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
import httpx2

from tests import test_acceptance_sdd as api_helpers
from tests import test_browser as browser_helpers

ROOT=Path(__file__).resolve().parents[1]


class ServicosHTTP(unittest.TestCase):
    setUp=api_helpers.HttpAcceptance.setUp
    tearDown=api_helpers.HttpAcceptance.tearDown
    call=api_helpers.HttpAcceptance.call
    consent=api_helpers.HttpAcceptance.consent
    preferences=api_helpers.HttpAcceptance.preferences
    simulate=api_helpers.HttpAcceptance.simulate
    pix=api_helpers.HttpAcceptance.pix

    def calls(self,response):
        interaction=response.json()['meta']['interacao_id']
        result=self.call(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas')
        self.assertEqual(result.status_code,200,result.text)
        return result.json()['dados']['itens']

    def contract(self,simulation,key='chg12-contract'):
        return self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=simulation,aceito_condicoes=True),key)

    def test_chg12_ca01_tcp_fisico_entre_servicos(self):
        self.consent()
        response=self.simulate()
        self.assertEqual(response.status_code,200,response.text)
        calls=self.calls(response)
        self.assertGreater(len(calls),10)
        self.assertEqual(len({c['call_id'] for c in calls}),len(calls))
        self.assertTrue(all(c['status_http']==200 for c in calls))
        self.assertIsInstance(self.app.state.transport.client._transport,httpx2.AsyncHTTPTransport)
        self.assertNotIn('ASGITransport',''.join(p.read_text(encoding='utf-8') for p in (ROOT/'app').rglob('*.py')))
        self.assertTrue(any(c['servico_origem']=='emprestimos' and c['servico_destino']=='consentimentos' for c in calls))

    def test_chg12_ca02_proprietarios_e_guarda_negativa(self):
        from app.infrastructure.persistence.ownership import violacoes
        owners=json.loads((ROOT/'sdd/changes/CHG-12-propriedade-tabelas.json').read_text(encoding='utf-8'))['owners']
        tables=[t for ts in owners.values() for t in ts]
        self.assertEqual(len(tables),27);self.assertEqual(len(set(tables)),27)
        owners.update(json.loads((ROOT/'sdd/changes/CHG-23-propriedade-tabelas.json').read_text(encoding='utf-8'))['owners'])
        tables=[t for ts in owners.values() for t in ts]
        self.assertEqual(len(tables),35);self.assertEqual(len(set(tables)),35)
        extension=json.loads((ROOT/'sdd/changes/CHG-28-propriedade-tabelas.json').read_text(encoding='utf-8'))['add']
        for owner,added in extension.items():owners[owner].extend(added)
        tables=[t for ts in owners.values() for t in ts]
        self.assertEqual(len(tables),36);self.assertEqual(len(set(tables)),36)
        with self.app.state.store.connect() as db:
            self.assertEqual(set(tables),{r['name'] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")})
        for owner in owners:
            for path in (ROOT/'app/modules'/owner).rglob('*.py'):
                self.assertEqual(violacoes(path.read_text(encoding='utf-8'),owner,owners),[],str(path))
        for bad in ["db.execute('SELECT * FROM contas')", "db.execute('SELECT s.* FROM datalake_silver_dividas s JOIN contratos_credito c ON 1=1')",
                    'from app.modules.consentimentos.service import ServicoConsentimentos', "insert(db,'contas',{})"]:
            self.assertTrue(violacoes(bad,'painel_dividas',owners),bad)

    def test_chg12_ca03_sem_core_e_sem_dependencias_mutaveis_cruzadas(self):
        self.assertFalse((ROOT/'app/services/core.py').exists())
        for path in (ROOT/'app/modules').rglob('*.py'):
            tree=ast.parse(path.read_text(encoding='utf-8'))
            self.assertFalse(any(isinstance(n,ast.ClassDef) and n.name=='Core' for n in ast.walk(tree)))
        service=self.app.state.services.emprestimos
        self.assertEqual(set(vars(service)),{'store','http'})
        self.assertFalse(hasattr(service,'core'));self.assertFalse(hasattr(service,'panel'))

    def test_chg12_ca04_inicio_pendente_e_hierarquia(self):
        self.consent()
        original=self.app.state.services.motor.avaliar
        async def delayed(ctx,body):
            await asyncio.sleep(.35)
            return await original(ctx,body)
        self.app.state.services.motor.avaliar=delayed
        from concurrent.futures import ThreadPoolExecutor
        interaction=str(uuid4())
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(self.client.post,'/api/v1/emprestimos/simular',headers=self.headers|{'X-Interacao-ID':interaction},
                json=dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12))
            deadline=time.monotonic()+3
            pending=[]
            while time.monotonic()<deadline:
                pending=self.call(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']
                if any(c['endpoint']=='/api/v1/motor/avaliacoes' and c['estado']=='INICIADO' for c in pending):break
                time.sleep(.02)
            self.assertTrue(any(c['estado']=='INICIADO' and c['status_http'] is None for c in pending))
            result=future.result()
        calls=self.calls(result);lookup={c['call_id']:c for c in calls}
        for call in calls:
            if call['parent_call_id']:
                self.assertLess(lookup[call['parent_call_id']]['ordem_inicio'],call['ordem_inicio'])
                self.assertEqual(lookup[call['parent_call_id']]['servico_destino'],call['servico_origem'])
        self.assertFalse(any(c['estado']=='INICIADO' for c in calls))

    def test_chg12_ca05_devedor_200_negado_so_chamadas(self):
        self.headers['X-Conta-ID']='ACC-01'
        self.call('/api/v1/consentimentos/open-finance/ACC-01','POST',dict(autorizar=True,versao_esperada=0))
        response=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-01',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12))
        self.assertEqual(response.status_code,200);self.assertFalse(response.json()['dados']['aprovada'])
        self.assertTrue(all(c['formato']=='HTTP_CALL_V1' and c['metodo'] in ('GET','POST','PUT','DELETE','PATCH') for c in self.calls(response)))
        self.assertEqual(response.json()['motor_decisao']['trilha_arvore'][1]['status'],'BLOQUEADO')

    def test_chg12_ca06_cache_nao_inventa_fontes(self):
        self.consent();path='/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES'
        first=self.call(path);cached=self.call(path)
        self.assertEqual(first.json()['dados']['execucao_id'],cached.json()['dados']['execucao_id'])
        self.assertTrue(any(c['endpoint'].startswith('/external/') for c in self.calls(first)))
        self.assertFalse(any(c['endpoint'].startswith('/external/') for c in self.calls(cached)))
        self.assertTrue(any(c['endpoint']=='/api/v1/motor/regras' for c in self.calls(cached)))

    def test_chg12_ca07_autorizacao_recusada_interrompe_dependencias(self):
        response=self.simulate()
        self.assertEqual(response.status_code,403)
        self.assertEqual([c['endpoint'] for c in self.calls(response)],['/api/v1/emprestimos/simular','/api/v1/consentimentos/avaliar'])
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM simulacoes_credito').fetchone()[0],0)

    def test_chg12_ca08_produtos_perfis_regras_e_cronograma(self):
        from app.storage.database import PRODUCTS
        for account in ('ACC-01','ACC-02','ACC-03'):
            self.headers['X-Conta-ID']=account
            self.call(f'/api/v1/consentimentos/open-finance/{account}','POST',dict(autorizar=True,versao_esperada=0))
            for product in PRODUCTS:
                response=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id=account,modalidade=product,valor_brl=1000,prazo_meses=12))
                self.assertEqual(response.status_code,200,response.text)
                data=response.json()['dados'];self.assertEqual(data['aprovada'],account!='ACC-01')
                if data['aprovada']:
                    self.assertAlmostEqual(sum(p['amortizacao_brl'] for p in data['cronograma']),1000,places=2)
                    self.assertEqual(data['cronograma'][-1]['saldo_apos_brl'],0)

    def test_chg12_ca09_contratacao_atomica_e_rollback_auditoria(self):
        api_helpers.HttpAcceptance.test_ca21_audit_failure_rolls_back_business_transaction(self)
        simulation=self.simulate().json()['dados']['simulacao_id']
        def snapshot():
            with self.app.state.store.connect() as db:
                return [tuple(r) for r in db.execute('SELECT saldo_centavos FROM contas ORDER BY conta_id')], [tuple(r) for r in db.execute('SELECT contrato_id FROM contratos_credito ORDER BY contrato_id')], db.execute('SELECT count(*) FROM parcelas_credito').fetchone()[0], db.execute('SELECT contrato_id FROM simulacoes_credito WHERE simulacao_id=?',(simulation,)).fetchone()[0]
        before=snapshot()
        with self.app.state.store.transaction() as db:
            db.execute("CREATE TRIGGER fail_final_audit BEFORE INSERT ON audit_evidencias WHEN NEW.acao='CREDITO_CONTRATADO' BEGIN SELECT RAISE(ABORT,'final audit unavailable'); END")
        try:
            failed=self.contract(simulation,'final-rollback')
            self.assertEqual(failed.status_code,503)
            self.assertEqual(snapshot(),before)
            self.assertTrue(any(c['endpoint']=='/api/v1/operacoes/emprestimos/efetivar' and c['status_http']==503 for c in self.calls(failed)))
        finally:
            with self.app.state.store.transaction() as db:db.execute('DROP TRIGGER fail_final_audit')
        self.assertEqual(self.contract(simulation,'final-rollback').status_code,201)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM contratos_credito WHERE conta_id='ACC-02'").fetchone()[0],4)
            self.assertEqual(db.execute("SELECT count(*) FROM idempotencia_requisicoes WHERE chave='outage'").fetchone()[0],1)

    def test_chg12_ca10_pix_atomico_e_vinculo_da_consulta(self):
        self.consent();self.preferences();one=self.pix(1000);two=self.pix(1000)
        shared=self.headers|{'X-Correlation-ID':str(uuid4())}
        request=dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='PIX',consulta_pix_id=one)
        simulation=self.client.post('/api/v1/emprestimos/simular',headers=shared,json=request).json()['dados']['simulacao_id']
        repeated=self.client.post('/api/v1/emprestimos/simular',headers=shared,json=request|{'consulta_pix_id':two})
        self.assertEqual(repeated.status_code,200)
        body=dict(conta_id='ACC-02',consulta_id=two,forma_pagamento='CREDITO',simulacao_id=simulation,aceito_condicoes=True)
        self.assertEqual(self.call('/api/v1/pix/confirmar','POST',body,'wrong-query').status_code,409)
        body['consulta_id']=one
        with self.app.state.store.transaction() as db:
            db.execute("CREATE TRIGGER fail_pix_audit BEFORE INSERT ON audit_evidencias WHEN NEW.acao='PIX_CONFIRMADO' BEGIN SELECT RAISE(ABORT,'pix audit unavailable'); END")
        try:
            failed=self.call('/api/v1/pix/confirmar','POST',body,'correct-query')
            self.assertEqual(failed.status_code,503)
            with self.app.state.store.connect() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM pix_transacoes').fetchone()[0],0)
                self.assertEqual(db.execute("SELECT count(*) FROM contratos_credito WHERE conta_id='ACC-02'").fetchone()[0],2)
                self.assertIsNone(db.execute('SELECT contrato_id FROM simulacoes_credito WHERE simulacao_id=?',(simulation,)).fetchone()[0])
                self.assertEqual(db.execute("SELECT saldo_centavos FROM contas WHERE conta_id='ACC-02'").fetchone()[0],320000)
        finally:
            with self.app.state.store.transaction() as db:db.execute('DROP TRIGGER fail_pix_audit')
        first=self.call('/api/v1/pix/confirmar','POST',body,'correct-query')
        self.assertEqual(first.status_code,201,first.text)
        self.assertEqual(first.json(),self.call('/api/v1/pix/confirmar','POST',body,'correct-query').json())
        self.assertEqual(first.json()['dados']['novo_saldo_brl'],3200)
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM pix_transacoes').fetchone()[0],1)

    def test_chg12_ca11_concorrencia_sem_deadlock_ou_dupla_concessao(self):
        api_helpers.HttpAcceptance.test_ca18_concurrent_contracts_recheck_margin(self)

    def test_chg12_ca12_sicoob_e_origem_publica_nao_forjavel(self):
        api_helpers.HttpAcceptance.test_ca19_ca20_external_change_blocks_old_approval(self)
        denied=self.call('/api/v1/operacoes/emprestimos/efetivar','POST',dict(conta_id='ACC-02',comando='SICOOB',valor_brl=1000,prazo_meses=12))
        self.assertEqual(denied.status_code,403)
        body=dict(conta_id='ACC-02',simulacao_id=str(uuid4()),aceito_condicoes=True,comando='SICOOB')
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',body,'spoof').status_code,422)

    def test_chg12_ca13_falha_conexao_sem_status_ficticio(self):
        self.consent()
        original=self.app.state.transport.client.request
        async def fail(method,url,**kwargs):
            if url=='/api/v1/consentimentos/avaliar':raise httpx2.ConnectError('fault fixture')
            return await original(method,url,**kwargs)
        with patch.object(self.app.state.transport.client,'request',side_effect=fail):response=self.simulate()
        self.assertEqual(response.status_code,503)
        calls=self.calls(response)
        self.assertIsNone(calls[1]['status_http']);self.assertEqual(calls[1]['erro_transporte'],'ConnectError')
        self.assertEqual(calls[0]['status_http'],503)
        self.assertEqual(response.json()['erro']['codigo'],'DEPENDENCIA_INDISPONIVEL')
        original_motor=self.app.state.services.motor.avaliar
        async def slow(ctx,body):
            await asyncio.sleep(5.2)
            return await original_motor(ctx,body)
        self.app.state.services.motor.avaliar=slow
        started=time.monotonic();timeout=self.simulate()
        self.assertEqual(timeout.status_code,503,timeout.text)
        self.assertLess(time.monotonic()-started,7)
        motor=[c for c in self.calls(timeout) if c['endpoint']=='/api/v1/motor/avaliacoes'][0]
        self.assertIsNone(motor['status_http']);self.assertIn(motor['erro_transporte'],('ReadTimeout','TimeoutError'))
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM simulacoes_credito').fetchone()[0],0)

    def test_chg12_ca14_resposta_perdida_apos_commit_recupera_recibo(self):
        self.consent();simulation=self.simulate().json()['dados']['simulacao_id']
        original=self.app.state.transport.client.request
        async def lose(method,url,**kwargs):
            response=await original(method,url,**kwargs)
            if url=='/api/v1/operacoes/emprestimos/efetivar':
                from app.infrastructure.http.runtime import current
                current.get().execution.final_response=None
                raise httpx2.ReadError('response and in-memory receipt lost after commit')
            return response
        with patch.object(self.app.state.transport.client,'request',side_effect=lose):first=self.contract(simulation,'lost')
        self.assertEqual(first.status_code,201,first.text)
        interaction=str(uuid4())
        replay=self.client.post('/api/v1/emprestimos/contratar',headers=self.headers|{'Idempotency-Key':'lost','X-Interacao-ID':interaction},
            json=dict(conta_id='ACC-02',simulacao_id=simulation,aceito_condicoes=True))
        self.assertEqual(first.json(),replay.json());self.assertEqual(replay.headers['Idempotency-Replayed'],'true')
        calls=self.call(f'/api/v1/observabilidade/interacoes/{interaction}/chamadas').json()['dados']['itens']
        self.assertEqual(len(calls),1)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM contratos_credito WHERE conta_id='ACC-02'").fetchone()[0],3)
            proof=db.execute("SELECT * FROM idempotencia_requisicoes WHERE chave='lost'").fetchone()
            self.assertEqual(proof['response_status'],201)

    def test_chg12_ca15_repeticao_endpoint_e_varias_raizes(self):
        self.consent();interaction=str(uuid4());headers=self.headers|{'X-Interacao-ID':interaction}
        one=self.client.get('/api/v1/consentimentos/ofertas/ACC-02',headers=headers)
        two=self.client.get('/api/v1/consentimentos/ofertas/ACC-02',headers=headers)
        calls=self.calls(two)
        self.assertEqual(len(calls),2);self.assertNotEqual(calls[0]['call_id'],calls[1]['call_id'])
        self.assertNotEqual(one.json()['meta']['correlation_id'],two.json()['meta']['correlation_id'])
        self.assertTrue(all(c['parent_call_id'] is None for c in calls))

    def test_chg12_ca17_contexto_destino_e_ciclos(self):
        from app.infrastructure.http.runtime import Transporte, Chamada, Execucao, current
        for url in ('https://github.com:443','http://evil.invalid:8000','http://127.0.0.1:8000/evil','http://user:secret@127.0.0.1:8000'):
            with self.assertRaises(ValueError):Transporte(self.app.state.store,url)
        response=self.client.get('/api/v1/operacoes/contas/ACC-02/contexto',headers=self.headers|{'X-Internal-Context':'forged'})
        self.assertEqual(response.status_code,403)
        execution=Execucao(str(uuid4()),str(uuid4()),str(uuid4()),self.session,'ACC-02',time.monotonic()+15)
        frame=Chamada(execution,str(uuid4()),None,'app','emprestimos','POST','/same',(('POST','/same'),))
        async def cycle():
            from app.services.context import Context
            from app.shared.errors import DomainError
            marker=current.set(frame)
            try:
                with self.assertRaises(DomainError) as failure:
                    await self.app.state.transport.chamar(Context(self.app.state.store,self.session,'ACC-02'),'POST','/same')
                self.assertEqual(failure.exception.code,'CICLO_DE_DEPENDENCIA')
            finally:current.reset(marker)
        asyncio.run(cycle())

    def test_chg12_ca18_dtos_openapi_e_trace_sem_credenciais(self):
        from openapi_spec_validator import validate
        from app.infrastructure.http.runtime import publico
        schema=self.client.get('/openapi.json').json();validate(schema)
        self.assertEqual(schema['openapi'],'3.0.3')
        for component in ('AvaliarConsentimento','AvaliarMotor','RegistrarSimulacao','EfetivarEmprestimo','EfetivarPix'):
            self.assertIn(component,schema['components']['schemas'])
        self.consent();result=self.simulate();calls=self.calls(result)
        text=json.dumps(calls,ensure_ascii=False)
        self.assertNotIn('comprovante',text);self.assertNotIn('X-Internal-Context',text)
        self.assertEqual(publico({'comprovante':'secret','dados':1}),{'dados':1})
        self.assertTrue(all(c['response'] is not None for c in calls))
        for call in calls:
            if call['endpoint'].startswith('/external/'):
                self.assertTrue(call['response']['meta']['origem_api'].startswith('EXTERNA_'))
        invalid='IDENTIFICADOR_FORA_DO_CATALOGO'
        rejected=self.client.get('/api/v1/contas',headers=self.headers|{'X-Correlation-ID':invalid})
        self.assertEqual(rejected.status_code,422)
        self.assertNotIn(invalid,rejected.text)
        with self.app.state.store.connect() as db:
            self.assertFalse(db.execute('SELECT 1 FROM trace_eventos WHERE correlation_id=?',(invalid,)).fetchone())
        identifier=uuid4()
        accepted=self.client.get('/api/v1/contas',headers=self.headers|{'X-Interacao-ID':identifier.hex})
        self.assertEqual(accepted.status_code,200)
        self.assertEqual(accepted.json()['meta']['interacao_id'],str(identifier))
        old=self.call('/api/v1/observabilidade/eventos?limite=1&correlation_id='+result.json()['meta']['correlation_id'])
        self.assertTrue(old.json()['dados']['finalizado'])
        path='/api/v1/observabilidade/interacoes/'+result.json()['meta']['interacao_id']+'/chamadas'
        snapshot=self.call(path).json()['dados']
        delta=self.call(path+'?apos_cursor='+str(snapshot['proximo_cursor'])).json()['dados']
        self.assertEqual(delta['itens'],[]);self.assertTrue(delta['finalizado'])

    def test_chg12_ca19_banco_ddl_hash_e_replay_legados(self):
        from tests.test_chg06 import ModularArchitecture
        ModularArchitecture.test_chg06_ca03_ca04_reopen_preserves_existing_data_and_ddl(self)
        with self.app.state.store.connect() as db:
            ddl=[dict(r) for r in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name')]
        self.assertEqual(ddl,__import__('tests.evolution',fromlist=['expected_ddl']).expected_ddl())


class FluxoHTTPBrowser(unittest.TestCase):
    setUp=browser_helpers.BrowserAcceptance.setUp
    stop_server=browser_helpers.BrowserAcceptance.stop_server
    tearDown=browser_helpers.BrowserAcceptance.tearDown

    def test_chg12_ca16_neutro_ferramentas_multiraizes_e_cadencia(self):
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertEqual(self.page.locator('.flow-context').count(),0)
        self.page.emulate_media(reduced_motion='reduce')
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.wait_for_function("state.screen==='home' && !document.querySelector('#offer-notice').hidden && state.events.length>=3 && flowPresentation.timer===null")
        calls=self.page.evaluate('state.events')
        self.assertGreaterEqual(len([c for c in calls if c['parent_call_id'] is None]),1)
        self.assertEqual(len(calls),self.page.locator('.flow-block').count())
        html=self.page.locator('#flow-blocks').inner_html()
        self.page.locator('.tools summary').click();self.page.get_by_role('button',name='Regras do Motor',exact=True).click()
        self.page.wait_for_function("document.querySelector('#dialog-content').textContent!=='Carregando…'")
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),html)
        self.page.keyboard.press('Escape')
        self.page.locator('.flow-block').first.click()
        self.assertEqual(self.page.locator('#flow-blocks').inner_html(),html)
        self.page.locator('#android-home').click()
        self.assertEqual(self.page.locator('.flow-block').count(),0)
        self.assertTrue(self.page.evaluate('flowPresentation.timer===null'))

    def test_chg12_ca20_proxy_inline_uma_porta_shutdown(self):
        def proxy(route):route.fulfill(response=route.fetch(url=route.request.url.replace(self.url+'/prefix/',self.url+'/')))
        self.page.route(self.url+'/prefix/**',proxy)
        response=self.page.goto(self.url+'/prefix/')
        self.page.wait_for_function('state.accounts.length===3 && state.rules!==null')
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],img[src^="http"]').count(),0)
        self.page.get_by_role('button',name='Entrar',exact=True).click()
        self.page.wait_for_function("state.screen==='home' && !document.querySelector('#offer-notice').hidden && state.events.length>=3 && flowPresentation.timer===null")
        self.assertTrue(all(c['formato']=='HTTP_CALL_V1' for c in self.page.evaluate('state.events')))
        self.page.screenshot(path='artifacts/browser/chg12-proxy.png',full_page=True)
