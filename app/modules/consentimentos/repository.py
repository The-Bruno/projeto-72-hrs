"""Persistência SQLite na conexão da unidade de trabalho · consentimentos."""
from app.infrastructure.persistence.database import row, rows, insert

def buscar_ultimo_consentimento_de_ofertas_da_conta(db, parameters=()):
    return row(db, 'SELECT * FROM consentimentos_ofertas WHERE sessao_id=? AND conta_id=? ORDER BY versao DESC LIMIT 1', parameters)

def listar_modalidades_do_consentimento(db, parameters=()):
    return rows(db, 'SELECT * FROM consentimentos_ofertas_itens WHERE consentimento_id=?', parameters)

def registrar_consentimento_de_ofertas(db, values):
    return insert(db, 'consentimentos_ofertas', values)

def registrar_modalidade_do_consentimento(db, values):
    return insert(db, 'consentimentos_ofertas_itens', values)

def buscar_ultimo_consentimento_open_finance_da_conta(db, parameters=()):
    return row(db, 'SELECT * FROM consentimentos_open_finance WHERE sessao_id=? AND conta_id=? ORDER BY versao DESC LIMIT 1', parameters)

def registrar_consentimento_open_finance(db, values):
    return insert(db, 'consentimentos_open_finance', values)
