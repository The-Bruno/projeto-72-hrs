"""Contratos tipados do serviço, incluindo comandos exclusivos de coordenação."""
from typing import Annotated, Any, Literal
from pydantic import Field, StrictBool, model_validator
from app.shared.contracts import Account, Product, Money, Uid, Input
from app.infrastructure.http.contracts import Comprovado

class AvaliarMotor(Input):
    referencia_simulacao_id: Uid | None = None
    conta_id: Account
    canal: Literal['SOLICITACAO_CLIENTE', 'OFERTA_ATIVA', 'PIX']
    modalidade: Product
    valor_brl: Money | None = None
    prazo_meses: int | None = Field(None, ge=1, le=120)
    contexto_conta: Comprovado
    painel: Comprovado
    autorizacao: Comprovado


class CotacaoCartao(Input):
    referencia_simulacao_id: Uid | None = None
    parcela_maxima_centavos: Annotated[int, Field(gt=0)]
    total_financiado_centavos: Annotated[int, Field(gt=0)]
    politica_versao: str


class AvaliarCartao(Input):
    conta_id: Account
    contexto_conta: Comprovado
    painel: Comprovado
    autorizacao: Comprovado
    cartao: Comprovado
    cotacao: CotacaoCartao


class ReservarCapacidade(Input):
    conta_id: Account
    instrumento: Literal['EMPRESTIMO','CARTAO_PIX']
    referencia_simulacao_id: Uid
    consulta_id: Uid | None = None
    avaliacao: Comprovado


class TransicaoCapacidade(Input):
    conta_id: Account
    instrumento: Literal['EMPRESTIMO','CARTAO_PIX']
    resultado: Comprovado

from app.shared.contracts import Envelope


class AvaliarCenario(Input):
    cenario_id: str = Field(max_length=5)
    modalidade: Product = 'CREDITO_PESSOAL'
    versao_politica: str | None = Field(None, max_length=40)


class AvaliacaoCenarioDTO(Input):
    finalidade: Literal['EDUCACIONAL']
    cenario_id: str
    premissas: dict[str,Any]
    resultado: str
    aprovada: bool
    motivos: list[dict[str,Any]]
    motor_decisao: dict[str,Any]
    painel: dict[str,Any]
    cotacao: dict[str,Any]
    versoes: dict[str,str]


class RespostaAvaliacaoCenario(Envelope):
    dados: AvaliacaoCenarioDTO
