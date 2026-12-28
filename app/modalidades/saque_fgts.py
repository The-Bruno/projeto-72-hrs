"""Modalidade #1 (Referência concluída): Saque FGTS — simular, bloqueio externo Caixa e contratar."""
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Request
from app import models as m
from app.database import one, many, stamp
from app.http import response
from app.models import cents, reais, MAX_MONEY
from app.operations import dto, require

CODIGO = 'SAQUE_FGTS'
NOME = 'Saque FGTS'
DEV_RESPONSAVEL = 'Referência pronta (CHG-49 / CHG-54)'


def calculate_saque_fgts(valor_solicitado_str, anos, fgts_data):
    valor_cents = cents(valor_solicitado_str)
    require(10_000 <= valor_cents <= MAX_MONEY, 422, 'VALOR_INVALIDO', 'Informe um valor mínimo de R$ 100,00 para Saque FGTS.')
    fgts_obj = (fgts_data or {}).get('fgts')
    require(
        bool((fgts_data or {}).get('possui_fgts') and fgts_obj and fgts_obj.get('saque_aniversario_ativo')),
        422,
        'FGTS_INELEGIVEL',
        'Saque FGTS indisponível: requer conta FGTS com Saque-Aniversário ativo na Caixa.',
    )
    avail_cents = cents(fgts_obj.get('saldo_disponivel', '0.00'))
    require(avail_cents > 0, 422, 'SALDO_FGTS_INSUFICIENTE', 'Sem saldo FGTS disponível na Caixa para antecipação.')
    rate_m = Decimal('0.0179')
    cronograma_cents = []
    cronograma_dto = []
    for k in range(1, anos + 1):
        principal_k = (valor_cents // anos) + (valor_cents % anos if k == anos else 0)
        total_k = int((Decimal(principal_k) * ((Decimal(1) + rate_m) ** (12 * k))).quantize(Decimal('1')))
        juros_k = max(0, total_k - principal_k)
        venc = date(2027 + k, 7, 1).isoformat()
        cronograma_cents.append({
            'numero_parcela': k,
            'data_vencimento': venc,
            'valor_principal': principal_k,
            'valor_juros': juros_k,
            'valor_total': total_k,
        })
        cronograma_dto.append({
            'numero_parcela': k,
            'data_vencimento': venc,
            'valor_principal': reais(principal_k),
            'valor_juros': reais(juros_k),
            'valor_total': reais(total_k),
        })
    total_bloqueio = sum(p['valor_total'] for p in cronograma_cents)
    total_juros = max(0, total_bloqueio - valor_cents)
    avg_mult = sum(((Decimal(1) + rate_m) ** (12 * k)) for k in range(1, anos + 1)) / Decimal(anos)
    max_liq = int((Decimal(avail_cents) / avg_mult).quantize(Decimal('1')))
    require(
        total_bloqueio <= avail_cents,
        422,
        'SALDO_FGTS_INSUFICIENTE',
        f'Valor total de bloqueio (R$ {reais(total_bloqueio)}) excede o saldo FGTS disponível (R$ {reais(avail_cents)}). Valor líquido máximo para {anos} ano(s): R$ {reais(max_liq)}.',
    )
    return {
        'valor_solicitado_cents': valor_cents,
        'total_bloqueio_cents': total_bloqueio,
        'cronograma_cents': cronograma_cents,
        'resumo': {
            'codigo_modalidade': CODIGO,
            'nome_modalidade': NOME,
            'valor_solicitado': reais(valor_cents),
            'quantidade_parcelas_anuais': anos,
            'taxa_juros_mensal': '0.0179',
            'valor_parcela_anual_media': reais(int((Decimal(total_bloqueio) / Decimal(anos)).quantize(Decimal('1')))),
            'total_juros': reais(total_juros),
            'valor_total_bloqueio_fgts': reais(total_bloqueio),
            'saldo_fgts_disponivel_atual': reais(avail_cents),
            'saldo_fgts_restante_estimado': reais(avail_cents - total_bloqueio),
            'valor_liquido_maximo_prazo': reais(max_liq),
            'desconto_direto_fgts': True,
            'cronograma_anual': cronograma_dto,
        },
    }


def simulate_saque_fgts(body, fgts_data, painel_sim):
    calc = calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
    return {
        'simulacao_fgts': calc['resumo'],
        'painel_dividas': painel_sim,
        'alertas_risco': painel_sim.get('alertas_risco', []),
        'pode_contratar': True,
        'ciencia_formal_obrigatoria': True,
    }


def contract_saque_fgts(operations, client_id, body, calc, bloqueio_caixa, painel_sim):
    valor_cents = calc['valor_solicitado_cents']
    parcela_ref = calc['cronograma_cents'][0]['valor_total']
    now_iso = stamp()
    with operations.db.transaction() as db:
        dest = operations.account(db, body.id_conta_destino, client_id, active=True)
        require(dest['saldo_atual'] + valor_cents <= MAX_MONEY, 422, 'LIMITE_MONETARIO', 'O saldo da conta ultrapassaria o limite do modelo.')
        cursor = db.execute(
            """INSERT INTO emprestimos
               (id_cliente,id_conta_destino,codigo_modalidade,valor_solicitado,valor_liberado,taxa_juros_mensal,quantidade_parcelas,valor_parcela,status_emprestimo,contratado_em)
               VALUES(?,?,'SAQUE_FGTS',?,?,179,?,?,'APROVADO',?)""",
            (client_id, dest['id_conta'], valor_cents, valor_cents, body.quantidade_parcelas, parcela_ref, now_iso),
        )
        loan_id = cursor.lastrowid
        for p in calc['cronograma_cents']:
            db.execute(
                """INSERT INTO parcelas_emprestimo
                   (id_emprestimo,numero_parcela,data_vencimento,valor_principal,valor_juros,valor_total,valor_pago,pago_em,status_parcela)
                   VALUES(?,?,?,?,?,?,0,NULL,'PENDENTE')""",
                (loan_id, p['numero_parcela'], p['data_vencimento'], p['valor_principal'], p['valor_juros'], p['valor_total']),
            )
        new_balance = dest['saldo_atual'] + valor_cents
        db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?', (new_balance, dest['id_conta']))
        operations.db.ledger(db, dest['id_conta'], 'EMPRESTIMO_CREDITO', 'CREDITO', valor_cents, new_balance, occurred=now_iso)
        loan_row = one(db, 'SELECT * FROM emprestimos WHERE id_emprestimo=?', (loan_id,))
        parcel_rows = many(db, 'SELECT * FROM parcelas_emprestimo WHERE id_emprestimo=? ORDER BY numero_parcela', (loan_id,))
    return {
        'emprestimo': dto(loan_row),
        'parcelas': [dto(p) for p in parcel_rows],
        'bloqueio_caixa': bloqueio_caixa,
        'saldo_conta_atual': reais(new_balance),
        'alertas_risco': painel_sim.get('alertas_risco', []),
    }


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])

    @router.post('/api/v1/clientes/{id_cliente}/saque-fgts/simular', response_model=m.Envelope)
    async def simulate(request: Request, id_cliente: m.Id, body: m.SaqueFgtsSimulateInput):
        client_fn(request, id_cliente)
        operations.require_external_authorization(id_cliente, 'CAIXA_FGTS')
        fgts_data = await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/fgts')
        calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
        painel_sim = await transport.call(
            request,
            'POST',
            f'/api/v1/capacidades/painel-dividas/{id_cliente}/simular',
            {
                'codigo_modalidade': CODIGO,
                'valor_solicitado': body.valor_solicitado,
                'quantidade_parcelas': body.quantidade_parcelas,
                'consumidor': 'MOTOR_CREDITO_FGTS',
            },
        )
        return response(request, simulate_saque_fgts(body, fgts_data, painel_sim))

    @router.post('/api/v1/clientes/{id_cliente}/saque-fgts/contratar', response_model=m.Envelope, status_code=201)
    async def contract(request: Request, id_cliente: m.Id, body: m.SaqueFgtsContractInput):
        client_fn(request, id_cliente)
        operations.require_external_authorization(id_cliente, 'CAIXA_FGTS')
        operations.validate_active_account(id_cliente, body.id_conta_destino)
        fgts_data = await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/fgts')
        calc = calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
        painel_sim = await transport.call(
            request,
            'POST',
            f'/api/v1/capacidades/painel-dividas/{id_cliente}/simular',
            {
                'codigo_modalidade': CODIGO,
                'valor_solicitado': body.valor_solicitado,
                'quantidade_parcelas': body.quantidade_parcelas,
                'consumidor': 'MOTOR_CREDITO_FGTS',
            },
        )
        bloqueio = await transport.call(
            request,
            'POST',
            f'/external/caixa/v1/fgts/{id_cliente}/bloquear',
            {'valor_bloqueio': calc['resumo']['valor_total_bloqueio_fgts']},
        )
        return changed_fn(request, contract_saque_fgts(operations, id_cliente, body, calc, bloqueio, painel_sim), 201)

    return router
