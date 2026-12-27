"""Persistência SQLite na conexão da unidade de trabalho · auditoria."""
from app.infrastructure.persistence.database import rows, row, insert

def registrar_evidencia_de_auditoria(db, values):
    return insert(db, 'audit_evidencias', values)


def buscar_evidencia(db, identifier):
    return row(db, 'SELECT * FROM audit_evidencias WHERE evidencia_id=?', (identifier,))


def buscar_procedimento(db, context, identifier):
    return row(db, "SELECT * FROM audit_evidencias WHERE sessao_id=? AND conta_id=? AND json_extract(documento_canonico_json,'$.procedimento_id')=? ORDER BY sequencia DESC LIMIT 1",
        (context.session, context.account, identifier))


def buscar_autorizacao_fontes(db, context, identifier):
    return row(db, "SELECT * FROM audit_evidencias WHERE sessao_id=? AND conta_id=? AND acao='CONSENTIMENTO_OF_AUTORIZADO' AND json_extract(documento_canonico_json,'$.resultado.consentimento_id')=? ORDER BY sequencia DESC LIMIT 1",
        (context.session, context.account, identifier))


def listar_marcos(db, identifier):
    return rows(db, 'SELECT * FROM audit_marcos_retencao WHERE evidencia_id=? ORDER BY marco_utc,marco_id', (identifier,))


def registrar_marco(db, values):
    existing = row(db, 'SELECT marco_id FROM audit_marcos_retencao WHERE evidencia_id=? AND fundamento=? AND tipo_marco=? AND procedimento_id=?',
        tuple(values[k] for k in ('evidencia_id', 'fundamento', 'tipo_marco', 'procedimento_id')))
    if not existing:
        insert(db, 'audit_marcos_retencao', values)
    return not existing

def buscar_ultimo_documento_da_evidencia_por_correlacao_e_acao(db, parameters=()):
    return row(db, 'SELECT documento_canonico_json FROM audit_evidencias WHERE correlation_id=? AND acao=? ORDER BY sequencia DESC LIMIT 1', parameters)

def buscar_documento_da_simulacao_auditada(db, parameters):
    return row(db, "SELECT documento_canonico_json FROM audit_evidencias WHERE sessao_id=? AND conta_id=? AND correlation_id=? AND acao=? AND json_extract(documento_canonico_json,'$.resultado.simulacao_id')=? ORDER BY sequencia DESC LIMIT 1", parameters)

def consultar_pagina_de_evidencias_por_filtros(db, sessao_id, conta_id, correlation_id, acao, apos_sequencia, limite):
    watermark = db.execute('SELECT COALESCE(MAX(sequencia),0) FROM audit_evidencias').fetchone()[0]
    filters = ['sequencia>?', 'sequencia<=?']
    args = [apos_sequencia, watermark]
    for field, value in [('sessao_id', sessao_id), ('conta_id', conta_id), ('correlation_id', correlation_id), ('acao', acao)]:
        if value:
            filters.append(field + '=?')
            args.append(value)
    items = rows(db, 'SELECT * FROM audit_evidencias WHERE ' + ' AND '.join(filters) + ' ORDER BY sequencia LIMIT ?', (*args, limite))
    from app.infrastructure.audit.evidencias import metadados
    for item in items:
        item.update(metadados(db, item), marcos_retencao=listar_marcos(db, item['evidencia_id']))
    return dict(itens=items, proximo_cursor=items[-1]['sequencia'] if items else apos_sequencia, watermark=watermark)
