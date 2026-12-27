"""Provas mínimas imutáveis e projeção de marcos, sem auditoria genérica de HTTP."""
import hashlib
import json
import sqlite3
from decimal import Decimal

from app.infrastructure.audit import repository as repo
from app.infrastructure.audit.policy import SCR, selecionar, identidade, conteudo_minimo
from app.shared.finance import calendar_add, stamp, utcnow
from app.infrastructure.persistence.database import canonical, uid


def sem_evidencia(correlation):
    return dict(registrada=False, aplicavel=False, evidencia_id=None, correlation_id=correlation,
        timestamp_utc=None, retencao_ate=None, politica_retencao=None, hash_sha256=None,
        evidencias_relacionadas=[], fundamentos=[], marco_retencao=None, retencao_efetiva_ate=None)


def metadados(db, proof):
    document = json.loads(proof['documento_canonico_json'])
    fundamentos = list(document.get('fundamentos', []))
    marcos = repo.listar_marcos(db, proof['evidencia_id'])
    for marco in marcos:
        fundamento = json.loads(marco['fundamento'])
        if fundamento not in fundamentos:
            fundamentos.append(fundamento)
    effective = max([proof['retencao_ate']] + [m['retencao_minima_ate'] for m in marcos])
    return dict(fundamentos=fundamentos, retencao_efetiva_ate=effective,
        marco_retencao='ULTIMA_CONSULTA_SCR' if marcos else document.get('marco_retencao'))


def referencia(db, proof, *, registrada=False, relacionadas=()):
    fields = ('evidencia_id', 'correlation_id', 'timestamp_utc', 'retencao_ate', 'politica_retencao', 'hash_sha256')
    return {k: proof[k] for k in fields} | metadados(db, proof) | dict(
        registrada=registrada, aplicavel=True, evidencias_relacionadas=list(dict.fromkeys(relacionadas)))


def referencias_da_execucao(db, context):
    execution = getattr(context, 'execution', None)
    identifiers = []
    for _, document, purpose in (execution.receipts.values() if execution else []):
        if purpose != 'OPERACIONAL':
            continue
        audit = document.get('auditoria', {})
        identifiers += [audit.get('evidencia_id')] + audit.get('evidencias_relacionadas', [])
    # Só provas confirmadas no SQLite podem ser propagadas; rollback não deixa referências falsas.
    return [proof for identifier in dict.fromkeys(identifiers) if identifier
        and (proof := repo.buscar_evidencia(db, identifier))
        and proof['sessao_id'] == context.session and proof['conta_id'] == context.account]


def normalizar(value, key=''):
    if isinstance(value, dict):
        return {k: normalizar(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [normalizar(v, key) for v in value]
    if isinstance(value, (float, Decimal)):
        return format(Decimal(str(value)), '.2f') if key.endswith('_brl') or key == 'parcela_maxima_segura' else str(value)
    return value


def registrar_evidencia(db, context, action, status, request, result):
    policy = selecionar(action, context, status, result)
    context.audit_required = policy is not None
    references = referencias_da_execucao(db, context)
    ids = [p['evidencia_id'] for p in references]
    if not policy:
        # A fachada pode referenciar a avaliação realizada por um serviço, sem copiá-la.
        return referencia(db, references[-1], relacionadas=ids) if references else sem_evidencia(context.correlation)
    procedure = identidade(action, context, result)
    existing = repo.buscar_procedimento(db, context, procedure)
    if existing:
        return referencia(db, existing, relacionadas=ids)
    now = utcnow()
    proof = dict(evidencia_id=uid(), sessao_id=context.session, conta_id=context.account,
        correlation_id=context.correlation, acao=action, origem_api=context.origin,
        timestamp_utc=stamp(now), retencao_ate=stamp(calendar_add(now, years=5)),
        politica_retencao='BCB_5_ANOS_IMUTAVEL', http_status=status)
    pedido, resultado = conteudo_minimo(action, request, result)
    document = dict(**proof, procedimento_id=procedure, fundamentos=[policy.fundamento()],
        marco_retencao='REGISTRO_PROCEDIMENTO', request=pedido, resultado=resultado,
        motor_decisao=context.motor, arquitetura_dados=context.arch,
        evidencias_relacionadas=ids)
    # Preservar a versão das escolhas usada pela avaliação, sem copiar comprovantes efêmeros.
    auth = request.get('autorizacao', {}).get('dados', {}) or getattr(context, 'audit_authorization', {})
    if auth:
        document['autorizacao_utilizada'] = {k: auth[k] for k in (
            'versoes', 'canal', 'modalidade', 'finalidade', 'autorizada', 'consentimento_fontes_id') if k in auth}
    serialized = canonical(normalizar(document))
    proof.update(documento_canonico_json=serialized, hash_sha256=hashlib.sha256(serialized.encode()).hexdigest())
    repo.registrar_evidencia_de_auditoria(db, proof)
    return referencia(db, proof, registrada=True, relacionadas=ids)


def registrar_consulta_scr(db, context):
    """Vincula a consulta concluída à autorização exata, sem modificar a assinatura original."""
    proof = repo.buscar_autorizacao_fontes(db, context, context.scr_autorizacao_id)
    if not proof:
        raise sqlite3.IntegrityError('Consulta SCR sem comprovação da autorização utilizada')
    now = utcnow()
    marker = dict(marco_id=uid(), evidencia_id=proof['evidencia_id'],
        fundamento=canonical(SCR.fundamento()), tipo_marco='ULTIMA_CONSULTA_SCR',
        procedimento_id=context.call_id, marco_utc=stamp(now),
        retencao_minima_ate=stamp(calendar_add(now, years=5)), timestamp_utc=stamp(now))
    marker['hash_sha256'] = hashlib.sha256(canonical(marker).encode()).hexdigest()
    repo.registrar_marco(db, marker)
    return referencia(db, proof, relacionadas=[proof['evidencia_id']])
