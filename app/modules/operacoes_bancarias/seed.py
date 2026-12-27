"""Entrada administrativa de seeds; não é uma API de negócio."""
from app.infrastructure.persistence.database import insert
TABLES=frozenset(['instituicoes', 'contas', 'simulacoes_credito', 'contratos_credito', 'parcelas_credito', 'pix_transacoes'])
def registrar(db,table,values):
    if table not in TABLES:raise ValueError('Tabela fora do proprietário.')
    return insert(db,table,values)
