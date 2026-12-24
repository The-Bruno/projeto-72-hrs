"""Cálculos monetários exatos: nenhuma decisão usa float."""
from calendar import monthrange
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP


def utcnow():
    return datetime.now(timezone.utc)


def stamp(value=None):
    return (value or utcnow()).isoformat(timespec='microseconds').replace('+00:00', 'Z')


def parse_stamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def calendar_add(value, years=0, months=0):
    total = value.year * 12 + value.month - 1 + months + years * 12
    year, month = divmod(total, 12)
    month += 1
    return value.replace(year=year, month=month, day=min(value.day, monthrange(year, month)[1]))


def cents(value):
    amount = Decimal(str(value))
    if not amount.is_finite() or amount != amount.quantize(Decimal('.01')):
        raise ValueError('Valor deve ser finito e ter no máximo duas casas decimais')
    return int(amount * 100)


def brl(value):
    return float(Decimal(value) / 100)


def percentage(numerator, denominator):
    return Decimal(numerator) * 100 / denominator if denominator else Decimal(0)


def policy_metrics(income, installment, arrears, rules):
    if income is None or income <= 0:
        raise ValueError('Renda insuficiente para avaliação')
    free = income - installment
    high = (installment * 100 > Decimal(str(rules['limite_vulneravel_pct'])) * income
            or free < rules['minimo_existencial_centavos'] or arrears > rules['atraso_scr_dias'])
    flag = 'ALTA' if high else ('MODERADA' if installment * 100 > Decimal(str(rules['limite_saudavel_pct'])) * income else 'BAIXA')
    safe = max(0, min(int(Decimal(income) * Decimal(str(rules['limite_vulneravel_pct'])) / 100) - installment,
                      free - rules['minimo_existencial_centavos']))
    return {'renda_centavos': income, 'parcela_centavos': installment, 'renda_livre_centavos': free,
            'indice': percentage(installment, income), 'flag': flag, 'margem_centavos': safe}


def schedule(principal, rate, months, today=None, fixed=None):
    """Price em centavos; último vencimento quita o saldo sem resíduo."""
    if principal <= 0 or months <= 0:
        raise ValueError('Principal e prazo devem ser positivos')
    rate = Decimal(str(rate))
    if not rate.is_finite() or rate < 0:
        raise ValueError('Taxa inválida')
    balance = principal
    payment = fixed or int((Decimal(principal) * rate / (1 - (1 + rate) ** -months)
                            if rate else Decimal(principal) / months).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    today = today or utcnow()
    result = []
    for number in range(1, months + 1):
        interest = int((balance * rate).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        value = balance + interest if number == months else min(payment, balance + interest)
        amortization = value - interest
        balance -= amortization
        result.append({'numero': number, 'vencimento': calendar_add(today, months=number).date().isoformat(),
                       'valor_centavos': value, 'amortizacao_centavos': amortization,
                       'juros_centavos': interest, 'saldo_apos_centavos': balance, 'status': 'A_VENCER'})
    return result
