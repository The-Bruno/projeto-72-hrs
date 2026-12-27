"""Evidências por procedimento; nunca usar esta política para liberar execução financeira."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Politica:
    norma: str
    artigo: str
    procedimento: str

    def fundamento(self):
        return dict(norma=self.norma, artigo=self.artigo, procedimento=self.procedimento)


OFERTAS = Politica('BCB 602/2026', '9 e Capítulo III', 'AUTORIZACAO_E_AVALIACAO_DE_OFERTAS')
PAINEL = Politica('BCB 601/2026', '8', 'PAINEL_SIMULACAO_E_MEDIDAS')
SCR = Politica('CMN 5.037/2022', '12, §3º', 'AUTORIZACAO_CONSULTA_SCR')

# Uma whitelist evita que uma nova rota passe a guardar cinco anos por omissão.
CONSENTIMENTOS = {'CONSENTIMENTO_OFERTAS_SALVO': OFERTAS,
    'CONSENTIMENTO_OF_AUTORIZADO': PAINEL, 'CONSENTIMENTO_OF_RECUSADO': PAINEL,
    'CONSENTIMENTO_OF_REVOGADO': PAINEL}


def selecionar(action, context, status, result):
    """Somente fatos concluídos ou avaliações reais, não erros de transporte/validação."""
    if action in CONSENTIMENTOS and status < 400:
        return CONSENTIMENTOS[action]
    if action == 'OFERTA_AVALIADA' and result.get('oferta_id'):
        return OFERTAS
    governance_denied = status == 403 and any(node.get('no') == 'N1_GOVERNANCA' and node.get('status') == 'BLOQUEADO'
        for node in context.motor.get('trilha_arvore', []))
    if action == 'OFERTA_AVALIADA_NEGADO' and governance_denied:
        return OFERTAS
    if action == 'PAINEL_CONSULTADO' and result.get('execucao_id') and status < 400:
        return PAINEL
    if action in ('MOTOR_AVALIADO', 'CARTAO_RISCO_AVALIADO') and context.motor['aplicavel'] and status < 400:
        return OFERTAS if context.motor.get('canal') == 'OFERTA_ATIVA' else PAINEL
    if action in ('CREDITO_SIMULADO', 'CARTAO_PIX_SIMULADO') and context.motor['aplicavel'] and status < 400:
        return PAINEL
    if action == 'CREDITO_SIMULADO_NEGADO' and governance_denied:
        return PAINEL
    if action in ('CREDITO_CONTRATADO', 'CARTAO_PIX_CONFIRMADO') and status < 400:
        return PAINEL
    if action == 'PIX_CONFIRMADO' and status == 201 and result.get('forma_pagamento') in ('CREDITO', 'CARTAO'):
        return PAINEL
    return None


def identidade(action, context, result):
    # A mesma consolidação em cache é uma referência. Nova avaliação recebe novo call_id.
    fields = ('execucao_id',) if action == 'PAINEL_CONSULTADO' else (
        'consentimento_id', 'oferta_id', 'simulacao_id', 'simulacao_cartao_id',
        'operacao_cartao_id', 'pix_id', 'contrato_id')
    value = next((str(result[k]) for k in fields if result.get(k)), None)
    return action + ':' + (value or getattr(context, 'call_id', context.correlation))


REQUEST_FIELDS = {'conta_id', 'modalidade', 'valor_brl', 'prazo_meses', 'canal',
    'consulta_pix_id', 'consulta_id', 'simulacao_id', 'simulacao_cartao_id',
    'aceito_condicoes', 'ciencia_alerta', 'texto_versao', 'versao_esperada',
    'modalidades', 'ofertas_credito_pix', 'autorizar', 'forma_pagamento'}


def conteudo_minimo(action, request, result):
    """Sem recibos secretos, trace, cadastro completo ou cópia de dados do destinatário."""
    pedido = {k: v for k, v in request.items() if k in REQUEST_FIELDS}
    excluded = {'destinatario', 'notificacao', 'limite', 'novo_saldo_brl', 'saldo_brl',
        'historico', 'cronograma', 'cronograma_json', 'comprovante', 'reserva_existente'}
    resultado = {k: v for k, v in result.items() if k not in excluded and not k.startswith('_')}
    if action in ('MOTOR_AVALIADO', 'CARTAO_RISCO_AVALIADO'):
        # A trilha e a prospectiva ficam no documento da evidência; não copiar DTOs de coordenação.
        resultado = {k: v for k, v in resultado.items() if k in (
            'aprovada', 'resultado', 'motivos', 'regras_versao', 'revisao_dados',
            'painel_execucao_id', 'modalidade', 'canal', 'simulacao', 'politica_versao')}
    return pedido, resultado
