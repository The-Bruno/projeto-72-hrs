"""Persistência SQLite na conexão da unidade de trabalho · demo."""
from app.infrastructure.persistence.database import row

def buscar_sessao_por_id(db, parameters=()):
    return row(db, 'SELECT * FROM demo_sessoes WHERE sessao_id=?', parameters)

def buscar_identificador_da_sessao(db, parameters=()):
    return row(db, 'SELECT sessao_id FROM demo_sessoes WHERE sessao_id=?', parameters)

def encerrar_sessao(db, parameters=()):
    return db.execute('UPDATE demo_sessoes SET ativa=0,encerrada_em=? WHERE sessao_id=?', parameters)

def incrementar_revisao_dos_dados(db, parameters=()):
    return db.execute('UPDATE demo_sessoes SET revisao_dados=revisao_dados+1 WHERE sessao_id=?', parameters)

def consultar_revisao_dos_dados_da_sessao(db, parameters=()):
    return row(db, 'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?', parameters)
