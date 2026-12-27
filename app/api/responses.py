"""Transporte HTTP · responses."""
from app import schemas as m
responses = {status: {'model': m.Envelope, 'description': description} for status, description in [(403, 'Política/consentimento'), (404, 'Recurso ausente'), (409, 'Conflito'), (422, 'Validação/pro-forma'), (503, 'Dados/auditoria indisponíveis')]}

simulation_responses = responses | {
    200: {'description': 'Avaliação concluída: aprovada, aprovada com alerta ou negada. Consultar dados.aprovada, resultado e motivos; erro é null.'},
    403: {'model': m.Envelope, 'description': 'Autorização ou consentimento necessário ausente/revogado.'},
    422: {'model': m.Envelope, 'description': 'Entrada inválida; negativa financeira de avaliação concluída retorna 200.'},
}
contract_responses = responses | {
    403: {'model': m.Envelope, 'description': 'Autorização ou consentimento necessário ausente/revogado.'},
    422: {'model': m.Envelope, 'description': 'Efetivação recusada por risco, fit ou capacidade; simulação negada ou condições não aceitas. Nenhum contrato ou débito é efetuado.'},
}
