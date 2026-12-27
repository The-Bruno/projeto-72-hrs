"""Entrada administrativa de seeds; não é uma API de negócio."""
from app.infrastructure.persistence.database import insert
TABLES=frozenset(['produtos_credito', 'regras_motor_decisao', 'matriz_fit_produto'])
def registrar(db,table,values):
    if table not in TABLES:raise ValueError('Tabela fora do proprietário.')
    return insert(db,table,values)
