"""Persistência SQLite na conexão da unidade de trabalho · pix."""


from app.infrastructure.persistence.database import row, insert


def buscar_consulta_pix_por_sessao_conta_e_id(db, parameters=()):
    return row(db, 'SELECT p.*,d.nome_ficticio,d.documento_mascarado_ficticio,d.instituicao_ficticia FROM pix_consultas p JOIN pix_destinatarios d USING(destinatario_id) WHERE consulta_id=? AND sessao_id=? AND conta_id=?', parameters)


def buscar_destinatario_pix_por_chave(db, parameters=()):
    return row(db, 'SELECT * FROM pix_destinatarios WHERE chave_ficticia=?', parameters)


def registrar_consulta_pix(db, values):
    return insert(db, 'pix_consultas', values)


def registrar_confirmacao_da_consulta_pix(db, parameters=()):
    return db.execute('UPDATE pix_consultas SET confirmada_em=COALESCE(confirmada_em,?) WHERE consulta_id=?', parameters)


def flow(db,ctx,identifier):
    return row(db,'SELECT * FROM pix_financiamentos_fluxos WHERE consulta_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))


def insert_flow(db,values):return insert(db,'pix_financiamentos_fluxos',values)


def update_flow(db,ctx,identifier,values):
    allowed={'reserva_cartao_id','reserva_capacidade_id','pix_id','operacao_cartao_id','estado','ultimo_erro_codigo','atualizada_em'}
    if not set(values)<=allowed:raise ValueError('Campos de saga inválidos')
    columns=','.join(key+'=?' for key in values)
    db.execute(f'UPDATE pix_financiamentos_fluxos SET {columns},versao=versao+1 WHERE consulta_id=? AND sessao_id=? AND conta_id=?',(*values.values(),identifier,ctx.session,ctx.account))


