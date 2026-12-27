"""Contratos tipados do serviço, incluindo comandos exclusivos de coordenação."""
from typing import Annotated, Any, Literal
from pydantic import Field, StrictBool, model_validator
from app.shared.contracts import Account, Product, Money, Uid, Input
from app.infrastructure.http.contracts import Comprovado

class Enter(Input):
    conta_id: Account

class RegistrarSimulacao(Input):
    conta_id: Account
    cotacao: Comprovado

class EfetivarEmprestimo(Input):
    conta_id: Account
    simulacao_id: Uid | None = None
    avaliacao: Comprovado | None = None
    aceito_condicoes: bool = False
    ciencia_alerta: bool = False
    comando: Literal['BANESTES', 'SICOOB'] = 'BANESTES'
    valor_brl: Money | None = None
    prazo_meses: int | None = Field(None, ge=1, le=120)

class EfetivarPix(Input):
    conta_id: Account
    consulta: Comprovado
    forma_pagamento: Literal['SALDO', 'CREDITO', 'CARTAO']
    reserva_cartao: Comprovado | None = None
    simulacao_id: Uid | None = None
    avaliacao: Comprovado | None = None
    aceito_condicoes: bool = False
    ciencia_alerta: bool = False

from app.shared.contracts import Envelope
