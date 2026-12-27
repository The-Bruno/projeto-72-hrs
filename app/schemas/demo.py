"""Contratos Pydantic · demo."""
from app.shared.contracts import Input
from pydantic import StrictBool, model_validator

class Reset(Input):
    confirmar: StrictBool

    @model_validator(mode='after')
    def confirmed(self):
        if not self.confirmar:
            raise ValueError('Confirme explicitamente o reinício')
        return self
