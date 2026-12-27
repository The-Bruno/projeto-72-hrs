"""Contratos da ferramenta didática; entradas nunca aceitam renda ou aprovação livre."""
from typing import Literal
from pydantic import Field
from app.shared.contracts import Input, Product, Envelope


class ExportarCenarios(Input):
    cenario_ids: list[str] = Field(min_length=1, max_length=13)
    modalidades: dict[str, Product] = Field(default_factory=dict, max_length=13)
    formato_pagina: Literal['A3_PAISAGEM'] = 'A3_PAISAGEM'
    versao_catalogo: str = 'CENARIOS-2'


class NoGrafico(Input):
    id: str
    tipo: Literal['ATOR','HTTP','PROCESSAMENTO','DECISAO','PERSISTENCIA','RESULTADO']
    responsavel: str
    titulo: str
    texto: str
    metodo: str | None = None
    endpoint: str | None = None
    http_esperado: int | None = None
    condicional: bool = False


class ArestaGrafica(Input):
    origem: str
    destino: str
    condicao: str


class PaginaGrafica(Input):
    numero: int
    largura: float
    altura: float
    elementos: list[dict]


class CenarioGraficoDTO(Input):
    id: str
    titulo: str
    objetivo: str
    perfil: str
    modalidade: str
    aviso: str
    premissas: dict
    versoes: dict
    gerado_em_utc: str
    avaliacao: dict
    nos: list[NoGrafico]
    arestas: list[ArestaGrafica]
    paginas: list[PaginaGrafica]
    referencias: list[str]
    contratos: list[dict]


class RespostaFluxograma(Envelope):
    dados: CenarioGraficoDTO
