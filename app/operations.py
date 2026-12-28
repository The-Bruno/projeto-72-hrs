"""Ponto único de acesso às regras. Cada squad edita a sua pasta em app/squads/."""
from app.nucleo.base import DEMO_BASE_TIME, Nucleo
from app.nucleo.comum import BusinessError, authorization_hash, dto, five_years_later, require, twenty_four_hours_later
from app.squads.s1_consentimento.regras import EXTERNAL_TERMS, OFFER_BY_CODE, OFFER_CATALOG, Consentimento
from app.squads.s2_perfil.elegibilidade import Elegibilidade
from app.squads.s3_painel.regras import Painel
from app.squads.s5_contratos.regras import Contratos


class Operations(Nucleo, Consentimento, Elegibilidade, Painel, Contratos):
    """Junta as regras dos squads em um objeto só, usado pelas rotas."""
