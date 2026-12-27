"""Persistência SQLite na conexão da unidade de trabalho · dados."""


from app.infrastructure.persistence.database import row, rows, insert


def consultar_status_da_ultima_execucao_da_conta(db, parameters=()):
    return row(db, 'SELECT status FROM pipeline_execucoes WHERE sessao_id=? AND conta_id=? ORDER BY rowid DESC LIMIT 1', parameters)


def buscar_execucao_compativel_para_cache(db, parameters=()):
    return row(db, 'SELECT * FROM pipeline_execucoes WHERE sessao_id=? AND conta_id=? AND revisao_dados=? AND regras_versao=? AND consentimento_id=? AND status=? ORDER BY concluida_em DESC LIMIT 1', parameters)


def registrar_execucao_de_consolidacao(db, values):
    return insert(db, 'pipeline_execucoes', values)


def registrar_ingestao_bronze(db, values):
    return insert(db, 'datalake_bronze_raw', values)


def registrar_divida_normalizada_silver(db, values):
    return insert(db, 'datalake_silver_dividas', values)


def registrar_linhagem_silver_bronze(db, values):
    return insert(db, 'silver_linhagem_bronze', values)


def listar_dividas_silver_por_execucao_e_competencia(db, parameters=()):
    return rows(db, 'SELECT * FROM datalake_silver_dividas WHERE execucao_id=? AND competencia=?', parameters)


def registrar_painel_semantico(db, values):
    return insert(db, 'semantic_painel_dividas', values)


def agrupar_saldos_e_parcelas_por_competencia(db, parameters=()):
    return rows(db, 'SELECT competencia,SUM(saldo_centavos) saldo,SUM(parcela_centavos) parcela FROM datalake_silver_dividas WHERE execucao_id=? GROUP BY competencia', parameters)


def registrar_evolucao_mensal_da_divida(db, values):
    return insert(db, 'semantic_evolucao_mensal', values)


def atualizar_status_e_qualidade_da_execucao(db, parameters=()):
    return db.execute('UPDATE pipeline_execucoes SET status=?,concluida_em=?,qualidade_json=? WHERE execucao_id=?', parameters)


def buscar_painel_semantico_por_execucao(db, parameters=()):
    return row(db, 'SELECT * FROM semantic_painel_dividas WHERE execucao_id=?', parameters)


def buscar_execucao_de_consolidacao_por_id(db, parameters=()):
    return row(db, 'SELECT * FROM pipeline_execucoes WHERE execucao_id=?', parameters)


def contar_dividas_silver_da_execucao(db, parameters=()):
    return db.execute('SELECT count(*) FROM datalake_silver_dividas WHERE execucao_id=?', parameters).fetchone()[0]


def listar_evolucao_mensal_da_execucao(db, parameters=()):
    return rows(db, 'SELECT * FROM semantic_evolucao_mensal WHERE execucao_id=? ORDER BY competencia', parameters)



def listar_bronze(db, parameters):
    return rows(db, 'SELECT * FROM datalake_bronze_raw WHERE execucao_id=?', parameters)
