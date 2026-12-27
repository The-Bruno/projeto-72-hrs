"""Identidades sintéticas do catálogo local; nenhuma consulta a cadastros reais."""
import re

# Gerado para a demonstração e estável entre renderizações e reinícios.
DEFAULT_CNPJ = '78429163000181'
DEFAULT_RECIPIENT = dict(
    destinatario_id='LOJA-CNPJ-DEMO', chave_ficticia=DEFAULT_CNPJ,
    nome_ficticio='Horizonte Comércio Fictício',
    documento_mascarado_ficticio='78.***.***/0001-** (fictício)',
    instituicao_ficticia='Instituição Demo',
)


def normalize_key(value):
    value = value.strip()
    if re.fullmatch(r'\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}', value):
        return re.sub(r'\D', '', value)
    return value
