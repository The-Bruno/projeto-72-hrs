"""Contas financeiras em centavos (int) e Decimal, iguais para o Painel e para todas as modalidades."""
from decimal import Decimal
from app.nucleo import relogio

FGTS_ANOS_MAX = 3
# De onde sai o dinheiro da parcela. Só o que sai da RENDA entra no comprometimento mensal.
FONTE_PAGAMENTO = {'SAQUE_FGTS': 'FGTS', 'ANTECIPACAO_CREDITO': 'RECEBIVEL'}
PERIODICIDADE = {'SAQUE_FGTS': 'ANUAL', 'ANTECIPACAO_CREDITO': 'UNICA'}


def inteiro(valor):
    return int(Decimal(valor).quantize(Decimal('1')))


def taxa_mensal(codigo, vinculo=None):
    """Taxa fictícia da demonstração. Servidor do próprio banco (CLT_PUBLICO) tem condição diferenciada."""
    diferenciada = vinculo == 'CLT_PUBLICO'
    return {
        'CONSIGNADO': Decimal('0.0135') if diferenciada else Decimal('0.0155'),
        'EMPRESTIMO_CLT': Decimal('0.0165') if diferenciada else Decimal('0.0195'),
        'SAQUE_FGTS': Decimal('0.0179'),
        'ANTECIPACAO_CREDITO': Decimal('0.0190'),
        'CREDITO_IMOBILIARIO': Decimal('0.0085'),
        'FINANCIAMENTO_VEICULOS_BENS': Decimal('0.0145'),
        'CREDITO_PESSOAL': Decimal('0.0390'),
        'RENEGOCIACAO': Decimal('0.0200'),
        'CREDITO_NO_PIX': Decimal('0.0390'),
    }[codigo]


def parcela_price(valor, taxa, parcelas):
    """Parcela fixa da tabela Price, em centavos."""
    if taxa == 0:
        return inteiro(Decimal(valor) / parcelas)
    fator = (1 + taxa) ** parcelas
    return inteiro(Decimal(valor) * taxa * fator / (fator - 1))


def _parcela(numero, vencimento, principal, juros):
    return {'numero_parcela': numero, 'data_vencimento': vencimento.isoformat(),
            'valor_principal': principal, 'valor_juros': juros, 'valor_total': principal + juros}


def cronograma_price(valor, taxa, parcelas):
    """Parcelas mensais; a última absorve os centavos do arredondamento."""
    parcela, saldo, linhas = parcela_price(valor, taxa, parcelas), valor, []
    for n in range(1, parcelas + 1):
        juros = inteiro(Decimal(saldo) * taxa)
        principal = saldo if n == parcelas else min(saldo, parcela - juros)
        saldo -= principal
        linhas.append(_parcela(n, relogio.somar_meses(relogio.hoje(), n), principal, juros))
    return linhas


def cronograma_anual(valor, taxa, anos):
    """Uma parcela por ano, com juros compostos mês a mês até cada desconto (Saque FGTS)."""
    linhas = []
    for ano in range(1, anos + 1):
        principal = valor // anos + (valor % anos if ano == anos else 0)
        total = inteiro(Decimal(principal) * (1 + taxa) ** (12 * ano))
        linhas.append(_parcela(ano, relogio.somar_meses(relogio.hoje(), 12 * ano), principal, max(0, total - principal)))
    return linhas


def cronograma(codigo, valor, taxa, prazo):
    """Prazo em anos para o Saque FGTS e em parcelas mensais para as demais modalidades."""
    if PERIODICIDADE.get(codigo) == 'ANUAL':
        return cronograma_anual(valor, taxa, prazo)
    return cronograma_price(valor, taxa, prazo)


def parcela_na_renda(valor_parcela, periodicidade='MENSAL', fonte='RENDA'):
    """Quanto a parcela pesa por mês na renda. FGTS e recebíveis são descontados na origem: peso zero."""
    if fonte != 'RENDA':
        return 0
    return inteiro(Decimal(valor_parcela) / 12) if periodicidade == 'ANUAL' else valor_parcela


def bps(parte, todo):
    """Percentual em pontos-base (4000 = 40%); zero quando não há renda informada."""
    return inteiro(Decimal(parte) * 10000 / Decimal(todo)) if todo > 0 else 0


def pct(valor_bps):
    return format(Decimal(valor_bps) / 100, '.2f')
