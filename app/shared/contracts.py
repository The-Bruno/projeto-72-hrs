"""Contratos Pydantic · common."""
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, BeforeValidator, WithJsonSchema
from typing import Annotated, Any, Literal
Account = Literal['ACC-01', 'ACC-02', 'ACC-03']
Product = Literal['CONSIGNADO', 'EMPRESTIMO_CLT', 'CREDITO_PESSOAL', 'ANTECIPACAO_CREDITO', 'CREDITO_IMOBILIARIO', 'FINANCIAMENTO_VEICULOS_BENS', 'SAQUE_FGTS']

def numeric_money(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError('Valor monetário deve ser número JSON')
    return value
Money = Annotated[Decimal, Field(gt=0, le=1000000, decimal_places=2, allow_inf_nan=False), BeforeValidator(numeric_money), WithJsonSchema({'type': 'number', 'exclusiveMinimum': 0, 'maximum': 1000000, 'multipleOf': 0.01})]
Uid = Annotated[str, Field(pattern='^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')]
Consumer = Literal['APP_PF_BANESTES', 'MOTOR_CREDITO_RISCO', 'CRM_OFERTAS_602']

class Input(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Meta(BaseModel):
    servico_origem: str | None = None
    servico_destino: str | None = None
    interacao_id: Uid | None = None
    call_id: Uid | None = None
    parent_call_id: Uid | None = None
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
    fundamentos: list[dict[str, str]] = Field(default_factory=list)
    marco_retencao: str | None = None
    retencao_efetiva_ate: str | None = None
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
    dados: dict[str, Any] | None
    erro: dict[str, Any] | None
    auditoria: Audit
    motor_decisao: dict[str, Any]
    arquitetura_dados: dict[str, Any]
    chamadas_externas: list[dict[str, Any]]
    trace: dict[str, Any]
