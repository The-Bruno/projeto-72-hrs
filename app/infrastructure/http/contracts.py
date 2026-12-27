"""DTOs de coordenação. Comprovantes só valem dentro da execução que os emitiu."""
from typing import Any
from app.shared.contracts import Input

class Comprovado(Input):
    dados: dict[str, Any]
    comprovante: str

def conferir(http, ctx, value, owner):
    document = http.conferir(ctx, value.comprovante, owner)
    from app.infrastructure.persistence.database import canonical
    from app.shared.errors import require
    require(canonical(document['dados']) == canonical(value.dados), 403,
            'COMPROVANTE_INVALIDO', 'O conteúdo não corresponde ao comprovante.')
    return document

def comprovado(response):
    return {'dados':response['dados'], 'comprovante':response['comprovante']}
