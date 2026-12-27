"""Contratos Pydantic: ofertas."""
from app.shared.contracts import Account, Product, Money, Input
from pydantic import Field, model_validator
from typing import Annotated


class Offer(Input):
    conta_id: Account
    modalidade: Product
    valor_brl: Money | None = None
    prazo_meses: Annotated[int, Field(ge=1, le=120, strict=True)] | None = None

    @model_validator(mode='after')
    def paired(self):
        if (self.valor_brl is None) != (self.prazo_meses is None):
            raise ValueError('Valor e prazo devem ser informados juntos')
        return self


from app.shared.contracts import Envelope
