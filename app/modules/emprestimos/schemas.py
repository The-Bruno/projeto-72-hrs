"""Contratos Pydantic: emprestimos."""
from app.shared.contracts import Account, Product, Money, Uid, Input, Envelope
from pydantic import Field, StrictBool, model_validator
from typing import Annotated, Literal


class Simulation(Input):
    conta_id: Account
    modalidade: Product
    valor_brl: Money
    prazo_meses: Annotated[int, Field(ge=1, le=120, strict=True)]
    canal: Literal['SOLICITACAO_CLIENTE', 'PIX'] = 'SOLICITACAO_CLIENTE'
    consulta_pix_id: Uid | None = None

    @model_validator(mode='after')
    def pix_context(self):
        if (self.canal == 'PIX') != bool(self.consulta_pix_id):
            raise ValueError('Consulta Pix é exclusiva e obrigatória no canal PIX')
        return self


class Contract(Input):
    conta_id: Account
    simulacao_id: Uid
    aceito_condicoes: StrictBool
    ciencia_alerta: StrictBool = False


class MotivoSimulacao(Input):
    codigo: str
    mensagem: str
    no: str


class CapacidadeSimulada(Input):
    renda_mensal_brl: float
    parcela_mensal_consolidada_brl: float
    indice_comprometimento_renda_pct: float
    renda_livre_brl: float


class ParcelaSimulada(Input):
    numero: int
    vencimento: str
    valor_brl: float
    amortizacao_brl: float
    juros_brl: float
    saldo_apos_brl: float
    status: Literal['A_VENCER']


class SimulacaoResposta(Input):
    simulacao_id: Uid | None
    conta_id: Account
    modalidade: Product
    valor_brl: float
    prazo_meses: int
    taxa_mensal_pct: float
    parcela_brl: float
    parcela_pro_forma_brl: float
    custo_total_simulado_brl: float
    total_juros_brl: float
    exclusoes_custo: list[str]
    expira_em: str | None
    aprovada: StrictBool
    resultado: Literal['APROVADO', 'APROVADO_COM_ALERTA', 'NEGADO']
    motivos: list[MotivoSimulacao]
    exige_ciencia_alerta: StrictBool
    cronograma: list[ParcelaSimulada]
    antes: CapacidadeSimulada | None
    depois: CapacidadeSimulada | None
    parcela_maxima_segura: float | None

    @model_validator(mode='after')
    def decisao_coerente(self):
        if self.aprovada != (self.resultado != 'NEGADO'):
            raise ValueError('Aprovação e resultado devem concordar')
        if self.resultado != 'APROVADO' and not self.motivos:
            raise ValueError('Negativa ou alerta exige motivo explícito')
        if self.aprovada and not (self.simulacao_id and self.expira_em and self.cronograma):
            raise ValueError('Aprovação exige simulação persistida e cronograma')
        return self


class RespostaSimulacao(Envelope):
    dados: SimulacaoResposta
    erro: None

    @model_validator(mode='after')
    def resultado_coerente(self):
        if self.motor_decisao.get('resultado') != self.dados.resultado:
            raise ValueError('Resultado da simulação deve corresponder ao motor')
        return self

