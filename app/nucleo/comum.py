"""Erros, formatação e prova de integridade usados por todos os squads."""
import hashlib
import json
from datetime import datetime, timedelta
from decimal import Decimal
from app.models import reais


def five_years_later(iso_utc):
    dt = datetime.fromisoformat(iso_utc.replace('Z', '+00:00'))
    try:
        future = dt.replace(year=dt.year + 5)
    except ValueError:
        future = dt.replace(year=dt.year + 5, day=28)
    return future.isoformat().replace('+00:00', 'Z')


def hours_later(iso_utc, hours):
    dt = datetime.fromisoformat(iso_utc.replace('Z', '+00:00'))
    return (dt + timedelta(hours=hours)).isoformat().replace('+00:00', 'Z')


def authorization_hash(payload):
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


class BusinessError(Exception):
    def __init__(self,status,code,message):
        self.status,self.code,self.message = status,code,message


def require(condition,status,code,message):
    if not condition:raise BusinessError(status,code,message)


def dto(record):
    fields={'saldo_atual','limite_cheque_especial','cheque_especial_usado','valor','saldo_apos_operacao','limite_total','limite_disponivel','valor_solicitado','valor_liberado','valor_parcela','valor_principal','valor_juros','valor_total','valor_pago','salario_mensal','saldo_total','saldo_disponivel','valor_restituicao','saldo_devedor_nominal','valor_vincendo','valor_vencido','parcela_mensal','despesas_essenciais','valor_bloqueado','valor_devolvido','valor_abatido','valor_dinheiro_novo','divida_total_consolidada','total_vincendo','total_vencido','parcela_mensal_consolidada','capacidade_mensal_residual'}
    bools={'saque_aniversario_ativo','duplicata_removida','alerta_40_pct','possui_atraso'}
    return {
        key:reais(value) if key in fields
        else bool(value) if key in bools
        else format(Decimal(value)/100,'.2f') if key=='comprometimento_renda_bps'
        else format(Decimal(value)/10000,'.4f') if key=='taxa_juros_mensal'
        else value
        for key,value in record.items()
    }
