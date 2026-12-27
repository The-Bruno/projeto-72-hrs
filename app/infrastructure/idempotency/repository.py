"""Persistência SQLite na conexão da unidade de trabalho · execucao."""
from app.infrastructure.persistence.database import row, insert

def buscar_requisicao_idempotente_por_sessao_e_chave(db, parameters=()):
    return row(db, 'SELECT * FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?', parameters)

def registrar_requisicao_idempotente(db, values):
    # 202 é um recibo durável de comando pendente, não um resultado final em cache.
    updated=db.execute('UPDATE idempotencia_requisicoes SET response_status=?,response_json=? WHERE sessao_id=? AND chave=? AND request_hash=? AND response_status=202',
        (values['response_status'],values['response_json'],values['sessao_id'],values['chave'],values['request_hash']))
    if updated.rowcount:return
    return insert(db, 'idempotencia_requisicoes', values)

def buscar_chave_idempotente_da_sessao(db, parameters=()):
    return row(db, 'SELECT chave FROM idempotencia_requisicoes WHERE sessao_id=? AND chave=?', parameters)
