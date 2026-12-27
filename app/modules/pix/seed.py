"""Entrada administrativa de seeds; não é uma API de negócio."""
from app.infrastructure.persistence.database import insert
TABLES=frozenset(['pix_destinatarios', 'pix_consultas'])
def registrar(db,table,values):
    if table not in TABLES:raise ValueError('Tabela fora do proprietário.')
    return insert(db,table,values)
