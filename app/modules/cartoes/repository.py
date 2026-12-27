"""Consultas do owner Cartões. Atualizações ocorrem na transação do comando."""
from app.infrastructure.persistence.database import row, rows, insert


def card(db,ctx):
    return row(db,'SELECT * FROM cartoes_credito WHERE sessao_id=? AND conta_id=?',(ctx.session,ctx.account))


def policy(db,version=None):
    return row(db,'SELECT * FROM cartoes_politicas_pix WHERE versao=?',(version or 'CARTAO-PIX-DEMO-1',))


def simulation(db,ctx,identifier):
    return row(db,'SELECT * FROM cartoes_simulacoes_pix WHERE simulacao_cartao_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))


def reservation(db,ctx,identifier):
    return row(db,'SELECT * FROM cartoes_reservas_pix WHERE reserva_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))


def reservation_query(db,ctx,query):
    return row(db,'SELECT * FROM cartoes_reservas_pix WHERE consulta_id=? AND sessao_id=? AND conta_id=?',(query,ctx.session,ctx.account))


def operations(db,ctx):
    return rows(db,'SELECT * FROM cartoes_operacoes_pix WHERE sessao_id=? AND conta_id=? ORDER BY criada_em',(ctx.session,ctx.account))


def operation(db,ctx,identifier):
    return row(db,'SELECT * FROM cartoes_operacoes_pix WHERE operacao_cartao_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))


def operation_reservation(db,ctx,identifier):
    return row(db,'SELECT * FROM cartoes_operacoes_pix WHERE reserva_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))


def parcels(db,identifier):
    return rows(db,'SELECT * FROM cartoes_parcelas_pix WHERE operacao_cartao_id=? ORDER BY numero',(identifier,))


def limits(db,item):
    used=row(db,'SELECT COALESCE(SUM(total_financiado_centavos),0) AS total FROM cartoes_operacoes_pix WHERE cartao_id=?',(item['cartao_id'],))['total']
    reserved=row(db,"SELECT COALESCE(SUM(total_reservado_centavos),0) AS total FROM cartoes_reservas_pix WHERE cartao_id=? AND estado IN ('RESERVADA','PENDENTE_CONCILIACAO')",(item['cartao_id'],))['total']
    return dict(limite_total_centavos=item['limite_total_centavos'],limite_usado_centavos=used,
        limite_reservado_centavos=reserved,limite_disponivel_centavos=item['limite_total_centavos']-used-reserved)


def save_simulation(db,values):return insert(db,'cartoes_simulacoes_pix',values)
def save_reservation(db,values):return insert(db,'cartoes_reservas_pix',values)
def save_operation(db,values):return insert(db,'cartoes_operacoes_pix',values)
def save_parcel(db,values):return insert(db,'cartoes_parcelas_pix',values)


def transition(db,identifier,state,pix_id,now):
    db.execute('UPDATE cartoes_reservas_pix SET estado=?,pix_id=?,versao=versao+1,atualizada_em=? WHERE reserva_id=?',(state,pix_id,now,identifier))


def advance_version(db,identifier,expected,now):
    return db.execute('UPDATE cartoes_credito SET versao=versao+1,atualizado_em=? WHERE cartao_id=? AND versao=?',(now,identifier,expected)).rowcount
