"""Contratos pequenos da base demonstrativa; valores em reais, sem float."""
from decimal import Decimal
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

Id = Annotated[int, Field(gt=0, le=2147483647)]
StrictId = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
Money = Annotated[str, Field(pattern=r'^(0|[1-9][0-9]{0,12})\.[0-9]{2}$')]
MAX_MONEY = 999999999999999
SimulationId = Annotated[str, Field(pattern=r'^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$')]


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
    forma_pagamento: Literal['SALDO_CONTA', 'CARTAO_CREDITO'] = 'SALDO_CONTA'
    id_cartao: StrictId | None = None
    # Pix no crédito vira contrato: o Squad 5 passa a exigir estes três campos em transfer().
    id_simulacao: SimulationId | None = None
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=60)] = 1
    ciente_condicoes: StrictBool = False

    @model_validator(mode='after')
    def confirmed(self):
        if not self.confirmo_destinatario:raise ValueError('Confirme o destinatário.')
        return self


OfferType = Literal[
    'CONSIGNADO',
    'EMPRESTIMO_CLT',
    'CREDITO_PESSOAL',
    'ANTECIPACAO_CREDITO',
    'CREDITO_IMOBILIARIO',
    'FINANCIAMENTO_VEICULOS_BENS',
    'SAQUE_FGTS',
    'CREDITO_NO_PIX',
    # Aceitos na entrada e no banco; passam a valer quando o Squad 1 os incluir em OFFER_CATALOG.
    'CARTAO_CREDITO',
    'CHEQUE_ESPECIAL',
    'RENEGOCIACAO',
    'PORTABILIDADE',
]


class OfferChoice(Input):
    tipo_oferta: OfferType
    autorizada: StrictBool


class OfferPreferencesInput(Input):
    escolhas: Annotated[list[OfferChoice], Field(min_length=1, max_length=12)]

    @model_validator(mode='after')
    def unique_types(self):
        codes = [item.tipo_oferta for item in self.escolhas]
        if len(codes) != len(set(codes)):
            raise ValueError('Não repita a mesma modalidade de oferta na requisição.')
        return self


class Reset(Input):
    confirmar: StrictBool


class AdvanceClockInput(Input):
    horas: Annotated[int, Field(strict=True, ge=1, le=720)] = 24


class ExternalAuthorizationInput(Input):
    servico_externo: Literal['CAIXA_FGTS', 'RECEITA_IRPF', 'OPEN_FINANCE', 'SCR']


ModalityCode = Literal[
    'CONSIGNADO',
    'EMPRESTIMO_CLT',
    'CREDITO_PESSOAL',
    'ANTECIPACAO_CREDITO',
    'CREDITO_IMOBILIARIO',
    'FINANCIAMENTO_VEICULOS_BENS',
    'SAQUE_FGTS',
]


class PainelSimulationInput(Input):
    codigo_modalidade: ModalityCode | Literal['RENEGOCIACAO', 'CREDITO_NO_PIX']
    valor_solicitado: Money
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=360)]
    consumidor: Annotated[str, Field(min_length=2, max_length=40)] = 'APP_PF_BANESTES'
    # Na renegociação, o contrato que será trocado: a parcela dele sai da conta.
    id_contrato_origem: StrictId | None = None


class CaixaFgtsBlockInput(Input):
    valor_bloqueio: Money
    referencia: SimulationId | None = None


class ContractInput(Input):
    """Campos de toda contratação. `id_simulacao` vem da resposta de /simular e só pode ser usado uma vez."""
    id_simulacao: SimulationId
    id_conta_destino: StrictId
    valor_solicitado: Money
    ciente_condicoes: StrictBool

    @model_validator(mode='after')
    def acknowledged(self):
        if not self.ciente_condicoes:
            raise ValueError('Confirme a ciência das condições antes de contratar.')
        return self


class OfferDecisionInput(Input):
    """Pergunta do canal ao Squad 4: esta oferta pode ser apresentada a este cliente?"""
    tipo_oferta: Literal[
        'CONSIGNADO', 'EMPRESTIMO_CLT', 'CREDITO_PESSOAL', 'ANTECIPACAO_CREDITO', 'CREDITO_IMOBILIARIO',
        'FINANCIAMENTO_VEICULOS_BENS', 'SAQUE_FGTS', 'CREDITO_NO_PIX', 'CARTAO_CREDITO', 'CHEQUE_ESPECIAL',
        'RENEGOCIACAO', 'PORTABILIDADE',
    ]
    iniciativa: Literal['BANCO', 'CLIENTE'] = 'BANCO'
    canal: Literal['APP', 'EMAIL', 'SMS', 'TELEFONE', 'GERENTE', 'PIX'] = 'APP'
    valor: Money
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=360)]
    taxa_juros_mensal: Annotated[str, Field(pattern=r'^0\.[0-9]{4}$')]
    id_contrato_origem: StrictId | None = None
    valor_dinheiro_novo: Money = '0.00'


class PixRefundInput(Input):
    codigo_e2e_pix: SimulationId
    valor: Money
    motivo: Literal['PEDIDO_RECEBEDOR', 'MED'] = 'PEDIDO_RECEBEDOR'

    @model_validator(mode='after')
    def positive(self):
        if Decimal(self.valor) <= 0:
            raise ValueError('Informe um valor positivo.')
        return self


class SaqueFgtsSimulateInput(Input):
    valor_solicitado: Money
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=3)]


class SaqueFgtsContractInput(ContractInput):
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=3)]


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
