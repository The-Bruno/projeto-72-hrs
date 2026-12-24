from decimal import Decimal
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator, BeforeValidator, WithJsonSchema

Account = Literal['ACC-01','ACC-02','ACC-03']
Product = Literal['CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO','CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS']
def numeric_money(value):
    if isinstance(value,bool) or not isinstance(value,(int,float,Decimal)):
        raise ValueError('Valor monetário deve ser número JSON')
    return value


Money = Annotated[Decimal, Field(gt=0, le=1000000, decimal_places=2, allow_inf_nan=False),
                  BeforeValidator(numeric_money),
                  WithJsonSchema({'type':'number','exclusiveMinimum':0,'maximum':1000000,'multipleOf':0.01})]
Uid = Annotated[str,Field(pattern=r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')]
Consumer = Literal['APP_PF_BANESTES','MOTOR_CREDITO_RISCO','CRM_OFERTAS_602']


class Input(BaseModel):
    model_config=ConfigDict(extra='forbid')


class Enter(Input):
    conta_id: Account


class Preferences(Input):
    versao_esperada: Annotated[int,Field(ge=0,strict=True)]
    texto_versao: Literal['OFERTAS-1']='OFERTAS-1'
    modalidades: dict[Product,StrictBool]
    ofertas_credito_pix: StrictBool


class Consent(Input):
    autorizar: StrictBool
    texto_versao: Literal['OF-1']='OF-1'
    versao_esperada: Annotated[int,Field(ge=0,strict=True)]


class Offer(Input):
    conta_id: Account
    modalidade: Product
    valor_brl: Money | None=None
    prazo_meses: Annotated[int,Field(ge=1,le=120,strict=True)] | None=None

    @model_validator(mode='after')
    def paired(self):
        if (self.valor_brl is None)!=(self.prazo_meses is None):
            raise ValueError('Valor e prazo devem ser informados juntos')
        return self


class Simulation(Input):
    conta_id: Account
    modalidade: Product
    valor_brl: Money
    prazo_meses: Annotated[int,Field(ge=1,le=120,strict=True)]
    canal: Literal['SOLICITACAO_CLIENTE','PIX']='SOLICITACAO_CLIENTE'
    consulta_pix_id: Uid | None=None

    @model_validator(mode='after')
    def pix_context(self):
        if (self.canal=='PIX') != bool(self.consulta_pix_id):
            raise ValueError('Consulta Pix é exclusiva e obrigatória no canal PIX')
        return self


class Contract(Input):
    conta_id: Account
    simulacao_id: Uid
    aceito_condicoes: StrictBool
    ciencia_alerta: StrictBool=False


class ExternalLoan(Input):
    conta_id: Account
    valor_brl: Annotated[Decimal,Field(ge=100,le=1000000,decimal_places=2,allow_inf_nan=False),
                         BeforeValidator(numeric_money),
                         WithJsonSchema({'type':'number','minimum':100,'maximum':1000000,'multipleOf':0.01})]
    prazo_meses: Annotated[int,Field(ge=1,le=24,strict=True)]


class PixQuery(Input):
    conta_id: Account
    chave_pix: Annotated[str,Field(min_length=1,max_length=100)]
    valor_brl: Money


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
    forma_pagamento: Literal['SALDO','CREDITO']
    tipo_pix: Literal['IMEDIATO']='IMEDIATO'
    simulacao_id: Uid | None=None
    aceito_condicoes: StrictBool=False
    ciencia_alerta: StrictBool=False

    @model_validator(mode='after')
    def credit_simulation(self):
        if (self.forma_pagamento=='CREDITO') != bool(self.simulacao_id):
            raise ValueError('Crédito exige simulação; saldo não aceita simulação')
        return self


class Reset(Input):
    confirmar: StrictBool

    @model_validator(mode='after')
    def confirmed(self):
        if not self.confirmar:
            raise ValueError('Confirme explicitamente o reinício')
        return self


class Meta(BaseModel):
    versao_contrato: str
    correlation_id: str
    sessao_id: str | None
    conta_id: str | None
    origem_api: str
    timestamp_utc: str
    duracao_ms: int
    consumidor: str | None
    modo: str
    simplificacoes: list[str]


class Audit(BaseModel):
    registrada: bool
    aplicavel: bool
    evidencia_id: str | None
    correlation_id: str
    timestamp_utc: str | None
    retencao_ate: str | None
    politica_retencao: str | None
    hash_sha256: str | None
    evidencias_relacionadas: list[str]


class Envelope(BaseModel):
    meta: Meta
    dados: dict[str,Any] | None
    erro: dict[str,Any] | None
    auditoria: Audit
    motor_decisao: dict[str,Any]
    arquitetura_dados: dict[str,Any]
    chamadas_externas: list[dict[str,Any]]
    trace: dict[str,Any]
