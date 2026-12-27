"""Snapshots fictícios pertencem exclusivamente às fontes simuladas."""
from app.infrastructure.persistence.database import rows
def historico(db, parameters):
    return rows(db, 'SELECT * FROM snapshots_dividas_fonte WHERE sessao_id=? AND conta_id=? AND fonte=? AND competencia<?', parameters)
