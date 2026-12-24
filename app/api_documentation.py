"""Metadados documentais da demo, sem executar políticas ou operações bancárias."""

RULES = {
    'CONTEXTO': ('Contexto da demonstração', 'Sessão e conta devem concordar com os identificadores da operação.', 'sdd/04-contracts.md, seção 1'),
    'PREFERENCIAS': ('Preferências de ofertas', 'Oferta ativa exige autorização da modalidade. Crédito solicitado voluntariamente tem governança própria. Revogação vale na próxima ação.', 'RF-03/04/09'),
    'VERSAO': ('Concorrência de consentimento', 'A versão esperada impede sobrescrever uma escolha feita em outra aba.', 'RF-04/10'),
    'FONTES': ('Consentimento das fontes', 'Consolidar Open Finance e SCR simulados exige consentimento válido da conta. Falha de fonte impede publicar dados completos.', 'RF-10/11'),
    'DADOS': ('Consolidação Medallion', 'Preservar bruto Bronze, normalizar e deduplicar Silver e publicar métricas Gold com linhagem. Não somar o mesmo contrato de OF e SCR duas vezes.', 'RF-11/12/13'),
    'MOTOR': ('Árvore de decisão', 'Percorrer governança, vulnerabilidade e adequação do produto. Primeira recusa impede aprovação e conserva a explicação. Limiares configuráveis são política demonstrativa, não um corte legal universal.', 'RF-14/15'),
    'PRO_FORMA': ('Avaliação prospectiva', 'Somar parcelas consolidadas e nova parcela calculada, respeitando capacidade e renda livre. A recusa devolve antes/depois e parcela máxima segura.', 'RF-16'),
    'CONTRATAR': ('Revalidação da contratação', 'Revalidar conta, validade da simulação, consentimentos, ciência dos custos, regras e dívidas atuais antes de efetivar contrato e parcelas.', 'RF-17/18'),
    'IDEMPOTENCIA': ('Idempotência', 'Repetição da mesma chave, corpo e contexto devolve o resultado original. Reutilizar a chave com conteúdo diferente gera conflito.', 'RNF-08'),
    'PIX': ('Identificação e autorização Pix', 'Confirmar o recebedor antes das formas de pagamento. Saldo permanece disponível. Crédito depende de autorização Pix eficaz, modalidade e avaliação do motor. A carência abreviada é identificada no modo demonstração.', 'RF-07/08'),
    'CHAVE_PIX': ('Catálogo Pix fictício', 'Resolver somente chaves do catálogo sintético. Chave desconhecida retorna recurso ausente e é saneada nos registros.', 'RF-07; RNF-01'),
    'SICOOB': ('Dívida externa simulada', 'Registrar contrato no Sicoob simulado e atualizar revisão das fontes. A próxima avaliação Banestes considera essa parcela, sem representar a política real do Sicoob.', 'RF-19/20'),
    'AUDITORIA': ('Evidência regulatória', 'Preservar evidências append-only, correlação, UTC, hash e retenção lógica de cinco anos. Continuidade em Colab exige persistência adequada.', 'RF-21'),
    'RESET': ('Reinício da demonstração', 'Criar nova sessão com seeds fictícios e conservar as evidências e o histórico persistido das sessões anteriores.', 'RF-24'),
}

# Nome da função registrada -> título, tag, finalidade, regras aplicáveis.
OPERATIONS = {
    'health': ('Verificar saúde', 'Demonstração', 'Consultar disponibilidade e versão do armazenamento.', []),
    'state': ('Consultar sessão ativa', 'Demonstração', 'Ler sessão, revisão dos dados e estado do backup para atualizar a interface.', []),
    'accounts': ('Listar contas fictícias', 'Contas', 'Listar os três cenários sintéticos da sessão.', ['CONTEXTO']),
    'enter': ('Entrar na conta fictícia', 'Contas', 'Abrir a jornada da conta e informar se faltam preferências iniciais. Não é autenticação bancária real.', ['CONTEXTO']),
    'preferences': ('Consultar preferências de ofertas', 'Consentimentos', 'Ler a versão atual das sete modalidades e da autorização Pix.', ['CONTEXTO', 'PREFERENCIAS']),
    'save_preferences': ('Salvar preferências de ofertas', 'Consentimentos', 'Criar nova versão de escolhas e aplicar autorizações ou revogações granulares.', ['CONTEXTO', 'VERSAO', 'PREFERENCIAS', 'PIX']),
    'of_consent': ('Consultar consentimento das fontes', 'Consentimentos', 'Ler autorização, escopo e versão do consentimento Open Finance/SCR da demo.', ['CONTEXTO', 'FONTES']),
    'save_of': ('Autorizar ou recusar fontes', 'Consentimentos', 'Registrar a escolha sobre consultas externas simuladas.', ['CONTEXTO', 'VERSAO', 'FONTES']),
    'revoke_of': ('Revogar consentimento das fontes', 'Consentimentos', 'Impedir novas consultas externas com a autorização revogada.', ['CONTEXTO', 'VERSAO', 'FONTES']),
    'catalog': ('Consultar catálogo semântico', 'Dados', 'Expor definições, fórmulas e unidades das métricas Gold para múltiplos consumidores.', ['DADOS']),
    'debt_panel': ('Consolidar painel de dívidas', 'Dados', 'Consultar Core Banestes, Open Finance e SCR, publicar Gold e apresentar contratos e séries fictícias.', ['CONTEXTO', 'FONTES', 'DADOS']),
    'rules': ('Consultar regras do motor', 'Motor de crédito', 'Expor parâmetros versionados, produtos, matriz de adequação e carência Pix. Estes parâmetros são da demonstração.', ['MOTOR', 'PRO_FORMA', 'PIX']),
    'simulate': ('Simular crédito', 'Empréstimos', 'Calcular proposta e cronograma com dados consolidados. A resposta pode aprovar, alertar ou negar com justificativa.', ['CONTEXTO', 'PREFERENCIAS', 'FONTES', 'DADOS', 'MOTOR', 'PRO_FORMA']),
    'contract': ('Contratar crédito', 'Empréstimos', 'Efetivar uma simulação válida após nova avaliação e gerar parcelas fictícias.', ['CONTEXTO', 'FONTES', 'MOTOR', 'PRO_FORMA', 'CONTRATAR', 'IDEMPOTENCIA']),
    'installments': ('Consultar parcelas de contrato', 'Empréstimos', 'Listar o cronograma do contrato pertencente à sessão e à conta selecionadas.', ['CONTEXTO']),
    'contracts': ('Listar contratos', 'Empréstimos', 'Consultar os contratos fictícios da conta, com filtro de instituição.', ['CONTEXTO']),
    'offer': ('Disparar oferta fictícia', 'Ofertas', 'Avaliar autorização e risco antes de criar notificação de oferta. Notificação não equivale a crédito pré-aprovado.', ['CONTEXTO', 'PREFERENCIAS', 'FONTES', 'MOTOR', 'PRO_FORMA']),
    'notifications': ('Listar notificações', 'Ofertas', 'Ler ofertas permitidas da conta sem disparar nova oferta.', ['CONTEXTO', 'PREFERENCIAS']),
    'read_notification': ('Marcar oferta como lida', 'Ofertas', 'Atualizar a leitura de uma notificação da conta atual.', ['CONTEXTO']),
    'pix_query': ('Consultar destinatário Pix fictício', 'Pix', 'Resolver a chave sintética e criar contexto para confirmação do recebedor.', ['CONTEXTO', 'CHAVE_PIX', 'PIX']),
    'pix_recipient': ('Confirmar destinatário Pix', 'Pix', 'Registrar a confirmação expressa do recebedor antes do pagamento.', ['CONTEXTO', 'PIX']),
    'pix_forms': ('Consultar formas de pagamento Pix', 'Pix', 'Listar saldo e, quando autorizado e elegível, crédito para a consulta confirmada.', ['CONTEXTO', 'PREFERENCIAS', 'PIX', 'FONTES', 'MOTOR']),
    'pix_payment': ('Confirmar Pix fictício', 'Pix', 'Efetivar pagamento sintético com saldo ou crédito elegível, respeitando confirmação, fundos e custos.', ['CONTEXTO', 'PIX', 'MOTOR', 'PRO_FORMA', 'CONTRATAR', 'IDEMPOTENCIA']),
    'open_finance': ('Consultar contratos Open Finance', 'Externa — Open Finance', 'Provedor local simulado retorna contratos e histórico sintético para consolidação.', ['CONTEXTO', 'FONTES']),
    'scr': ('Consultar operações SCR', 'Externa — SCR', 'Provedor local simulado retorna operações e atraso, incluindo sobreposição canônica com Open Finance.', ['CONTEXTO', 'FONTES']),
    'external_loan': ('Contratar no Banco Sicoob simulado', 'Externa — Banco Sicoob', 'Criar dívida externa fictícia que será refletida em Open Finance e SCR na avaliação Banestes.', ['CONTEXTO', 'SICOOB', 'IDEMPOTENCIA']),
    'audit': ('Consultar evidências de auditoria', 'Auditoria', 'Inspecionar evidências paginadas até um watermark, com filtros e retenção lógica de cinco anos.', ['AUDITORIA']),
    'events': ('Consultar eventos correlacionados', 'Observabilidade', 'Ler trace técnico paginado de uma correlação, sem produzir nova evidência regulatória por polling.', ['CONTEXTO']),
    'reset': ('Resetar demonstração', 'Demonstração', 'Encerrar sessão ativa e inicializar os cenários fictícios preservando histórico e evidências.', ['RESET', 'IDEMPOTENCIA']),
}


def enrich_openapi(schema, routes):
    """Enriquece o schema gerado, preservando seus DTOs, caminhos e respostas."""
    for route in routes:
        if not getattr(route, 'include_in_schema', False) or route.name not in OPERATIONS:
            continue
        title, tag, purpose, keys = OPERATIONS[route.name]
        origin = {'open_finance': 'EXTERNA_OPEN_FINANCE', 'scr': 'EXTERNA_SCR', 'external_loan': 'EXTERNA_BANCO_SICOOB'}.get(route.name, 'INTERNA')
        for method in route.methods:
            operation = schema['paths'].get(route.path, {}).get(method.lower())
            if operation is None:
                continue
            operation['operationId'] = f'{route.name}_v1_{method.lower()}'
            operation['summary'] = title
            operation['tags'] = [tag]
            selected = [{'chave': key, 'descricao': RULES[key][1], 'referencia': RULES[key][2]} for key in keys]
            technical = route.name in {'health', 'state', 'events'}
            audit = 'Consulta técnica: não gera evidência regulatória.' if technical else 'Ação de domínio: evidência append-only com retenção lógica de cinco anos.'
            operation['description'] = '\n\n'.join([purpose, 'Ambiente de demonstração com dados fictícios e integrações locais simuladas.', audit] + [f'{RULES[key][0]}: {RULES[key][1]}' for key in keys])
            operation['x-demo'] = {'origem_api': origin, 'regras_aplicaveis': selected, 'etapas_dados': ['Core Banestes + Open Finance + SCR', 'Bronze: bruto preservado', 'Silver: normalização e deduplicação', 'Gold: métricas e linhagem'] if 'DADOS' in keys and route.name != 'catalog' else [], 'auditoria': audit}
            headers = [('X-Demo-Session-ID', 'Sessão técnica da demonstração.'), ('X-Conta-ID', 'Conta sintética da operação.'), ('X-Correlation-ID', 'UUID de correlação propagado pelo servidor.')]
            if 'IDEMPOTENCIA' in keys:
                headers.append(('Idempotency-Key', 'Chave obrigatória de idempotência para esta operação.'))
            parameters = operation.setdefault('parameters', [])
            for name, description in headers:
                parameters.append({'name': name, 'in': 'header', 'required': name == 'Idempotency-Key', 'description': description, 'schema': {'type': 'string'}})
    return schema
