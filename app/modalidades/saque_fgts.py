"""Modalidade #1 (Referência concluída): Saque FGTS — simular, bloqueio externo Caixa e contratar.

Use este arquivo como referência principal para implementar as outras modalidades de crédito.
Cada bloco está comentado mostrando:
  1. Cálculo financeiro seguro usando centavos (int) + Decimal (NUNCA float);
  2. Validação de regras de negócio com `require(..., status, codigo, mensagem)`;
  3. Consulta obrigatória ao Painel de Dívidas (Res. BCB nº 601, Art. 5º);
  4. Contratação por `conferir_simulacao` e `registrar_contrato`, que gravam tudo em uma transação;
  5. Exposição das rotas `/simular` e `/contratar` em um APIRouter isolado.
"""
from decimal import Decimal
from fastapi import APIRouter, Request
from app import models as m
from app.http import response
from app.models import cents, reais, MAX_MONEY
from app.nucleo.calculos import cronograma_anual, taxa_mensal
from app.nucleo.contratos import conferir_simulacao, registrar_contrato
from app.operations import dto, require

# Metadados usados no catálogo e no registro automático em app/modalidades/__init__.py
CODIGO = 'SAQUE_FGTS'
NOME = 'Saque FGTS'
DEV_RESPONSAVEL = 'Referência pronta (CHG-49 / CHG-54)'


def calculate_saque_fgts(valor_solicitado_str, anos, fgts_data):
    """Calcula juros, bloqueio FGTS e cronograma anual em centavos (sem usar float)."""
    # 1) Converte a string monetária ("1000.00") para centavos inteiros (100000)
    valor_cents = cents(valor_solicitado_str)
    require(10_000 <= valor_cents <= MAX_MONEY, 422, 'VALOR_INVALIDO', 'Informe um valor mínimo de R$ 100,00 para Saque FGTS.')

    # 2) Valida elegibilidade a partir dos dados consultados na API externa da Caixa
    fgts_obj = (fgts_data or {}).get('fgts')
    require(
        bool((fgts_data or {}).get('possui_fgts') and fgts_obj and fgts_obj.get('saque_aniversario_ativo')),
        422,
        'FGTS_INELEGIVEL',
        'Saque FGTS indisponível: requer conta FGTS com Saque-Aniversário ativo na Caixa.',
    )
    avail_cents = cents(fgts_obj.get('saldo_disponivel', '0.00'))
    require(avail_cents > 0, 422, 'SALDO_FGTS_INSUFICIENTE', 'Sem saldo FGTS disponível na Caixa para antecipação.')

    # 3) Cronograma anual com juros compostos: mesma função usada pelo simulador do Painel
    rate_m = taxa_mensal(CODIGO)
    cronograma_cents = cronograma_anual(valor_cents, rate_m, anos)
    cronograma_dto = [dto(p) for p in cronograma_cents]

    # 4) Confere se o total a bloquear na Caixa cabe dentro do saldo FGTS disponível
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

    # 5) Devolve valores internos em centavos (para persistência) + resumo formatado em reais (JSON)
    return {
        'valor_solicitado_cents': valor_cents,
        'total_bloqueio_cents': total_bloqueio,
        'cronograma_cents': cronograma_cents,
        'resumo': {
            'codigo_modalidade': CODIGO,
            'nome_modalidade': NOME,
            'valor_solicitado': reais(valor_cents),
            'quantidade_parcelas_anuais': anos,
            'taxa_juros_mensal': format(rate_m, '.4f'),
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
    """Combina o cálculo da modalidade com o retorno oficial do Painel de Dívidas (Res. 601)."""
    calc = calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
    return {
        'id_simulacao': painel_sim['id_simulacao'],
        'simulacao_fgts': calc['resumo'],
        'painel_dividas': painel_sim,
        'alertas_risco': painel_sim.get('alertas_risco', []),
        'pode_contratar': True,
        'ciencia_formal_obrigatoria': True,
    }


def contract_saque_fgts(operations, client_id, body, calc, bloqueio_caixa):
    """Grava o contrato pelo caminho único do núcleo, que exige a simulação e registra a ciência."""
    contrato = registrar_contrato(
        operations, client_id,
        codigo=CODIGO,
        id_simulacao=body.id_simulacao,
        id_conta_destino=body.id_conta_destino,
        valor_cents=calc['valor_solicitado_cents'],
        prazo=body.quantidade_parcelas,
        taxa=taxa_mensal(CODIGO),
        parcelas=calc['cronograma_cents'],
    )
    return {**contrato, 'bloqueio_caixa': bloqueio_caixa}


def build_router(operations, transport, client_fn, changed_fn):
    """Cria o APIRouter desta modalidade (plugado automaticamente por app/modalidades/__init__.py)."""
    router = APIRouter(tags=['Empréstimos'])

    @router.post('/api/v1/clientes/{id_cliente}/saque-fgts/simular', response_model=m.Envelope)
    async def simulate(request: Request, id_cliente: m.Id, body: m.SaqueFgtsSimulateInput):
        # 1) Confere se o cabeçalho X-Cliente-ID corresponde ao titular da URL (403 se divergir)
        client_fn(request, id_cliente)
        # 2) Exige autorização prévia auditada para consultar a API externa da Caixa (403 se ausente)
        operations.require_external_authorization(id_cliente, 'CAIXA_FGTS')
        # 3) Encadeia chamada HTTP real (aparece no Fluxo em tempo real com tag ↗ EXTERNO · Caixa)
        fgts_data = await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/fgts')
        calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
        # 4) Obrigatório pela Res. BCB nº 601 (Art. 5º): simula impacto no Painel de Dívidas Consolidadas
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
        # 1) Valida titular, autorização externa e conta ativa antes de mexer em saldo/bloqueio
        client_fn(request, id_cliente)
        operations.require_external_authorization(id_cliente, 'CAIXA_FGTS')
        operations.validate_active_account(id_cliente, body.id_conta_destino)
        # 2) Confere a simulação que o cliente viu e aceitou: mesmas condições, no prazo e ainda não usada
        conferir_simulacao(operations, id_cliente, body.id_simulacao, CODIGO, cents(body.valor_solicitado), body.quantidade_parcelas)
        # 3) Reconsulta a Caixa e recalcula tudo no servidor (nunca confia em cálculo vindo do cliente)
        fgts_data = await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/fgts')
        calc = calculate_saque_fgts(body.valor_solicitado, body.quantidade_parcelas, fgts_data)
        # 4) Bloqueia o FGTS na Caixa simulada; a referência impede bloqueio em dobro se o pedido se repetir
        bloqueio = await transport.call(
            request,
            'POST',
            f'/external/caixa/v1/fgts/{id_cliente}/bloquear',
            {'valor_bloqueio': calc['resumo']['valor_total_bloqueio_fgts'], 'referencia': body.id_simulacao},
        )
        # 5) Grava contrato/parcelas/crédito em conta e dispara backup opcional via `changed_fn`
        return changed_fn(request, contract_saque_fgts(operations, id_cliente, body, calc, bloqueio), 201)

    return router
