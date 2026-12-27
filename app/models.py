"""Contratos pequenos da base demonstrativa; valores em reais, sem float."""
from decimal import Decimal
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

Id = Annotated[int, Field(gt=0, le=2147483647)]
StrictId = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
Money = Annotated[str, Field(pattern=r'^(0|[1-9][0-9]{0,12})\.[0-9]{2}$')]
MAX_MONEY = 999999999999999


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Enter(Input):
    id_cliente: StrictId
    id_conta: StrictId | None = None


class PixLookup(Input):
    chave_pix: Annotated[str, Field(min_length=1, max_length=150)]


class PixTransfer(Input):
    id_conta_origem: StrictId
    chave_pix_destino: Annotated[str, Field(min_length=1, max_length=150)]
    id_conta_destino_confirmada: StrictId
    valor: Money
    confirmo_destinatario: StrictBool

    @model_validator(mode='after')
    def confirmed(self):
        if not self.confirmo_destinatario:raise ValueError('Confirme o destinatário.')
        return self


class Reset(Input):
    confirmar: StrictBool


class ExternalAuthorizationInput(Input):
    servico_externo: Literal['CAIXA_FGTS', 'RECEITA_IRPF', 'OPEN_FINANCE', 'SCR']


class Meta(BaseModel):
    correlation_id: str
    call_id: str
    parent_call_id: str | None
    duracao_ms: int
    origem_api: str = 'INTERNA'
    entidade_externa: str | None = None


class Error(BaseModel):
    codigo: str
    mensagem: str


class Envelope(BaseModel):
    dados: dict[str, Any] | None
    erro: Error | None
    meta: Meta


def cents(value):
    return int(Decimal(value) * 100)


def reais(value):
    return format(Decimal(value) / 100, '.2f')
