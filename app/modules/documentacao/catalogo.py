"""Histórias fictícias e contratos projetados, separados dos eventos desta sessão."""
from app.shared.errors import require

VERSAO = 'CENARIOS-2'
AVISO = 'Cenário demonstrativo — resultado esperado, não uma execução desta sessão'
PRODUTOS = ('CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO',
            'CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS')
HISTORIAS = (
    ('Entrada no aplicativo','Entrada','Contexto e preferências, sem confundir abertura técnica com login.'),
    ('Devedor solicita crédito','Crédito','Explicar a interrupção por vulnerabilidade, sem conceder dinheiro novo.'),
    ('Bom pagador contrata','Crédito','Simular, reavaliar, contratar uma única vez e consultar parcelas.'),
    ('Alerta de adequação','Crédito','Comparar custo e reserva; contratar exige ciência do alerta.'),
    ('Limite prospectivo','Crédito','Somar dívida atual e nova parcela; demonstrar o limite seguro.'),
    ('Dívida no Sicoob','Integrações','Revisar fontes e bloquear novas concessões após dívida externa.'),
    ('Oferta sem opt-in','Ofertas','Interromper antes de consultar finanças quando não existe autorização.'),
    ('Oferta autorizada','Ofertas','Distinguir autorização de oferta de elegibilidade para crédito.'),
    ('Pix com saldo','Pix','Confirmar o destinatário e debitar sem duplicação ou débito parcial.'),
    ('Pix com cartão ou empréstimo','Pix','Separar instrumentos, reservas, parcelas e recuperação de resultado incerto.'),
    ('Crédito omitido no Pix','Pix','Preservar saldo e omitir crédito sem opt-in ou durante carência.'),
    ('Fontes recusadas ou indisponíveis','Integrações','Distinguir consentimento negado de falha de transporte.'),
    ('Vulnerabilidade moderada','Crédito','Comparar linhas permitidas e incompatíveis, com avaliação futura.'),
)


def catalogo():
    return [dict(id=f'SC-{i:02}', titulo=titulo, grupo=grupo, objetivo=objetivo,
                 modalidades=list(PRODUTOS) if i in (2,3,7,8,13) else ['CREDITO_PESSOAL'],
                 modalidade_padrao='CONSIGNADO' if i==13 else 'CREDITO_PESSOAL',
                 perfil='Carlos Devedor / ACC-01' if i==2 else 'Pedro Poupador / ACC-03' if i in (4,5) else
                        'Mariana / variação fictícia de 32%' if i==13 else 'Mariana Bom Pagador / ACC-02',
                 pre_condicoes='Dados controlados do servidor; fontes e autorizações são premissas, não estado da sessão.',
                 demonstrativo=True)
            for i,(titulo,grupo,objetivo) in enumerate(HISTORIAS,1)]


def selecionar(cenario_id, modalidade=None):
    item=next((row for row in catalogo() if row['id']==cenario_id),None)
    require(item,404,'CENARIO_NAO_ENCONTRADO','Cenário fictício não encontrado.')
    product=modalidade or item['modalidade_padrao']
    require(product in item['modalidades'],422,'MODALIDADE_INCOMPATIVEL','Modalidade incompatível com esta história.')
    return item,product
