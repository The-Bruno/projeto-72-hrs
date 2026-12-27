"""Contratos Pydantic: externas."""
from app.shared.contracts import Account, Input, numeric_money
from decimal import Decimal
from pydantic import Field, BeforeValidator, WithJsonSchema
from typing import Annotated


class ExternalLoan(Input):
    conta_id: Account
    valor_brl: Annotated[Decimal, Field(ge=100, le=1000000, decimal_places=2, allow_inf_nan=False), BeforeValidator(numeric_money), WithJsonSchema({'type': 'number', 'minimum': 100, 'maximum': 1000000, 'multipleOf': 0.01})]
    prazo_meses: Annotated[int, Field(ge=1, le=24, strict=True)]


from app.shared.contracts import Envelope
