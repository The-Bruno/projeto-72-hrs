"""Persistência SQLite na conexão da unidade de trabalho · ofertas."""
from app.infrastructure.persistence.database import row, rows, insert

def registrar_avaliacao_de_oferta(db, values):
    return insert(db, 'ofertas_eventos', values)

def listar_ofertas_da_conta_por_resultado(db, parameters=()):
    return rows(db, 'SELECT * FROM ofertas_eventos WHERE sessao_id=? AND conta_id=? AND resultado=? ORDER BY criada_em DESC LIMIT ?', parameters)

def buscar_oferta_da_conta_por_id(db, parameters=()):
    return row(db, 'SELECT * FROM ofertas_eventos WHERE oferta_id=? AND sessao_id=? AND conta_id=?', parameters)

def marcar_oferta_como_lida(db, parameters=()):
    return db.execute('UPDATE ofertas_eventos SET lida_em=COALESCE(lida_em,?) WHERE oferta_id=?', parameters)

def consultar_leitura_da_oferta(db, parameters=()):
    return row(db, 'SELECT oferta_id,lida_em FROM ofertas_eventos WHERE oferta_id=?', parameters)
