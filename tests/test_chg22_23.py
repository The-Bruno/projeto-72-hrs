"""Aceites incrementais CHG-22/23 com TCP, persistência e efeitos financeiros reais."""
import hashlib
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from tests import test_acceptance_sdd as helpers
from app.shared.errors import DomainError
from app.shared.finance import cents


class PixCardAcceptance(unittest.TestCase):
    setUp=helpers.HttpAcceptance.setUp
    tearDown=helpers.HttpAcceptance.tearDown
    call=helpers.HttpAcceptance.call
    consent=helpers.HttpAcceptance.consent
    preferences=helpers.HttpAcceptance.preferences
    pix=helpers.HttpAcceptance.pix
    simulate=helpers.HttpAcceptance.simulate

    def card_quote(self,query,value=1000,months=6):
        return self.call('/api/v1/cartoes/pix/simular','POST',dict(conta_id=self.headers['X-Conta-ID'],consulta_id=query,valor_brl=value,prazo_meses=months))

    def body(self,query,quote):
        return dict(conta_id=self.headers['X-Conta-ID'],consulta_id=query,forma_pagamento='CARTAO',
            simulacao_cartao_id=quote.json()['dados']['simulacao_cartao_id'],aceito_condicoes=True)

    def pay(self,body,key='card-test'):
        return self.call('/api/v1/pix/confirmar','POST',body,key)

    def prepare(self,value=1000,months=6):
        self.consent();self.preferences();query=self.pix(value)
        quote=self.card_quote(query,value,months)
        self.assertEqual(quote.status_code,200,quote.text)
        return query,quote,self.body(query,quote)

    def counts(self):
        with self.app.state.store.connect() as db:
            return {table:db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                for table in ('pix_transacoes','contratos_credito','cartoes_operacoes_pix','cartoes_parcelas_pix')}

    def test_ca65_01_cnpj_catalog_and_confirmation(self):
        from app.modules.pix.catalog import DEFAULT_CNPJ
        def lookup(key):return self.call('/api/v1/pix/destinatarios/consultar','POST',dict(conta_id='ACC-02',chave_pix=key,valor_brl=50))
        first=lookup(DEFAULT_CNPJ);masked=lookup(f'{DEFAULT_CNPJ[:2]}.{DEFAULT_CNPJ[2:5]}.{DEFAULT_CNPJ[5:8]}/{DEFAULT_CNPJ[8:12]}-{DEFAULT_CNPJ[12:]}')
        self.assertEqual(first.status_code,200)
        self.assertEqual(first.json()['dados']['destinatario'],masked.json()['dados']['destinatario'])
        self.assertIn('Fictício',first.json()['dados']['destinatario']['nome_ficticio'])
        self.assertEqual(self.call(f"/api/v1/pix/{first.json()['dados']['consulta_id']}/formas-pagamento").status_code,409)
        unknown=lookup('00000000000000');self.assertEqual(unknown.status_code,404)
        self.assertNotIn('exemplos',unknown.text)

    def test_ca65_02_migration_preserves_old_data_and_reopen(self):
        self.consent();self.preferences();q=self.pix()
        self.call('/api/v1/pix/confirmar','POST',dict(conta_id='ACC-02',consulta_id=q,forma_pagamento='SALDO'),'old-saldo')
        with self.app.state.store.connect() as db:
            old_audit=[tuple(r) for r in db.execute('SELECT * FROM audit_evidencias')]
            old_payments=[tuple(r) for r in db.execute('SELECT * FROM pix_transacoes')]
        from app.infrastructure.persistence.database import Store
        reopened=Store(self.app.state.store.path)
        with reopened.connect() as db:
            self.assertEqual(old_audit,[tuple(r) for r in db.execute('SELECT * FROM audit_evidencias')])
            self.assertEqual(old_payments,[tuple(r) for r in db.execute('SELECT * FROM pix_transacoes')])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM cartoes_credito').fetchone()[0],3)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_destinatarios').fetchone()[0],3)
            self.assertEqual([r[0] for r in db.execute('SELECT versao FROM schema_migrations')],[1,2,3,4,5,6])

    def test_legacy_pix_fingerprint_and_replay_remain_compatible(self):
        from app.infrastructure.persistence.database import canonical
        self.consent();self.preferences()
        for form in ('SALDO','CREDITO'):
            with self.subTest(form=form):
                query=self.pix(1000)
                simulation=None
                if form=='CREDITO':
                    quote=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',
                        modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='PIX',consulta_pix_id=query))
                    simulation=quote.json()['dados']['simulacao_id']
                # Os sete campos do contrato anterior, sem o campo opcional novo de cartão.
                legacy=dict(conta_id='ACC-02',consulta_id=query,forma_pagamento=form,tipo_pix='IMEDIATO',
                    simulacao_id=simulation,aceito_condicoes=form=='CREDITO',ciencia_alerta=False)
                expected=hashlib.sha256(canonical(dict(metodo='POST',rota='/api/v1/pix/confirmar',
                    conta='ACC-02',body=legacy)).encode()).hexdigest()
                key='legacy-'+form
                first=self.pay(legacy,key);self.assertEqual(first.status_code,201,first.text)
                before=self.counts()
                with self.app.state.store.connect() as db:
                    saved=db.execute('SELECT request_hash FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?',
                        (self.session,key)).fetchone()[0]
                self.assertEqual(saved,expected)
                # Omissão e null continuam equivalentes, sem novo Pix nem novo contrato.
                replay=self.pay(dict(legacy,simulacao_cartao_id=None),key)
                self.assertEqual(replay.status_code,201,replay.text)
                self.assertEqual(replay.headers.get('Idempotency-Replayed'),'true')
                self.assertEqual(replay.json(),first.json());self.assertEqual(self.counts(),before)

    def test_ca65_03_removed_text_and_reference_time(self):
        html=self.client.get('/').text
        self.assertNotIn('Exemplos fictícios: destino.demo@example.invalid',html)
        self.assertNotIn('Demonstração: carência de referência',html)
        self.app.state.store.mode='REFERENCIA';self.consent();self.preferences()
        q=self.pix(1000);r=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']
        self.assertEqual([f['tipo'] for f in r['formas']],['SALDO'])
        self.assertEqual(r['credito_omitido_codigo'],'CARENCIA_PIX_ATIVA')
        self.assertEqual(r['carencia_efetiva_horas'],24)
        self.now+=timedelta(hours=24);q=self.pix(1000)
        self.assertEqual(len(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']),3)

    def test_ca66_01_contextual_consent_and_expiry(self):
        self.preferences();q=self.pix(1000)
        r=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']
        self.assertTrue(r['autorizar_fontes']);self.assertEqual(r['credito_omitido_codigo'],'CONSENTIMENTO_OF_AUSENTE')
        self.assertEqual(self.counts()['pix_transacoes'],0)
        self.consent()
        self.assertEqual(len(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']),3)
        self.now+=timedelta(minutes=11)
        self.assertEqual(self.call(f'/api/v1/pix/{q}/formas-pagamento').status_code,409)

    def test_ca66_02_concrete_causes_and_technical_failure(self):
        q=self.pix(1000)
        self.assertEqual(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['credito_omitido_codigo'],'PIX_NAO_AUTORIZADO')
        self.consent();self.preferences();self.app.state.store.failed_sources={'SCR_BACEN'}
        r=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']
        self.assertEqual(len(r['formas']),1)
        self.assertTrue(all(reason['indisponibilidade_tecnica'] for reason in r['motivos_por_instrumento'].values()))

    def test_ca66_03_and_ca67_04_personal_loan_is_not_card(self):
        self.consent();self.preferences();q=self.pix(1000)
        quote=self.call('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='PIX',consulta_pix_id=q))
        before=self.counts()
        payment=self.pay(dict(conta_id='ACC-02',consulta_id=q,forma_pagamento='CREDITO',simulacao_id=quote.json()['dados']['simulacao_id'],aceito_condicoes=True))
        self.assertEqual(payment.status_code,201,payment.text)
        self.assertTrue(payment.json()['dados']['contrato_id'])
        after=self.counts();self.assertEqual(after['contratos_credito'],before['contratos_credito']+1)
        self.assertEqual(after['cartoes_operacoes_pix'],0)

    def test_ca66_04_and_ca68_08_real_http_parentage_and_inline(self):
        q,quote,body=self.prepare();payment=self.pay(body)
        self.assertEqual(payment.status_code,201,payment.text)
        calls=self.call('/api/v1/observabilidade/interacoes/'+payment.json()['meta']['interacao_id']+'/chamadas').json()['dados']['itens']
        lookup={c['call_id']:c for c in calls}
        for c in calls:
            if c['parent_call_id']:
                self.assertEqual(lookup[c['parent_call_id']]['servico_destino'],c['servico_origem'])
        self.assertTrue(any(c['servico_origem']=='pix' and c['servico_destino']=='cartoes' for c in calls))
        self.assertTrue(any(c['servico_origem']=='cartoes' and c['servico_destino']=='motor_credito' for c in calls))
        html=self.client.get('/');self.assertEqual(html.headers['Cache-Control'],'no-store');self.assertNotIn('/static/',html.text)

    def test_ca67_01_three_distinct_instruments(self):
        self.consent();self.preferences();q=self.pix(1000)
        forms=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['formas']
        self.assertEqual([f['tipo'] for f in forms],['SALDO','CARTAO','CREDITO'])
        self.assertEqual(forms[1]['limite_disponivel_brl'],6000)

    def test_ca67_02_card_independent_of_loan_and_minimum(self):
        from app.infrastructure.persistence.database import PRODUCTS
        self.consent()
        self.call('/api/v1/consentimentos/ofertas/ACC-02','PUT',dict(texto_versao='OFERTAS-1',versao_esperada=0,modalidades={p:False for p in PRODUCTS},ofertas_credito_pix=True))
        q=self.pix(50);forms=self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']
        self.assertEqual([f['tipo'] for f in forms['formas']],['SALDO','CARTAO'])
        self.assertEqual(forms['motivos_por_instrumento']['CREDITO']['codigo'],'OFERTA_NAO_AUTORIZADA')
        self.call('/api/v1/consentimentos/ofertas/ACC-02','PUT',dict(texto_versao='OFERTAS-1',versao_esperada=1,modalidades={p:True for p in PRODUCTS},ofertas_credito_pix=True))
        self.assertEqual(self.call(f'/api/v1/pix/{q}/formas-pagamento').json()['dados']['credito_omitido_codigo'],'VALOR_MINIMO_EMPRESTIMO')

    def test_ca67_03_card_consumes_total_no_balance_or_loan(self):
        q,quote,body=self.prepare();before=self.counts();payment=self.pay(body)
        self.assertEqual(payment.status_code,201,payment.text)
        data=payment.json()['dados'];self.assertIsNone(data['contrato_id'])
        parcels=self.call(f"/api/v1/cartoes/operacoes-pix/{data['operacao_cartao_id']}/parcelas").json()['dados']
        self.assertEqual(sum(cents(p['valor_brl']) for p in parcels['parcelas']),cents(quote.json()['dados']['total_financiado_brl']))
        self.assertEqual(parcels['limite']['limite_disponivel_brl'],4928.84)
        self.assertEqual(self.counts()['contratos_credito'],before['contratos_credito'])
        self.assertEqual(next(a for a in self.call('/api/v1/contas').json()['dados']['itens'] if a['conta_id']=='ACC-02')['saldo_brl'],3200)
        self.assertTrue(all(p['vencimento']>'2026-12-24' for p in parcels['parcelas']))

    def test_ca67_05_total_with_interest_can_exceed_limit(self):
        q,quote,body=self.prepare(6000,12)
        self.assertFalse(quote.json()['dados']['aprovada'])
        self.assertIn('LIMITE_CARTAO_INSUFICIENTE',[r['codigo'] for r in quote.json()['dados']['motivos']])
        self.assertEqual(self.pay(body).status_code,422)
        self.assertEqual(self.counts()['pix_transacoes'],0)

    def test_ca68_01_sicoob_revokes_old_card_approval(self):
        q,quote,body=self.prepare()
        self.call('/external/banco-externo/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',valor_brl=24000,prazo_meses=12),'sicoob')
        result=self.pay(body)
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(self.counts()['pix_transacoes'],0)

    def test_ca68_02_replay_account_and_query_exclusivity(self):
        q,quote,body=self.prepare();first=self.pay(body);second=self.pay(body)
        self.assertEqual(first.json(),second.json())
        self.assertEqual(self.pay(dict(body,ciencia_alerta=True)).status_code,409)
        self.assertEqual(self.pay(dict(conta_id='ACC-02',consulta_id=q,forma_pagamento='SALDO'),'other-form').status_code,409)
        self.headers['X-Conta-ID']='ACC-03'
        self.assertEqual(self.call(f"/api/v1/cartoes/operacoes-pix/{first.json()['dados']['operacao_cartao_id']}/parcelas").status_code,404)
        self.assertEqual(self.counts()['pix_transacoes'],1)

    def test_ca68_03_concurrent_loan_card_capacity(self):
        q,quote,body=self.prepare(1500,1)
        loan=self.simulate(1000).json()['dados']['simulacao_id']
        def loan_pay():return self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=loan,aceito_condicoes=True),'parallel-loan')
        with ThreadPoolExecutor(max_workers=2) as pool:
            a=pool.submit(self.pay,body);b=pool.submit(loan_pay);results=[a.result(),b.result()]
        self.assertEqual(sorted(r.status_code for r in results),[201,422],[r.text for r in results])
        panel=self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=MOTOR_CREDITO_RISCO').json()['dados']
        self.assertLessEqual(panel['indice_comprometimento_renda_pct'],35)

    def test_ca68_04_definite_failure_releases_both_reserves(self):
        q,quote,body=self.prepare()
        async def reject(ctx,body):raise DomainError(422,'FALHA_DEFINITIVA_TESTE','Pagamento recusado antes de qualquer efeito.')
        with patch.object(self.app.state.services.operacoes,'efetivar_pix',reject):result=self.pay(body)
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(self.counts()['pix_transacoes'],0)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT estado FROM cartoes_reservas_pix').fetchone()[0],'CANCELADA')
            self.assertEqual(db.execute('SELECT estado FROM motor_reservas_capacidade').fetchone()[0],'LIBERADA')

    def test_ca68_05_lost_response_restart_reconciles_once(self):
        q,quote,body=self.prepare();original=self.app.state.transport.chamar
        async def lost(ctx,method,path,*args,**kwargs):
            result=await original(ctx,method,path,*args,**kwargs)
            if path=='/api/v1/operacoes/pix/efetivar':raise DomainError(503,'RESULTADO_A_CONFIRMAR','Resposta perdida após pagamento.')
            return result
        with patch.object(self.app.state.transport,'chamar',lost):result=self.pay(body)
        self.assertEqual(result.status_code,202,result.text)
        self.assertEqual(self.counts()['pix_transacoes'],1)
        self.assertEqual(self.counts()['cartoes_operacoes_pix'],0)
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT estado FROM cartoes_reservas_pix').fetchone()[0],'RESERVADA')
        path=self.app.state.store.path
        self.client.__exit__(None,None,None)
        from app.main import create_app
        from tests.http_server import LiveClient
        self.app=create_app(path,clock=lambda:self.now)
        self.client=LiveClient(self.app);self.client.__enter__()
        result=self.call(f'/api/v1/pix/{q}/reconciliar','POST')
        self.assertEqual(result.status_code,201,result.text)
        again=self.call(f'/api/v1/pix/{q}/reconciliar','POST')
        self.assertEqual(result.json()['dados'],again.json()['dados'])
        self.assertEqual(self.counts()['pix_transacoes'],1);self.assertEqual(self.counts()['cartoes_operacoes_pix'],1)
        self.assertEqual(self.pay(body).status_code,201)

    def test_ca68_06_gold_shared_and_reserve_not_double_counted(self):
        q,quote,body=self.prepare();self.assertEqual(self.pay(body).status_code,201)
        results=[self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor='+consumer).json()['dados'] for consumer in ('APP_PF_BANESTES','MOTOR_CREDITO_RISCO','CRM_OFERTAS_602')]
        self.assertEqual(len({r['execucao_id'] for r in results}),1)
        self.assertEqual(results[0]['divida_total_consolidada_brl'],10071.16)
        self.assertEqual(results[0]['parcela_mensal_consolidada_brl'],778.53)
        self.assertEqual(sum(c['modalidade']=='CARTAO_PIX' for c in results[0]['contratos']),1)
        loan=self.simulate().json()
        self.assertEqual(loan['motor_decisao']['prospectiva']['antes']['parcela_mensal_consolidada_brl'],778.53)
        january=next(r for r in results[0]['evolucao_mensal'] if r['competencia']=='2027-01')
        self.assertEqual(january['parcela_mensal_brl'],778.53)

    def test_card_partial_confirmation_not_double_counted_in_risk(self):
        q,quote,body=self.prepare();original=self.app.state.transport.chamar
        async def fail_link(ctx,method,path,*args,**kwargs):
            if path.startswith('/api/v1/motor/capacidade/reservas/') and path.endswith('/efetivar'):
                raise DomainError(503,'DEPENDENCIA_INDISPONIVEL','Vínculo ainda não confirmado.')
            return await original(ctx,method,path,*args,**kwargs)
        with patch.object(self.app.state.transport,'chamar',fail_link):result=self.pay(body)
        self.assertEqual(result.status_code,202,result.text)
        self.assertEqual(self.counts()['cartoes_operacoes_pix'],1)
        loan=self.simulate().json()
        self.assertEqual(loan['motor_decisao']['prospectiva']['antes']['parcela_mensal_consolidada_brl'],778.53)
        self.assertEqual(self.call(f'/api/v1/pix/{q}/reconciliar','POST').status_code,201)

    def test_pending_key_conflict_and_uncertainty_preserves_reserves(self):
        q,quote,body=self.prepare();original=self.app.state.transport.chamar
        async def unknown(ctx,method,path,*args,**kwargs):
            if path=='/api/v1/operacoes/pix/efetivar':raise DomainError(503,'RESULTADO_A_CONFIRMAR','Resultado desconhecido.')
            return await original(ctx,method,path,*args,**kwargs)
        with patch.object(self.app.state.transport,'chamar',unknown):result=self.pay(body)
        self.assertEqual(result.status_code,202,result.text)
        self.assertEqual(self.pay(dict(body,ciencia_alerta=True)).status_code,409)
        self.assertEqual(self.call('/api/v1/emprestimos/contratar','POST',dict(conta_id='ACC-02',simulacao_id=body['simulacao_cartao_id'],aceito_condicoes=True),'card-test').status_code,409)
        self.app.state.transport.active_mutations['unknown-command']=(self.session,'ACC-02')
        try:self.assertEqual(self.call(f'/api/v1/pix/{q}/reconciliar','POST').status_code,202)
        finally:self.app.state.transport.active_mutations.clear()
        with self.app.state.store.connect() as db:self.assertEqual(db.execute('SELECT estado FROM cartoes_reservas_pix').fetchone()[0],'RESERVADA')
        self.assertEqual(self.call(f'/api/v1/pix/{q}/reconciliar','POST').status_code,409)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT estado FROM cartoes_reservas_pix').fetchone()[0],'CANCELADA')
            self.assertEqual(db.execute('SELECT estado FROM motor_reservas_capacidade').fetchone()[0],'LIBERADA')

    def test_two_card_queries_cannot_exceed_single_limit(self):
        self.consent();self.preferences()
        queries=[self.pix(5000) for _ in range(2)]
        quotes=[self.card_quote(q,5000,12) for q in queries]
        self.assertTrue(all(r.json()['dados']['aprovada'] for r in quotes))
        bodies=[self.body(q,r) for q,r in zip(queries,quotes)]
        with ThreadPoolExecutor(2) as pool:results=list(pool.map(lambda pair:self.pay(pair[1],'limit-'+str(pair[0])),enumerate(bodies)))
        self.assertEqual(sorted(r.status_code for r in results),[201,422],[r.text for r in results])
        self.assertEqual(self.counts()['pix_transacoes'],1)
        result=self.call('/api/v1/cartoes/ACC-02/operacoes-pix').json()['dados']
        self.assertGreaterEqual(result['limite']['limite_disponivel_brl'],0)

    def test_debtor_and_saver_card_prospective_risk(self):
        for account,amount in (('ACC-01',100),('ACC-03',6000)):
            self.headers['X-Conta-ID']=account
            self.call(f'/api/v1/consentimentos/open-finance/{account}','POST',dict(autorizar=True,versao_esperada=0))
            from app.infrastructure.persistence.database import PRODUCTS
            self.call(f'/api/v1/consentimentos/ofertas/{account}','PUT',dict(texto_versao='OFERTAS-1',versao_esperada=0,modalidades={p:True for p in PRODUCTS},ofertas_credito_pix=True))
            q=self.call('/api/v1/pix/destinatarios/consultar','POST',dict(conta_id=account,chave_pix='destino.demo@example.invalid',valor_brl=amount)).json()['dados']['consulta_id']
            self.call('/api/v1/pix/destinatarios/confirmar','POST',dict(conta_id=account,consulta_id=q,confirmo_destinatario=True))
            quote=self.card_quote(q,amount,1)
            self.assertEqual(quote.status_code,200,quote.text)
            self.assertFalse(quote.json()['dados']['aprovada'])
            expected='VULNERABILIDADE_ALTA' if account=='ACC-01' else 'PRO_FORMA_EXCEDE_CAPACIDADE'
            self.assertIn(expected,[r['codigo'] for r in quote.json()['dados']['motivos']])

    def test_card_diagram_matches_quote_and_payment_tcp(self):
        self.consent();self.preferences();q=self.pix(1000)
        self.call(f'/api/v1/pix/{q}/formas-pagamento')
        graph=self.call('/api/v1/documentacao/cenarios/SC-10/fluxograma').json()['dados']
        from app.modules.documentacao.grafos import inventario
        from app.modules.documentacao.paridade import conferir_sequencia,trecho_http
        quote=self.card_quote(q,1000,6)
        for response,endpoint,occurrence in ((quote,'/api/v1/cartoes/pix/simular',1),(self.pay(self.body(q,quote)),'/api/v1/pix/confirmar',1)):
            observed=self.call('/api/v1/observabilidade/interacoes/'+response.json()['meta']['interacao_id']+'/chamadas').json()['dados']['itens']
            conferir_sequencia(trecho_http(graph,endpoint,occurrence),observed,inventario(self.app.openapi()))

    def test_resume_without_payment_cancels_after_revocation(self):
        q,quote,body=self.prepare();original=self.app.state.transport.chamar
        async def unknown(ctx,method,path,*args,**kwargs):
            if path=='/api/v1/operacoes/pix/efetivar':raise DomainError(503,'RESULTADO_A_CONFIRMAR','Queda antes da entrega.')
            return await original(ctx,method,path,*args,**kwargs)
        with patch.object(self.app.state.transport,'chamar',unknown):self.assertEqual(self.pay(body).status_code,202)
        # Fotografia de reinício antes de enviar o pagamento, com reservas já persistidas.
        with self.app.state.store.transaction() as db:db.execute("UPDATE pix_financiamentos_fluxos SET estado='RESERVADA'")
        self.call('/api/v1/consentimentos/open-finance/ACC-02?versao_esperada=1','DELETE')
        self.assertEqual(self.call(f'/api/v1/pix/{q}/reconciliar','POST').status_code,409)
        self.assertEqual(self.counts()['pix_transacoes'],0)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT estado FROM motor_reservas_capacidade').fetchone()[0],'LIBERADA')

    def test_changed_card_policy_invalidates_quote(self):
        q,quote,body=self.prepare()
        with self.app.state.store.transaction() as db:db.execute("UPDATE cartoes_politicas_pix SET taxa_parcelada_decimal='0.025'")
        response=self.pay(body)
        self.assertEqual(response.status_code,409,response.text)
        self.assertEqual(self.counts()['pix_transacoes'],0)

    def test_rounding_and_invoice_dates_all_card_terms(self):
        from app.modules.cartoes.finance import quote
        policy=dict(prazo_min=1,prazo_max=12,valor_min_centavos=1,taxa_uma_parcela_decimal='0',
            taxa_parcelada_decimal='0.02',dia_fechamento=5,dia_vencimento=10,versao='CARTAO-PIX-DEMO-1')
        for day in (4,5,24):
            today=self.now.replace(day=day)
            for months in range(1,13):
                for principal in (12,123,10000,123457,9999999):
                    with self.subTest(day=day,months=months,principal=principal):
                        result=quote(principal,months,policy,today);parcels=result['cronograma']
                        self.assertEqual(sum(p['principal_centavos'] for p in parcels),principal)
                        self.assertEqual(sum(p['valor_centavos'] for p in parcels),result['total_financiado_centavos'])
                        self.assertEqual(sum(p['juros_centavos'] for p in parcels),result['juros_centavos'])
                        self.assertTrue(all(p['valor_centavos']>0 and p['vencimento']>today.date().isoformat() for p in parcels))
                        self.assertEqual([p['vencimento'] for p in parcels],sorted(p['vencimento'] for p in parcels))
                        if months==1:self.assertEqual(result['total_financiado_centavos'],principal)

    def test_ca68_07_old_schema_migration_rollback_audit_and_new_session(self):
        from app.infrastructure.persistence.database import Store
        path=Path(self.temp.name)/'legacy.db'
        # schema.sql permanece a versão 1 histórica; impedir só o upgrade cria o banco legado.
        with patch('app.infrastructure.persistence.migrations.migrate',lambda store:None):legacy=Store(path)
        # Popular de verdade as camadas históricas antes da atualização, além de um Pix/auditoria antigos.
        self.consent()
        self.call('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES')
        with self.app.state.store.connect() as donor,legacy.transaction() as db:
            legacy_session=legacy.active()['sessao_id']
            from app.infrastructure.persistence.database import insert,uid
            from app.infrastructure.http.context import Context
            from app.shared.finance import stamp
            for table in ('consentimentos_open_finance','pipeline_execucoes','datalake_bronze_raw','datalake_silver_dividas',
                          'silver_linhagem_bronze','semantic_painel_dividas','semantic_evolucao_mensal'):
                for item in donor.execute(f'SELECT * FROM {table}'):
                    values=dict(item)
                    if 'sessao_id' in values:values['sessao_id']=legacy_session
                    insert(db,table,values)
            query,payment=uid(),uid();now=stamp(self.now)
            insert(db,'pix_consultas',dict(consulta_id=query,sessao_id=legacy_session,conta_id='ACC-02',destinatario_id='LOJA',
                valor_centavos=500,criada_em=now,confirmada_em=now,expira_em=now,correlation_id=uid()))
            insert(db,'pix_transacoes',dict(pix_id=payment,sessao_id=legacy_session,conta_id='ACC-02',consulta_id=query,forma_pagamento='SALDO',
                valor_centavos=500,valor_recebido_centavos=500,contrato_id=None,criada_em=now,correlation_id=uid()))
            db.execute("UPDATE contas SET saldo_centavos=saldo_centavos-500 WHERE sessao_id=? AND conta_id='ACC-02'",(legacy_session,))
            Context(legacy,session=legacy_session,account='ACC-02').finish(db,'PIX_CONFIRMADO',dict(pix_id=payment))
        with legacy.connect() as db:
            old=[tuple(r) for r in db.execute('SELECT * FROM contas')]
            checksum=db.execute('SELECT checksum_sha256 FROM schema_migrations').fetchone()[0]
            old_silver=[tuple(r) for r in db.execute('SELECT * FROM datalake_silver_dividas ORDER BY silver_id')]
            old_audit=[tuple(r) for r in db.execute('SELECT * FROM audit_evidencias')]
        from app.infrastructure.persistence import migrations
        original=migrations.statements
        def broken(sql):
            for statement in original(sql):yield statement
            yield 'INVALID SQL FOR ROLLBACK'
        with patch.object(migrations,'statements',broken):
            with self.assertRaises(Exception):Store(path)
        with legacy.connect() as db:
            self.assertEqual([r[0] for r in db.execute('SELECT versao FROM schema_migrations')],[1])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM pix_destinatarios').fetchone()[0],2)
        upgraded=Store(path)
        with upgraded.connect() as db:
            self.assertEqual(old,[tuple(r) for r in db.execute('SELECT * FROM contas')])
            self.assertEqual(checksum,db.execute('SELECT checksum_sha256 FROM schema_migrations WHERE versao=1').fetchone()[0])
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(old_silver,[tuple(r) for r in db.execute('SELECT * FROM datalake_silver_dividas ORDER BY silver_id')])
            self.assertEqual(old_audit,[tuple(r) for r in db.execute('SELECT * FROM audit_evidencias')])
            self.assertEqual(db.execute('SELECT pix_id FROM pix_transacoes').fetchone()[0],payment)
        self.call('/api/v1/demo/reset','POST',dict(confirmar=True),'reset-card')
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM cartoes_credito').fetchone()[0],6)
            for r in db.execute('SELECT * FROM audit_evidencias'):
                self.assertEqual(hashlib.sha256(r['documento_canonico_json'].encode()).hexdigest(),r['hash_sha256'])


if __name__=='__main__':unittest.main()
