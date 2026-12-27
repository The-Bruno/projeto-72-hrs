"""Entrada administrativa de seeds; não é uma API de negócio."""
from app.infrastructure.persistence.database import insert
TABLES=frozenset(['pipeline_execucoes', 'datalake_bronze_raw', 'datalake_silver_dividas', 'silver_linhagem_bronze', 'semantic_painel_dividas', 'semantic_evolucao_mensal'])
def registrar(db,table,values):
    if table not in TABLES:raise ValueError('Tabela fora do proprietário.')
    return insert(db,table,values)
