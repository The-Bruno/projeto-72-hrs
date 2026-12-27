"""Cotação de cartão em centavos e calendário de faturas futuras."""
from app.shared.finance import schedule, calendar_add, brl
from app.shared.errors import require


def quote(value, months, policy, today):
    require(policy['prazo_min'] <= months <= policy['prazo_max'] and value >= policy['valor_min_centavos'],
        422,'VALIDACAO','Valor ou prazo fora da política do cartão.')
    require(value >= months,422,'VALIDACAO','O valor não comporta esse número de parcelas em centavos.')
    rate = policy['taxa_uma_parcela_decimal'] if months == 1 else policy['taxa_parcelada_decimal']
    cron = schedule(value,rate,months,today)
    # Em valores de poucos centavos, arredondar a parcela para cima pode quitar
    # antes do último mês. Reduzir o valor nominal conserva parcelas positivas
    # e concentra o ajuste de arredondamento no último vencimento.
    nominal=cron[0]['valor_centavos']
    while any(p['valor_centavos']<=0 for p in cron) and nominal>1:
        nominal-=1
        cron=schedule(value,rate,months,today,fixed=nominal)
    require(all(p['valor_centavos']>0 and p['amortizacao_centavos']>=0 for p in cron),422,'VALIDACAO','Valor insuficiente para esse parcelamento em centavos.')
    closing = today.replace(day=policy['dia_fechamento'])
    if today.date() >= closing.date():
        closing = calendar_add(closing,months=1)
    due = closing.replace(day=policy['dia_vencimento'])
    if due <= closing:
        due = calendar_add(due,months=1)
    result=[]
    for index,p in enumerate(cron):
        date=calendar_add(due,months=index)
        result.append(dict(numero=p['numero'],competencia_fatura=date.strftime('%Y-%m'),vencimento=date.date().isoformat(),
            principal_centavos=p['amortizacao_centavos'],juros_centavos=p['juros_centavos'],valor_centavos=p['valor_centavos'],
            saldo_aberto_centavos=p['valor_centavos'],status='PENDENTE'))
    total=sum(p['valor_centavos'] for p in result)
    return dict(valor_pix_centavos=value,prazo_meses=months,taxa_mensal_decimal=rate,
        parcela_maxima_centavos=max(p['valor_centavos'] for p in result),juros_centavos=total-value,
        total_financiado_centavos=total,cronograma=result,politica_versao=policy['versao'])


def public(value):
    return {key.replace('_centavos','_brl'):brl(item) if key.endswith('_centavos') else
        [public(p) for p in item] if key=='cronograma' else item for key,item in value.items()}
