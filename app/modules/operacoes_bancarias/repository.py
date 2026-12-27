"""Persistência SQLite na conexão da unidade de trabalho · contas."""
from app.infrastructure.persistence.database import row, rows

def buscar_conta_por_sessao_e_id(db, parameters=()):
    return row(db, 'SELECT * FROM contas WHERE sessao_id=? AND conta_id=?', parameters)

def listar_contas_da_sessao(db, parameters=()):
    return rows(db, 'SELECT * FROM contas WHERE sessao_id=? ORDER BY conta_id', parameters)

def creditar_saldo_da_conta(db, parameters=()):
    return db.execute('UPDATE contas SET saldo_centavos=saldo_centavos+? WHERE sessao_id=? AND conta_id=?', parameters)

def debitar_saldo_da_conta(db, parameters=()):
    return db.execute('UPDATE contas SET saldo_centavos=saldo_centavos-? WHERE sessao_id=? AND conta_id=?', parameters)

"""Persistência de empréstimos na conexão da unidade de trabalho."""
from app.infrastructure.persistence.database import row, rows, insert

def registrar_simulacao_de_emprestimo(db, values):
    return insert(db, 'simulacoes_credito', values)

def registrar_contrato_de_emprestimo(db, values):
    return insert(db, 'contratos_credito', values)

def registrar_parcela_do_contrato(db, values):
    return insert(db, 'parcelas_credito', values)

def buscar_simulacao_da_conta_por_id(db, parameters=()):
    return row(db, 'SELECT * FROM simulacoes_credito WHERE simulacao_id=? AND sessao_id=? AND conta_id=?', parameters)

def vincular_contrato_a_simulacao(db, parameters=()):
    return db.execute('UPDATE simulacoes_credito SET contrato_id=? WHERE simulacao_id=?', parameters)

def buscar_contrato_da_conta_por_id(db, parameters=()):
    return row(db, 'SELECT * FROM contratos_credito WHERE contrato_id=? AND sessao_id=? AND conta_id=?', parameters)

def listar_parcelas_do_contrato(db, parameters=()):
    return rows(db, 'SELECT * FROM parcelas_credito WHERE contrato_id=? ORDER BY numero', parameters)

def listar_contratos_da_conta(db, parameters=()):
    return rows(db, 'SELECT * FROM contratos_credito WHERE sessao_id=? AND conta_id=?', parameters)

def listar_contratos_da_conta_por_instituicao_e_status(db, parameters=()):
    return rows(db, 'SELECT * FROM contratos_credito WHERE sessao_id=? AND conta_id=? AND instituicao_id=? AND status=?', parameters)

def listar_parcelas_da_conta_por_mes_de_vencimento(db, parameters=()):
    return rows(db, "SELECT p.* FROM parcelas_credito p JOIN contratos_credito c USING(contrato_id) WHERE c.sessao_id=? AND c.conta_id=? AND substr(p.vencimento,1,7)=? AND (?='TODAS' OR c.instituicao_id=?)", parameters)

def buscar_pagamento_pix_por_consulta(db, parameters=()):
    return row(db, 'SELECT * FROM pix_transacoes WHERE consulta_id=?', parameters)
def registrar_pagamento_pix(db, values):
    return insert(db, 'pix_transacoes', values)

def referencias_simulacoes(db,ctx):
    return rows(db,'SELECT contrato_id,simulacao_id FROM simulacoes_credito WHERE sessao_id=? AND conta_id=? AND contrato_id IS NOT NULL',(ctx.session,ctx.account))
def instituicoes(db):
    return rows(db, 'SELECT * FROM instituicoes')
