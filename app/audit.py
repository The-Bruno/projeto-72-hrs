"""Evidência append-only, com hash reproduzível e retenção em anos calendários."""
import hashlib
from decimal import Decimal
from app.finance import calendar_add, stamp, utcnow
from app.storage.database import canonical, insert, uid


def evidence(db, context, action, status, request, result):
    now = utcnow()
    proof = dict(evidencia_id=uid(), sessao_id=context.session, conta_id=context.account,
                 correlation_id=context.correlation, acao=action, origem_api=context.origin,
                 timestamp_utc=stamp(now), retencao_ate=stamp(calendar_add(now, years=5)),
                 politica_retencao='BCB_5_ANOS_IMUTAVEL', http_status=status)
    def normalize(value,key=''):
        if isinstance(value,dict):
            return {k:normalize(v,k) for k,v in value.items()}
        if isinstance(value,list):
            return [normalize(v,key) for v in value]
        if isinstance(value,(float,Decimal)):
            return format(Decimal(str(value)),'.2f') if key.endswith('_brl') or key=='parcela_maxima_segura' else str(value)
        return value
    document = canonical(normalize(dict(**proof, request=request, resultado=result,
                                        motor_decisao=context.motor, arquitetura_dados=context.arch)))
    proof.update(documento_canonico_json=document, hash_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest())
    insert(db, 'audit_evidencias', proof)
    return {key: proof[key] for key in ['evidencia_id', 'correlation_id', 'timestamp_utc', 'retencao_ate', 'politica_retencao', 'hash_sha256']} | {
        'registrada': True, 'aplicavel': True, 'evidencias_relacionadas': [x['evidencia_id'] for x in context.external]}
