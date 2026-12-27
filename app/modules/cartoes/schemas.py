"""Contratos separados de empréstimo; comandos internos exigem comprovantes."""
from typing import Annotated
from pydantic import Field, StrictBool
from app.shared.contracts import Input, Account, Uid, Money, Envelope
from app.infrastructure.http.contracts import Comprovado


class SimularCartao(Input):
    conta_id: Account
    consulta_id: Uid
    valor_brl: Money
    prazo_meses: Annotated[int, Field(ge=1,le=12)]


class ReservarCartao(Input):
    conta_id: Account
    simulacao: Comprovado
    capacidade: Comprovado
    aceito_condicoes: StrictBool


class ResultadoCartao(Input):
    conta_id: Account
    resultado_pix: Comprovado
