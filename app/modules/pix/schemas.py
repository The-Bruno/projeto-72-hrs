"""Contratos Pydantic · pix."""
from app.shared.contracts import Account, Money, Uid, Input
from pydantic import Field, StrictBool, model_validator, field_validator, model_serializer
from typing import Annotated, Literal

class PixQuery(Input):
    conta_id: Account
    chave_pix: Annotated[str, Field(min_length=1, max_length=100)]
    valor_brl: Money

    @field_validator('chave_pix')
    @classmethod
    def normalize(cls, value):
        from app.modules.pix.catalog import normalize_key
        return normalize_key(value)

class PixRecipient(Input):
    conta_id: Account
    consulta_id: Uid
    confirmo_destinatario: StrictBool

    @model_validator(mode='after')
    def confirmed(self):
        if not self.confirmo_destinatario:
            raise ValueError('Confirme explicitamente o destinatário')
        return self

class PixPayment(Input):
    conta_id: Account
    consulta_id: Uid
    forma_pagamento: Literal['SALDO', 'CREDITO', 'CARTAO']
    tipo_pix: Literal['IMEDIATO'] = 'IMEDIATO'
    simulacao_id: Uid | None = None
    simulacao_cartao_id: Uid | None = None
    aceito_condicoes: StrictBool = False
    ciencia_alerta: StrictBool = False

    @model_serializer(mode='wrap')
    def preserve_legacy_payload(self, handler):
        # O campo novo não altera a impressão digital dos pagamentos antigos.
        payload = handler(self)
        if self.forma_pagamento != 'CARTAO':
            payload.pop('simulacao_cartao_id', None)
        return payload

    @model_validator(mode='after')
    def credit_simulation(self):
        if (self.forma_pagamento == 'CREDITO') != bool(self.simulacao_id):
            raise ValueError('Crédito exige simulação; saldo não aceita simulação')
        if (self.forma_pagamento == 'CARTAO') != bool(self.simulacao_cartao_id):
            raise ValueError('Cartão exige simulação própria; outras formas não a aceitam')
        return self

from app.shared.contracts import Envelope
