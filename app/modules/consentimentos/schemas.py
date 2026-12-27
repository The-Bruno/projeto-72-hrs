"""Contratos tipados do serviço, incluindo comandos exclusivos de coordenação."""
from typing import Annotated, Any, Literal
from pydantic import Field, StrictBool, model_validator
from app.shared.contracts import Account, Product, Money, Uid, Input
from app.infrastructure.http.contracts import Comprovado

class Preferences(Input):
    versao_esperada: Annotated[int, Field(ge=0, strict=True)]
    texto_versao: Literal['OFERTAS-1'] = 'OFERTAS-1'
    modalidades: dict[Product, StrictBool]
    ofertas_credito_pix: StrictBool

class Consent(Input):
    autorizar: StrictBool
    texto_versao: Literal['OF-1'] = 'OF-1'
    versao_esperada: Annotated[int, Field(ge=0, strict=True)]

class AvaliarConsentimento(Input):
    conta_id: Account
    canal: Literal['SOLICITACAO_CLIENTE', 'OFERTA_ATIVA', 'PIX', 'FONTES']
    modalidade: Product | None = None
    finalidade: str = 'CREDITO'

from app.shared.contracts import Envelope
