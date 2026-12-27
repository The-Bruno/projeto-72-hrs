"""CHG-11: decisões financeiras, nomenclatura e contratos executados de ponta a ponta."""
import ast
import copy
import hashlib
import json
import unittest
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from tests import test_acceptance_sdd as api_helpers
from tests import test_browser as browser_helpers

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(api_helpers.AVAILABLE, 'Dependências HTTP ausentes')
class DecisoesEmprestimos(unittest.TestCase):
    setUp = api_helpers.HttpAcceptance.setUp
    tearDown = api_helpers.HttpAcceptance.tearDown
    call = api_helpers.HttpAcceptance.call
    consent = api_helpers.HttpAcceptance.consent
    preferences = api_helpers.HttpAcceptance.preferences
    simulate = api_helpers.HttpAcceptance.simulate
    pix = api_helpers.HttpAcceptance.pix

    def autorizar(self, account, ofertas=False):
        from app.storage.database import PRODUCTS
        self.headers['X-Conta-ID'] = account
        result = self.call(f'/api/v1/consentimentos/open-finance/{account}', 'POST', {'autorizar': True, 'versao_esperada': 0})
        self.assertEqual(result.status_code, 200)
        if ofertas:
            self.assertEqual(self.call(f'/api/v1/consentimentos/ofertas/{account}', 'PUT', {
                'versao_esperada': 0, 'texto_versao': 'OFERTAS-1',
                'modalidades': {p: True for p in PRODUCTS}, 'ofertas_credito_pix': True,
            }).status_code, 200)

    def simular(self, account='ACC-02', value=1000, product='CREDITO_PESSOAL', **extra):
        self.headers['X-Conta-ID'] = account
        return self.call('/api/v1/emprestimos/simular', 'POST', {
            'conta_id': account, 'modalidade': product, 'valor_brl': value,
            'prazo_meses': 12, **extra,
        })

    def saldos_e_contratos(self):
        with self.app.state.store.connect() as db:
            return ([tuple(r) for r in db.execute('SELECT sessao_id,conta_id,saldo_centavos FROM contas ORDER BY conta_id')],
                    [tuple(r) for r in db.execute('SELECT contrato_id,saldo_devedor_centavos FROM contratos_credito ORDER BY contrato_id')])

    def test_chg11_ca01_devedor_negado_em_200_com_evidencia(self):
        """Dado devedor autorizado; Quando avaliar; Então negar negócio em 200 e auditar sem contratar."""
        self.autorizar('ACC-01')
        before = self.saldos_e_contratos()
        response = self.simular('ACC-01')
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIsNone(body['erro'])
        self.assertFalse(body['dados']['aprovada'])
        self.assertEqual(body['dados']['resultado'], 'NEGADO')
        self.assertEqual(body['dados']['motivos'][0]['codigo'], 'VULNERABILIDADE_ALTA')
        for key in ('simulacao_id', 'expira_em', 'antes', 'depois', 'parcela_maxima_segura'):
            self.assertIsNone(body['dados'][key])
        self.assertEqual(body['dados']['cronograma'], [])
        self.assertEqual(body['motor_decisao']['trilha_arvore'][1]['status'], 'BLOQUEADO')
        self.assertEqual(self.saldos_e_contratos(), before)
        with self.app.state.store.connect() as db:
            proof = db.execute('SELECT * FROM audit_evidencias WHERE evidencia_id=?', (body['auditoria']['evidencia_id'],)).fetchone()
            self.assertEqual(db.execute('SELECT count(*) FROM simulacoes_credito').fetchone()[0], 0)
        self.assertEqual(proof['http_status'], 200)
        self.assertEqual(json.loads(proof['documento_canonico_json'])['motor_decisao']['resultado'], 'NEGADO')
        self.assertEqual(hashlib.sha256(proof['documento_canonico_json'].encode()).hexdigest(), proof['hash_sha256'])

    def test_chg11_ca02_pro_forma_fit_e_moderada(self):
        """Dadas políticas financeiras; Quando avaliar proposta inviável; Então explicar cada negativa em 200."""
        self.autorizar('ACC-03')
        response = self.simular('ACC-03', 100000)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['dados']['motivos'][0]['codigo'], 'PRO_FORMA_EXCEDE_CAPACIDADE')
        self.assertEqual(body['dados']['parcela_maxima_segura'], 2480)
        self.assertEqual(body['dados']['antes']['indice_comprometimento_renda_pct'], 4)
        self.assertGreater(body['dados']['depois']['indice_comprometimento_renda_pct'], 35)
        self.assertIsNotNone(body['dados']['simulacao_id'])
        with self.app.state.store.transaction() as db:
            db.execute("UPDATE contas SET elegibilidades_json='{}' WHERE conta_id='ACC-03'")
        response = self.simular('ACC-03')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['dados']['motivos'][0]['codigo'], 'PRODUTO_SEM_FIT')
        self.assertFalse(response.json()['motor_decisao']['prospectiva']['aplicavel'])
        self.autorizar('ACC-02')
        with self.app.state.store.transaction() as db:
            db.execute("UPDATE contas SET renda_mensal_centavos=190000 WHERE conta_id='ACC-02'")
        response = self.simular()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['dados']['motivos'][0]['codigo'], 'MODALIDADE_INCOMPATIVEL_RISCO')
        self.assertEqual(response.json()['motor_decisao']['trilha_arvore'][2]['status'], 'NAO_AVALIADO')

    def test_chg11_ca03_erros_reais_preservam_http(self):
        """Dadas falhas de entrada/acesso/contexto/fonte; Quando simular; Então preservar 4xx/503."""
        self.assertEqual(self.simular().status_code, 403)
        self.autorizar('ACC-02')
        for value in (0, -1, 'texto'):
            response = self.simular(value=value)
            self.assertEqual(response.status_code, 422)
            self.assertIsNotNone(response.json()['erro'])
        self.headers['X-Conta-ID'] = 'ACC-03'
        response = self.call('/api/v1/emprestimos/simular', 'POST', {'conta_id': 'ACC-02', 'modalidade': 'CREDITO_PESSOAL', 'valor_brl': 1000, 'prazo_meses': 12})
        self.assertEqual(response.status_code, 409)
        self.app.state.store.failed_sources = {'SCR_BACEN'}
        response = self.simular()
        self.assertEqual(response.status_code, 503)
        self.assertIsNotNone(response.json()['erro'])
        self.app.state.store.failed_sources = set()
        self.assertEqual(self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1', 'DELETE').status_code, 200)
        self.assertEqual(self.simular().status_code, 403)

    def test_chg11_ca04_aprovacao_alerta_e_contratacao(self):
        """Dada proposta segura; Quando avaliar e contratar; Então exigir ciências e reconciliar parcelas."""
        for account, expected in [('ACC-02', 'APROVADO'), ('ACC-03', 'APROVADO_COM_ALERTA')]:
            self.autorizar(account)
            response = self.simular(account)
            self.assertEqual(response.status_code, 200)
            data = response.json()['dados']
            self.assertEqual(data['resultado'], expected)
            self.assertTrue(data['aprovada'])
            request = {'conta_id': account, 'simulacao_id': data['simulacao_id'], 'aceito_condicoes': True}
            if account == 'ACC-03':
                self.assertEqual(self.call('/api/v1/emprestimos/contratar', 'POST', request, 'sem-ciencia').status_code, 422)
                request['ciencia_alerta'] = True
            contract = self.call('/api/v1/emprestimos/contratar', 'POST', request, account)
            self.assertEqual(contract.status_code, 201)
            parcels = self.call(f"/api/v1/emprestimos/contratos/{contract.json()['dados']['contrato_id']}/parcelas").json()['dados']['parcelas']
            self.assertEqual(len(parcels), 12)
            self.assertEqual(round(sum(p['amortizacao_brl'] for p in parcels), 2), 1000)
            self.assertEqual(parcels[-1]['saldo_apos_brl'], 0)

    def test_chg11_ca05_efetivacoes_negadas_nao_movimentam_saldo(self):
        """Dadas simulações anteriores; Quando risco mudar ou proposta for negada; Então efetivação é 422 e atômica."""
        self.autorizar('ACC-02', ofertas=True)
        denied = self.simular(value=100000).json()['dados']
        request = {'conta_id': 'ACC-02', 'simulacao_id': denied['simulacao_id'], 'aceito_condicoes': True}
        first = self.call('/api/v1/emprestimos/contratar', 'POST', request, 'negada')
        self.assertEqual(first.status_code, 422)
        self.assertEqual(first.json(), self.call('/api/v1/emprestimos/contratar', 'POST', request, 'negada').json())
        approved = self.simular().json()['dados']
        query = self.pix(1000)
        pix_simulation = self.simular(canal='PIX', consulta_pix_id=query).json()['dados']
        self.assertTrue(pix_simulation['aprovada'])
        self.assertEqual(self.call('/external/banco-externo/v1/emprestimos/contratar', 'POST', {'conta_id': 'ACC-02', 'valor_brl': 24000, 'prazo_meses': 12}, 'sicoob').status_code, 201)
        before = self.saldos_e_contratos()
        request['simulacao_id'] = approved['simulacao_id']
        response = self.call('/api/v1/emprestimos/contratar', 'POST', request, 'risco-atual')
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()['erro']['codigo'], 'VULNERABILIDADE_ALTA')
        pix_request = {'conta_id': 'ACC-02', 'consulta_id': query, 'forma_pagamento': 'CREDITO', 'simulacao_id': pix_simulation['simulacao_id'], 'aceito_condicoes': True}
        self.assertEqual(self.call('/api/v1/pix/confirmar', 'POST', pix_request, 'pix-risco').status_code, 422)
        self.assertEqual(self.saldos_e_contratos(), before)
        self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1', 'DELETE')
        self.assertEqual(self.call('/api/v1/emprestimos/contratar', 'POST', request, 'sem-consentimento').status_code, 403)

    def test_chg11_ca06_ofertas_e_pix_preservam_politicas(self):
        """Dado motor compartilhado; Quando oferta/Pix forem inelegíveis; Então nenhum consumidor libera crédito."""
        self.autorizar('ACC-01', ofertas=True)
        for extra in ({}, {'valor_brl': 1000, 'prazo_meses': 12}):
            response = self.call('/api/v1/ofertas/disparar', 'POST', {'conta_id': 'ACC-01', 'modalidade': 'CREDITO_PESSOAL', **extra})
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json()['erro']['codigo'], 'VULNERABILIDADE_ALTA')
        self.assertEqual(self.call('/api/v1/notificacoes/ACC-01').json()['dados']['itens'], [])
        query = self.call('/api/v1/pix/destinatarios/consultar', 'POST', {'conta_id': 'ACC-01', 'chave_pix': 'destino.demo@example.invalid', 'valor_brl': 1000}).json()['dados']['consulta_id']
        self.call('/api/v1/pix/destinatarios/confirmar', 'POST', {'conta_id': 'ACC-01', 'consulta_id': query, 'confirmo_destinatario': True})
        forms = self.call(f'/api/v1/pix/{query}/formas-pagamento')
        self.assertEqual(forms.status_code, 200)
        self.assertEqual([f['tipo'] for f in forms.json()['dados']['formas']], ['SALDO'])
        self.autorizar('ACC-02', ofertas=True)
        response = self.call('/api/v1/ofertas/disparar', 'POST', {'conta_id': 'ACC-02', 'modalidade': 'CREDITO_PESSOAL', 'valor_brl': 100000, 'prazo_meses': 12})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()['erro']['codigo'], 'PRO_FORMA_EXCEDE_CAPACIDADE')
        self.assertEqual(self.call('/api/v1/notificacoes/ACC-02').json()['dados']['itens'], [])

    def test_chg11_ca07_nomes_e_identidades_publicas(self):
        """Dado código reorganizado; Quando localizar operações; Então nomes são explícitos e contratos técnicos estáveis."""
        from app.engine.resultados import DecisaoCredito
        self.assertNotIn('status', {field.name for field in fields(DecisaoCredito)})
        for name in ('router.py','service.py','schemas.py','clients.py'):
            self.assertTrue((ROOT/'app/modules/emprestimos'/name).exists())
        self.assertFalse((ROOT/'app/modules/emprestimos/repository.py').exists())
        self.assertFalse((ROOT/'app/services/core.py').exists())
        self.assertTrue(hasattr(self.app.state.services.emprestimos, 'listar_contratos_da_conta'))
        schema = self.client.get('/openapi.json').json()
        original = json.loads((ROOT/'tests/fixtures/openapi-v1-chg05.json').read_text(encoding='utf-8'))
        for path, methods in original['paths'].items():
            for method, operation in methods.items():
                self.assertEqual(schema['paths'][path][method]['operationId'], operation['operationId'])
        for component in ('Offer', 'Simulation', 'Contract', 'ExternalLoan'):
            self.assertEqual(schema['components']['schemas'][component], original['components']['schemas'][component])
        for path in ('/api/v1/saude', '/api/v1/demo/estado', '/api/v1/contas', '/api/v1/motor/regras', f'/api/v1/observabilidade/eventos?correlation_id={uuid4()}'):
            response = self.call(path)
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.json()['auditoria']['aplicavel'])
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM audit_evidencias').fetchone()[0], 0)

    def test_chg11_ca09_documentacao_dto_e_relogios(self):
        """Dado contrato novo e relógio injetado; Quando validar/emitir; Então DTO, exemplos e tempos são coerentes."""
        from openapi_spec_validator import validate
        from pydantic import ValidationError
        from app.schemas import RespostaSimulacao
        from app.shared.finance import parse_stamp
        schema = self.client.get('/openapi.json').json()
        validate(schema)
        operation = schema['paths']['/api/v1/emprestimos/simular']['post']
        examples = operation['responses']['200']['content']['application/json']['examples']
        self.assertEqual(set(examples), {'aprovada', 'negada'})
        for sample in examples.values(): RespostaSimulacao.model_validate(sample['value'])
        invalid = copy.deepcopy(examples['aprovada']['value'])
        invalid['dados']['aprovada'] = False
        with self.assertRaises(ValidationError): RespostaSimulacao.model_validate(invalid)
        self.autorizar('ACC-02')
        self.now = datetime(2032, 2, 29, 12, tzinfo=timezone.utc)
        response = self.simular().json()
        RespostaSimulacao.model_validate(response)
        with self.app.state.store.connect() as db:
            saved = db.execute('SELECT * FROM simulacoes_credito WHERE simulacao_id=?', (response['dados']['simulacao_id'],)).fetchone()
        self.assertEqual(parse_stamp(saved['criada_em']), self.now)
        self.assertEqual(parse_stamp(saved['expira_em']) - parse_stamp(saved['criada_em']), timedelta(seconds=600))
        audit_time = parse_stamp(response['auditoria']['timestamp_utc'])
        self.assertLess(abs((datetime.now(timezone.utc) - audit_time).total_seconds()), 30)
        self.assertNotEqual(audit_time.year, self.now.year)

    def test_chg11_ca10_banco_existente_e_replay_historico(self):
        """Dado banco com evidência e replay antigo; Quando reabrir; Então preservar DDL/hash/status histórico."""
        from tests.http_server import LiveClient as TestClient
        from app.main import create_app
        from app.storage.database import canonical
        from app.shared.finance import stamp
        self.autorizar('ACC-02')
        simulation = self.simular().json()['dados']
        request = {'conta_id': 'ACC-02', 'simulacao_id': simulation['simulacao_id'], 'aceito_condicoes': True, 'ciencia_alerta': False}
        response = self.call('/api/v1/emprestimos/contratar', 'POST', request, 'atual').json()
        old_response = copy.deepcopy(response)
        old_response.update(dados={}, erro={'codigo': 'VULNERABILIDADE_ALTA', 'mensagem': 'Recusa histórica', 'detalhes': {}, 'recuperavel': True})
        fingerprint = hashlib.sha256(canonical({'metodo': 'POST', 'rota': '/api/v1/emprestimos/contratar', 'conta': 'ACC-02', 'body': request}).encode()).hexdigest()
        with self.app.state.store.transaction() as db:
            db.execute('INSERT INTO idempotencia_requisicoes(sessao_id,chave,metodo,rota,request_hash,response_status,response_json,criada_em) VALUES(?,?,?,?,?,?,?,?)', (self.session, 'historico-403', 'POST', '/api/v1/emprestimos/contratar', fingerprint, 403, canonical(old_response), stamp()))
            evidence = [dict(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')]
            ddl = [dict(r) for r in db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name')]
        self.assertEqual(ddl, __import__('tests.evolution',fromlist=['expected_ddl']).expected_ddl())
        reopened = create_app(str(Path(self.temp.name)/'test.db'), clock=lambda: self.now)
        with TestClient(reopened) as client:
            replay = client.post('/api/v1/emprestimos/contratar', json=request, headers=self.headers | {'Idempotency-Key': 'historico-403'})
            self.assertEqual(replay.status_code, 403)
            self.assertEqual(replay.json(), old_response)
            self.assertEqual(replay.headers['Idempotency-Replayed'], 'true')
        with reopened.state.store.connect() as db:
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY sequencia')], evidence)
            for proof in evidence:
                self.assertEqual(hashlib.sha256(proof['documento_canonico_json'].encode()).hexdigest(), proof['hash_sha256'])


@unittest.skipUnless(browser_helpers.AVAILABLE, 'Dependências de navegador ausentes')
class ApresentacaoDecisao(unittest.TestCase):
    setUp = browser_helpers.BrowserAcceptance.setUp
    stop_server = browser_helpers.BrowserAcceptance.stop_server
    tearDown = browser_helpers.BrowserAcceptance.tearDown
    enter = browser_helpers.BrowserAcceptance.enter
    open_credit = browser_helpers.BrowserAcceptance.open_credit

    def test_chg11_ca08_ui_nao_confunde_200_com_aprovacao(self):
        """Dado devedor no simulador; Quando simular; Então mostrar negativa em 200 sem contratar e preservar Fluxo."""
        self.enter()
        self.page.locator('[data-action=debts]').click()
        self.page.get_by_role('button', name='Autorizar e continuar').click()
        self.page.get_by_text('Contratos consolidados', exact=True).wait_for()
        self.page.get_by_role('button', name='Voltar', exact=True).first.click()
        self.page.locator('.home-top').wait_for()
        self.open_credit()
        self.page.get_by_role('button', name='Simular', exact=True).click()
        self.page.wait_for_function("state.screen==='denied' && selectedHTTP?.status===200")
        self.page.wait_for_function('flowPresentation.timer===null')
        self.assertEqual(self.page.locator('#http-status').inner_text(), '200 OK')
        self.assertIn('Dinheiro novo indisponível', self.page.locator('#screen').inner_text())
        self.assertEqual(self.page.locator('#screen form[data-form=contract]').count(), 0)
        self.assertIsNone(self.page.evaluate('state.simulation'))
        self.assertTrue(self.page.evaluate("state.events.some(c=>c.endpoint==='/api/v1/motor/avaliacoes' && c.status_http===200)"))
        self.assertEqual(self.page.locator('[data-step=N2_VULNERABILIDADE]').count(),0)
        self.assertEqual(self.page.evaluate('selectedHTTP.response.motor_decisao.resultado'), 'NEGADO')
        self.page.screenshot(path='artifacts/browser/chg11-negativa-200.png', full_page=True)
        generation = self.page.evaluate('flowContext.id')
        self.page.locator('.tools summary').click()
        self.page.get_by_role('button', name='Regras do Motor', exact=True).click()
        self.page.wait_for_function("selectedHTTP?.path==='/api/v1/motor/regras'")
        self.assertEqual(self.page.evaluate('flowContext.id'), generation)
        self.page.get_by_role('button', name='Fechar ferramenta', exact=True).click()
        for status, description in [(201, 'Created'), (403, 'Forbidden'), (422, 'Unprocessable Content'), (503, 'Service Unavailable')]:
            self.page.evaluate('s=>showHTTP("/exemplo-documental","POST",{},selectedHTTP.response,s,1)', status)
            self.assertEqual(self.page.locator('#http-status').inner_text(), f'{status} {description}')
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.assertLessEqual(self.page.evaluate('document.scrollingElement.scrollWidth'), 391)
        # A previously visited simulation screen must not resurrect an invalidated approval.
        self.page.evaluate("state.stack.push('simulation')")
        self.page.get_by_role('button', name='Voltar', exact=True).first.click()
        self.assertEqual(self.page.locator('#screen form[data-form=contract]').count(), 0)
        self.assertIn('Dinheiro novo indisponível', self.page.locator('#screen').inner_text())


if __name__ == '__main__':
    unittest.main()
