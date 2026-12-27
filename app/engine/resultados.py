"""Resultados de negócio do motor, independentes do transporte HTTP."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class MotivoDecisao:
    codigo: str
    mensagem: str
    no: str


@dataclass(frozen=True)
class DecisaoCredito:
    resultado: Literal['APROVADO', 'APROVADO_COM_ALERTA', 'NEGADO']
    motivos: tuple[MotivoDecisao, ...] = ()

    @property
    def aprovada(self) -> bool:
        return self.resultado != 'NEGADO'
