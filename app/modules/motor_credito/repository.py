"""Persistência SQLite na conexão da unidade de trabalho · motor."""
from app.infrastructure.persistence.database import row, rows

def listar_produtos_de_credito(db, parameters=()):
    return rows(db, 'SELECT * FROM produtos_credito', parameters)

def listar_matriz_de_adequacao(db, parameters=()):
    return rows(db, 'SELECT * FROM matriz_fit_produto', parameters)

def buscar_produto_de_credito_por_id_e_versao(db, parameters=()):
    return row(db, 'SELECT * FROM produtos_credito WHERE produto_id=? AND versao=?', parameters)

def buscar_adequacao_por_perfil_produto_e_versoes(db, parameters=()):
    return row(db, 'SELECT * FROM matriz_fit_produto WHERE fit_versao=? AND perfil=? AND produto_id=? AND produto_versao=?', parameters)

def regras(db):
    import json
    version = db.execute('SELECT versao FROM regras_motor_decisao ORDER BY vigente_desde DESC,versao DESC LIMIT 1').fetchone()[0]
    return version, {r['chave']: json.loads(r['valor_json']) for r in rows(db, 'SELECT * FROM regras_motor_decisao WHERE versao=?', (version,))}
