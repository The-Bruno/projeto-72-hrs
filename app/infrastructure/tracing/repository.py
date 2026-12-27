"""Persistência SQLite na conexão da unidade de trabalho · observabilidade."""
from app.infrastructure.persistence.database import row, rows, insert

def listar_chamadas_da_conta(db, parameters):
    return rows(db, 'SELECT rowid AS cursor,detalhes_json FROM trace_eventos WHERE sessao_id=? AND conta_id=? AND etapa=? ORDER BY rowid', parameters)

def obter_proxima_sequencia_da_correlacao(db, parameters=()):
    return db.execute('SELECT COALESCE(MAX(sequencia),0)+1 FROM trace_eventos WHERE correlation_id=?', parameters).fetchone()[0]

def registrar_evento_de_rastreamento(db, values):
    return insert(db, 'trace_eventos', values)

def listar_eventos_da_correlacao_apos_cursor(db, parameters=()):
    return rows(db, 'SELECT * FROM trace_eventos WHERE sessao_id=? AND correlation_id=? AND sequencia>? ORDER BY sequencia LIMIT ?', parameters)

def buscar_ultimo_evento_http_raiz_da_correlacao(db, parameters=()):
    return row(db, "SELECT evento_id FROM trace_eventos WHERE sessao_id=? AND correlation_id=? AND estado!='INICIADO' AND ((etapa='HTTP' AND json_extract(detalhes_json,'$.raiz')=1) OR (etapa='HTTP_CALL' AND json_extract(detalhes_json,'$.parent_call_id') IS NULL)) ORDER BY sequencia DESC LIMIT 1", parameters)

def buscar_ultimo_evento_http_da_correlacao_por_origem(db, parameters=()):
    return row(db, "SELECT evento_id FROM trace_eventos WHERE correlation_id=? AND origem_api=? AND etapa='HTTP' ORDER BY sequencia DESC LIMIT 1", parameters)
