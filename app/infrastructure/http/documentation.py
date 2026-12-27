"""Documentação dos contratos de coordenação; exemplos não contêm credenciais válidas."""
from app.infrastructure.http.runtime import servico


INTERNAL={
    '/api/v1/cartoes/{conta_id}/contexto':'Consultar cartão sintético e limite total, usado, reservado e disponível; limite não é dívida nem aprovação.',
    '/api/v1/cartoes/pix/simulacoes/{simulacao_cartao_id}/contexto':'Revalidar a simulação própria do cartão, o Pix e a capacidade; obter reserva existente para recuperação.',
    '/api/v1/cartoes/pix/reservas':'Reservar o total financiado do limite com simulação e capacidade comprovadas; não paga o Pix.',
    '/api/v1/cartoes/pix/reservas/{reserva_id}':'Consultar estado durável da reserva da conta, sem expirar resultados financeiros incertos.',
    '/api/v1/cartoes/pix/reservas/{reserva_id}/confirmar':'Comprovar o Pix efetivado e criar operação/parcelas do cartão exatamente uma vez; não cria contrato de empréstimo.',
    '/api/v1/cartoes/pix/reservas/{reserva_id}/cancelar':'Liberar limite somente após comprovação de ausência definitiva de pagamento.',
    '/api/v1/cartoes/{conta_id}/exposicoes':'Fornecer por HTTP dívidas canônicas CARTAO_PIX e projeções para a fonte lógica CORE_BANESTES; limite e reservas não são dívidas confirmadas.',
    '/api/v1/motor/avaliacoes/cartao-pix':'Avaliar cartão com opt-in Pix independente da modalidade Crédito pessoal; reusar capacidade consolidada e considerar reservas ainda fora do Gold.',
    '/api/v1/motor/capacidade/reservas':'Reservar parcela atomicamente e revalidar a margem disponível; vale para empréstimo e cartão, sem dupla contagem de dívidas já observadas no Gold.',
    '/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/efetivar':'Vincular reserva à dívida canônica comprovada sem liberar a capacidade antes de sua observação pelo Gold.',
    '/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/cancelar':'Liberar reserva somente com comprovante de ausência definitiva de efeito financeiro; repetição segura é idempotente.',
    '/api/v1/operacoes/pix/consultas/{consulta_id}/resultado':'Consultar resultado financeiro autoritativo por consulta; ausência só é definitiva quando não há comando financeiro em execução.',
    '/api/v1/motor/cenarios/avaliar': 'Projetar cenário controlado do servidor pela mesma regra do Motor. Somente leitura; comprovante EDUCACIONAL não autoriza operações financeiras.',
    '/api/v1/documentacao/contratos': 'Inventário técnico versionado das operações OpenAPI; consumo interno somente pela Documentação.',
    '/api/v1/consentimentos/avaliar': 'Avaliar autorizações vigentes, modalidade e carência. Não concede consentimento.',
    '/api/v1/motor/avaliacoes': 'Avaliar risco/fit/pro-forma e calcular cotação com dados comprovados. HTTP 200 também pode conter NEGADO.',
    '/api/v1/operacoes/contas/{conta_id}/contexto': 'Obter renda, perfil, elegibilidades e revisão autoritativos da conta fictícia.',
    '/api/v1/operacoes/contas/{conta_id}/contratos': 'Obter contratos, identidades, registros atuais e projeções do proprietário financeiro.',
    '/api/v1/operacoes/simulacoes/{simulacao_id}/contexto': 'Consultar simulação vigente da conta antes de reavaliar a contratação.',
    '/api/v1/operacoes/contratos/{contrato_id}/parcelas': 'Consultar parcelas do contrato pertencente à conta e sessão.',
    '/api/v1/operacoes/simulacoes/registrar': 'Registrar cotação comprovada e evidência raiz na mesma transação. Recusa precoce não cria linha financeira.',
    '/api/v1/operacoes/emprestimos/efetivar': 'Confirmar contrato, parcelas, simulação consumida, saldo, auditoria raiz e recibo idempotente numa transação. Origem Sicoob é exclusiva da fachada simulada.',
    '/api/v1/operacoes/pix/efetivar': 'Confirmar Pix/saldo ou crédito/parcelas/simulação com recibo na mesma transação; prova regulatória obrigatória somente no procedimento aplicável de crédito, sem guarda automática no Pix com saldo.',
    '/api/v1/pix/consultas/{consulta_id}/contexto': 'Obter consulta confirmada, valor, recebedor e expiração; não executa avaliação de formas de pagamento.',
    '/external/fontes/v1/contas/{conta_id}/historico': 'Obter snapshots fictícios históricos do proprietário Fontes Externas para composição Medallion.',
}

PUBLIC_CARD={
    '/api/v1/cartoes/regras/pix':('Política do cartão no Pix','Política demonstrativa versionada: 1x a 0%; 2…12x a 2% a.m., Price e ajuste em centavos na última parcela. Sem IOF, seguros ou tarifas; não é CET completo.'),
    '/api/v1/cartoes/pix/simular':('Simular cartão no Pix','Confirmar destinatário/valor; avaliar opt-in Pix, fontes, risco, limite e parcela futura. HTTP 200 inclui aprovada=false/NEGADO. Simular não paga nem consome limite.'),
    '/api/v1/cartoes/{conta_id}/operacoes-pix':('Consultar operações do cartão','Operações Pix próprias e limite da conta, separadas de contratos de empréstimo.'),
    '/api/v1/cartoes/operacoes-pix/{operacao_cartao_id}/parcelas':('Consultar parcelas do cartão','Parcelas por competência de fatura futura, principal, juros e saldo aberto. Soma corresponde exatamente ao total financiado.'),
    '/api/v1/pix/{consulta_id}/reconciliar':('Verificar conclusão do Pix','Recuperar saga persistida da conta, inclusive após reinício. HTTP 202 mantém reservas e informa pendência; 201 confirma o mesmo Pix/operação, sem novo envio.'),
}


def documentar_servicos(schema):
    schema['components'].setdefault('securitySchemes',{})['ContextoInterno']={
        'type':'apiKey','in':'header','name':'X-Internal-Context',
        'description':'Ticket efêmero de uso único emitido pelo processo, vinculado a execução, conta, sessão, destino, método e pai. Não é fornecido ao navegador.'}
    for path,methods in schema['paths'].items():
        for method,operation in methods.items():
            if method not in ('get','post','put','patch','delete'):continue
            operation['x-servico']=servico(path)
            if path in PUBLIC_CARD:
                operation['summary'],operation['description']=PUBLIC_CARD[path]
                operation['x-demo']=dict(origem_api='INTERNA',regras_aplicaveis=[dict(chave='CARTAO_PIX',descricao='CHG-22/23; instrumentos separados, consentimento e capacidade revalidados.',referencia='RF-65…68')],etapas_dados=[],auditoria='Avaliações e confirmações de crédito preservam a prova do procedimento aplicável; consultas, reservas e reconciliação não geram cópias automáticas.')
            if path.startswith('/api/v1/documentacao/') or path=='/api/v1/motor/cenarios/avaliar':
                operation.setdefault('description',
                    'Documentação didática com premissas fictícias controladas pelo servidor. Não usa a conta ativa como fotografia, '
                    'não cria operações financeiras, notificações ou evidências regulatórias e não altera o Fluxo atual. '
                    'GET de fluxograma e PDF compartilham o mesmo grafo/paginação; resultado esperado não representa uma execução da sessão.')
                operation['x-demo']=dict(origem_api='INTERNA',regras_aplicaveis=['CHG-13 / RF-51…53'],
                    etapas_dados=[],auditoria='Consulta/exportação técnica: não gera evidência regulatória.',finalidade='EDUCACIONAL')
            if 'x-demo' not in operation:
                origin='EXTERNA_FONTES_SIMULADAS' if path.startswith('/external/') else 'INTERNA'
                operation['x-demo']=dict(origem_api=origin,regras_aplicaveis=[],etapas_dados=[],
                    auditoria='Procedimento avaliado pelo servidor: evidência mínima somente com fundamento aplicável; leituras comuns e comandos de reserva não geram guarda automática.')
                if path.endswith(('/efetivar','/registrar')):
                    operation['x-demo']['auditoria']='Comando interno: quando obrigatória, confirma a evidência do procedimento raiz na mesma transação financeira; transporte e Pix com saldo não criam guarda automática.'
                operation.setdefault('description','Consultar as chamadas HTTP reais da interação, sem auditar o polling ou alterar o contexto do simulador.')
            operation.setdefault('parameters',[]).append(dict(name='X-Interacao-ID',**{'in':'header'},required=False,
                description='UUID de um clique/submit do apresentador. Agrupa raízes; não concede privilégios.',schema={'type':'string','format':'uuid'}))
            if path not in INTERNAL:continue
            operation['description']=INTERNAL[path]+' Comunicação HTTP/TCP em loopback, no mesmo FastAPI/SQLite. Contexto de serviço obrigatório; chamadas públicas retornam 403. Prazo por dependência até 5s, orçamento raiz 15s. Sem retry automático de mutações.'
            operation['security']=[{'ContextoInterno':[]}]
            operation['x-interno']=True
            for status,description in [('403','Chamador/contexto/autorizações recusados'),('409','Estado, revisão, simulação ou contexto conflitante'),('422','Entrada ou efetivação financeira recusada'),('503','Dependência, prazo ou persistência indisponível')]:
                operation.setdefault('responses',{})[status]=dict(description=description,content={'application/json':{'schema':{'$ref':'#/components/schemas/Envelope'}}})
    endpoint='/api/v1/consentimentos/avaliar'
    schema['paths'][endpoint]['post']['requestBody']['content']['application/json']['example']=dict(
        conta_id='ACC-01',canal='SOLICITACAO_CLIENTE',modalidade='CREDITO_PESSOAL',finalidade='CREDITO')
