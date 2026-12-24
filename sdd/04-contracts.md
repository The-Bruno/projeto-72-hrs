# Contratos REST e interoperabilidade

Incremento **aprovado explicitamente em 24/12/2026**: [CHG-02](changes/CHG-02-documentacao-endpoint-json-ampliado.md). A seção 9 especifica enriquecimento documental compatível e navegação contextual; caminhos, DTOs e envelope público 1.0.0 não mudam.

Incremento aprovado em 24/12/2026: [CHG-01](changes/CHG-01-fluxo-em-todas-interacoes.md), aprovado explicitamente pelo usuário. Endpoints, schemas e envelope 1.0.0 permanecem iguais. A visualização de navegação local usa somente memória do navegador, sem chamadas HTTP, evidências regulatórias ou payloads externos inventados.

Versão de contrato `1.0.0` · Aprovado para implementação em 24/12/2026 · Base interna `/api/v1`; provedores simulados `/external/*`.

## 1. Convenções de transporte e tipos

JSON UTF-8; datas UTC ISO-8601 com `Z`; vencimentos `YYYY-MM-DD`, competência `YYYY-MM`. IDs de evidências, sessões, execução, simulação e contrato são UUID; conta usa enum ACC-01/02/03. Cabeçalhos `X-Correlation-ID` e `X-Demo-Session-ID` acompanham chamadas de domínio; UI envia `X-Conta-ID` para ações de conta. Path/body/header devem concordar. Cabeçalho inválido recebe 422; correlação ausente é gerada e retornada. Contexto de sessão não é autenticação real, RBAC ou autorização de produção.

`Idempotency-Key` obrigatório para contratar Banestes, contratar Sicoob, confirmar Pix e reset. Repetição exata retorna status/corpo originais e `Idempotency-Replayed: true`; corpo/contexto divergente com a mesma chave retorna 409. Fingerprint inclui método, rota, conta e corpo. A correlação original permanece no replay; header de replay explica por que o trace aponta ação anterior. Atualizações de preferência usam `versao_esperada` para evitar sobrescrita por aba antiga.

Requests/erros/trace só preservam dados sintéticos do catálogo e campos permitidos. Chave Pix fora da lista fictícia recebe 404 e aparece como `[CHAVE_NAO_CADASTRADA]` no histórico/auditoria; não registrar literalmente texto livre desconhecido nem valores de campos extras rejeitados. IDs/cabeçalhos inválidos são saneados antes de evidenciar. Esta regra mantém a demo fictícia mesmo diante de entrada acidental de chave real.

| Tipo lógico Pydantic | Restrição e representação |
| --- | --- |
| MoneyBRL | Número JSON finito, ≥0, máximo duas casas, ≤1.000.000.000; converter a Decimal exato/centavos antes de calcular. Entradas de valor de crédito/Pix são >0 e limitadas pelo produto. Serializer explícito garante número JSON, sem depender do default Decimal→string. |
| TaxaPct | Número JSON decimal; campo contém unidade (`taxa_mensal_pct`), sem confundir 3 com 0,03. |
| Produto | Enum das sete modalidades da Spec §4. Valores desconhecidos e campos extras retornam 422. |
| Consumidor | `APP_PF_BANESTES`, `MOTOR_CREDITO_RISCO`, `CRM_OFERTAS_602`. Expansão futura exige registro de contrato/SDD. |
| OrigemAPI | `INTERNA`, `EXTERNA_OPEN_FINANCE`, `EXTERNA_SCR`, `EXTERNA_BANCO_SICOOB`. Rótulo visual API INTERNA/API EXTERNA deriva deste enum. |
| Status nó | `PASSOU`, `ALERTA`, `BLOQUEADO`, `NAO_AVALIADO`, `NAO_APLICAVEL`. |
| Envelope[T] | Campos obrigatórios meta/dados/erro/auditoria/motor_decisao/arquitetura_dados/chamadas_externas/trace; dados é T ou null, erro é objeto ou null. |

Rotas de domínio com contexto inexistente retornam 404; sessão encerrada/versão concorrente, 409; autorização de fonte/oferta ou política atual negada, 403; validação/pro-forma, 422; fonte/auditoria indisponível, 503. Não usar 200 para esconder recusa. HTTP 500 apenas para falha inesperada, com mensagem genérica e correlação. Handlers Pydantic/HTTP/unhandled preservam o envelope; não retornar o `detail` padrão isolado.

Para o proxy Colab, consumidor browser resolve rotas relativas ao prefixo da página, sem assumir host/raiz absoluta. URLs abaixo são os caminhos lógicos do servidor. `Cache-Control: no-store` nas respostas de domínio e GET /.

## 2. Envelope comum

| Bloco | Campos obrigatórios |
| --- | --- |
| meta | `versao_contrato`, `correlation_id`, `sessao_id` (nullable), `conta_id` (nullable), `origem_api`, `timestamp_utc`, `duracao_ms` inteiro ≥0, `consumidor` nullable, `modo`, `simplificacoes` lista de códigos. |
| dados | DTO específico; erros de decisão podem conter DTO de simulação/Antes-Depois para explicar recusa. |
| erro | null no sucesso; `{codigo, mensagem, detalhes, recuperavel}` no erro. `detalhes` contém somente dados sintéticos saneados. |
| auditoria | `registrada`, `aplicavel`, `evidencia_id`, `correlation_id`, `timestamp_utc`, `retencao_ate`, `politica_retencao`, `hash_sha256`, `evidencias_relacionadas`; campos de evidência nullable somente quando não registrada/aplicável. |
| motor_decisao | `aplicavel`, `resultado`, `regras_versao`, `fit_versao`, `produto_versao`, `canal`, `flag_vulnerabilidade`, `fit_produto`, `trilha_arvore`, `prospectiva`. Sem decisão: aplicavel=false, resultado=NAO_APLICAVEL, versões/flag/fit nullable, listas vazias. |
| arquitetura_dados | `aplicavel`, `capacidade`, `execucao_id`, `semantica_versao`, `revisao_dados`, `completude`, `atualizado_em`, `fontes`, `bronze`, `silver`, `gold`, `qualidade`; quando não aplicável, IDs nullable e listas vazias. |
| chamadas_externas | Lista de chamadas reais: `{evento_id, correlation_id, origem_api, metodo, endpoint, status_http, duracao_ms, evidencia_id}`; request/response completos ficam no trace paginado. |
| trace | `{correlation_id, ultimo_cursor, eventos_url}`. Eventos são lidos por rota técnica para animação/histórico. |

`trilha_arvore[]` contém `{ordem, no, nome, status, regra_chave, regra_versao, entrada, limite, motivo}`. Nós N1_GOVERNANCA/N2_VULNERABILIDADE/N3_FIT sempre aparecem; etapa PRO_FORMA aparece nas operações com proposta financeira, em seguida aos nós, ou NAO_APLICAVEL quando não existe nova parcela. Em falha precoce, os demais são NAO_AVALIADO.

`prospectiva` contém `{aplicavel, antes, depois, parcela_nova_brl, parcela_maxima_segura, aprovado, motivos}`. `antes/depois` contêm renda_mensal_brl, parcela_mensal_consolidada_brl, indice_comprometimento_renda_pct e renda_livre_brl. Não converter a renda disponível em saldo da conta.

Exemplo sintético **ilustrativo**, não uma evidência produzida: índices arredondados só para exibição, hashes zero são placeholders de 64 caracteres; a implementação deve retornar hashes reais do documento preservado.

```json
{
  "meta": {
    "versao_contrato": "1.0.0",
    "correlation_id": "10000000-0000-4000-8000-000000000001",
    "sessao_id": "20000000-0000-4000-8000-000000000001",
    "conta_id": "ACC-02",
    "origem_api": "INTERNA",
    "timestamp_utc": "2026-12-24T15:00:00Z",
    "duracao_ms": 34,
    "consumidor": "APP_PF_BANESTES",
    "modo": "DEMONSTRACAO",
    "simplificacoes": ["DADOS_FICTICIOS", "INTEGRACOES_SIMULADAS", "CARENCIA_PIX_ABREVIADA"]
  },
  "dados": {
    "conta_id": "ACC-02",
    "divida_total_consolidada_brl": 9000.00,
    "parcela_mensal_consolidada_brl": 600.00,
    "indice_comprometimento_renda_pct": 10.00,
    "exposicao_externa_pct": 33.33,
    "margem_segura_disponivel_brl": 1500.00,
    "flag_vulnerabilidade_semantica": "BAIXA",
    "renda_mensal_brl": 6000.00,
    "renda_livre_brl": 5400.00,
    "maior_atraso_scr_dias": 0,
    "contratos": [],
    "evolucao_mensal": [],
    "por_instituicao": []
  },
  "erro": null,
  "auditoria": {
    "registrada": true,
    "aplicavel": true,
    "evidencia_id": "30000000-0000-4000-8000-000000000001",
    "correlation_id": "10000000-0000-4000-8000-000000000001",
    "timestamp_utc": "2026-12-24T15:00:00Z",
    "retencao_ate": "2031-12-24T15:00:00Z",
    "politica_retencao": "BCB_5_ANOS_IMUTAVEL",
    "hash_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
    "evidencias_relacionadas": [
      "30000000-0000-4000-8000-000000000002",
      "30000000-0000-4000-8000-000000000003"
    ]
  },
  "motor_decisao": {
    "aplicavel": false,
    "resultado": "NAO_APLICAVEL",
    "regras_versao": null,
    "fit_versao": null,
    "produto_versao": null,
    "canal": null,
    "flag_vulnerabilidade": null,
    "fit_produto": null,
    "trilha_arvore": [],
    "prospectiva": {"aplicavel": false}
  },
  "arquitetura_dados": {
    "aplicavel": true,
    "capacidade": "PAINEL_DIVIDAS",
    "execucao_id": "40000000-0000-4000-8000-000000000001",
    "semantica_versao": "SEM-1",
    "revisao_dados": 1,
    "completude": "COMPLETA",
    "atualizado_em": "2026-12-24T15:00:00Z",
    "fontes": ["CORE_BANESTES", "OPEN_FINANCE", "SCR_BACEN"],
    "bronze": {"registros": 3},
    "silver": {"registros_historicos_e_atuais": 12, "contratos_atuais_unicos": 2, "duplicatas_atuais_removidas": 1},
    "gold": {"registros": 1, "catalogo_versao": "SEM-1"},
    "qualidade": {"completa": true, "conflitos": [], "rejeitados": 0}
  },
  "chamadas_externas": [
    {
      "evento_id": "50000000-0000-4000-8000-000000000001",
      "correlation_id": "10000000-0000-4000-8000-000000000001",
      "origem_api": "EXTERNA_OPEN_FINANCE",
      "metodo": "GET",
      "endpoint": "/external/open-finance/v1/contas/ACC-02/contratos",
      "status_http": 200,
      "duracao_ms": 4,
      "evidencia_id": "30000000-0000-4000-8000-000000000002"
    },
    {
      "evento_id": "50000000-0000-4000-8000-000000000002",
      "correlation_id": "10000000-0000-4000-8000-000000000001",
      "origem_api": "EXTERNA_SCR",
      "metodo": "GET",
      "endpoint": "/external/scr/v1/clientes/ACC-02/operacoes",
      "status_http": 200,
      "duracao_ms": 3,
      "evidencia_id": "30000000-0000-4000-8000-000000000003"
    }
  ],
  "trace": {
    "correlation_id": "10000000-0000-4000-8000-000000000001",
    "ultimo_cursor": 12,
    "eventos_url": "api/v1/observabilidade/eventos?correlation_id=10000000-0000-4000-8000-000000000001"
  }
}
```

Os arrays de contratos/gráficos foram abreviados no exemplo para destacar o envelope. A resposta efetiva de painel inclui os dois contratos e seis competências, não arrays vazios para uma conta com dívida.

## 3. Catálogo de endpoints internos

Todos os retornos de domínio usam Envelope[T]. “Erros” lista códigos HTTP esperados além de validação comum 404/409/422; 500/503 seguem regras gerais. Operações de domínio geram evidência, inclusive recusas; saúde/bootstrap/polling são técnicos e têm `auditoria.aplicavel=false`.

| Método e rota | Entrada | dados / sucesso | Erros principais |
| --- | --- | --- | --- |
| GET `/api/v1/saude` | Sem sessão | `{status:"ok", schema_versao, contrato_versao}` /200 | 503 DB indisponível |
| GET `/api/v1/demo/estado` | Sem sessão; usado no bootstrap | `{sessao_id, modo, seed_versao, revisao_dados, conta_padrao:"ACC-01", simplificacoes, ultimo_backup_em, backup_status}` /200 | 503 |
| GET `/api/v1/contas` | Sessão | `{itens:[ContaResumo ×3]}` /200 | 409 sessão encerrada |
| POST `/api/v1/sessao/entrar` | `{conta_id}` | `{conta:ContaResumo, preferencias_pendentes:boolean}` /200 | 404 conta |
| GET `/api/v1/consentimentos/ofertas/{conta_id}` | Sessão/conta | ConsentimentoOfertasDTO, `versao=0`/tudo false se ausente /200 | 404 |
| PUT `/api/v1/consentimentos/ofertas/{conta_id}` | ConsentimentoOfertasInput | Snapshot completo com nova versão, horários e caminho de alteração /200 | 409 versão esperada |
| GET `/api/v1/consentimentos/open-finance/{conta_id}` | Sessão/conta | `{status:"NAO_INFORMADO" ou estado, versao, consentimento_id, escopo, criado_em}` /200 | 404 |
| POST `/api/v1/consentimentos/open-finance/{conta_id}` | `{autorizar:boolean, texto_versao:"OF-1", versao_esperada:int}` | Novo snapshot AUTORIZADO ou RECUSADO /200 | 409 versão |
| DELETE `/api/v1/consentimentos/open-finance/{conta_id}` | Query `versao_esperada` inteiro | Snapshot REVOGADO e leitura corrente invalidada /200 | 409 versão |
| GET `/api/v1/capacidades/painel-dividas/catalogo/semantico` | Query `versao=SEM-1` opcional | `{versao, proprietario, granularidade, metricas:[MetricaSemantica ×6], deduplicacao, atualizacao}` /200 | 404 versão |
| GET `/api/v1/capacidades/painel-dividas/{conta_id}` | Query `consumidor` obrigatório; `reprocessar=false` opcional | PainelDividasDTO, execução Gold e linhagem /200 | 403 sem consentimento; 503 fonte/qualidade |
| GET `/api/v1/motor/regras` | Query `versao` opcional | `{versao, parametros, produtos, matriz_fit, carencia_pix_referencia_horas, carencia_pix_efetiva_horas, simplificacoes}` /200 | 404 versão |
| POST `/api/v1/ofertas/disparar` | `{conta_id, modalidade, valor_brl?:Money, prazo_meses?:int}`; valor/prazo juntos | `{oferta_id, permitida:true, notificacao:NotificacaoDTO}` /200 | 403 opt-out/risco/fit; 422 prospectiva |
| GET `/api/v1/notificacoes/{conta_id}` | Query `limite=20` máximo100 | `{itens:[NotificacaoDTO]}` somente permitidas /200 | 404 |
| PATCH `/api/v1/notificacoes/{conta_id}/{oferta_id}/lida` | Sem body | `{oferta_id,lida_em}` /200; operação repetível | 404 de outra conta |
| POST `/api/v1/pix/destinatarios/consultar` | `{conta_id, chave_pix, valor_brl}` | `{consulta_id, destinatario, valor_brl, confirmado:false, expira_em}` /200 | 404 chave; 422 valor |
| POST `/api/v1/pix/destinatarios/confirmar` | `{conta_id,consulta_id,confirmo_destinatario:true}` | `{consulta_id,confirmado:true}` /200 | 409 expirada; 422 false |
| GET `/api/v1/pix/{consulta_id}/formas-pagamento` | Sessão/conta e consulta confirmada | FormasPixDTO /200 | 409 não confirmada/expirada |
| POST `/api/v1/pix/confirmar` | ConfirmacaoPixInput + idempotência | `{pix_id,valor_brl,valor_recebido_brl,forma_pagamento,novo_saldo_brl,contrato_id?}` /201 | 403 sem opt-in/crédito; 409 usado; 422 saldo/pro-forma |
| POST `/api/v1/emprestimos/simular` | SimulacaoInput | SimulacaoDTO /200, inclusive MEDIO_FIT seguro | 403 governança/vulnerabilidade/SEM_FIT; 422 prospectiva; 503 fontes |
| POST `/api/v1/emprestimos/contratar` | ContratacaoInput + idempotência | ContratoDTO + parcelas /201 | 403 risco atual; 409 expiração/consumida; 422 ciência/pro-forma |
| GET `/api/v1/emprestimos/{conta_id}` | Query `instituicao=TODAS ou BANESTES ou SICOOB` | `{itens:[ContratoDTO]}` /200 | 404 |
| GET `/api/v1/emprestimos/contratos/{contrato_id}/parcelas` | Sessão/conta | `{contrato_id, parcelas:[ParcelaDTO], custo_total_simulado_brl}` /200 | 404 fora de escopo |
| GET `/api/v1/auditoria/evidencias` | Filtros sessao_id/conta_id/correlation_id/acao; `apos_sequencia=0`, `limite=20` máximo100 | `{itens:[EvidenciaDTO], proximo_cursor, watermark}` /200 | 422 filtros |
| GET `/api/v1/observabilidade/eventos` | Sessão, correlation_id UUID, `apos_sequencia=0`, `limite=100` máximo500 | `{itens:[TraceEventoDTO],proximo_cursor,finalizado}` /200 | 404 correlação de outra sessão |
| POST `/api/v1/demo/reset` | `{confirmar:true}` + idempotência | `{sessao_anterior_id,nova_sessao_id,preservou_evidencias:true}` /200 | 422 confirmar false; 409 sessão |

Registrar rota literal `catalogo/semantico` antes de `/{conta_id}`. Rotas de contrato/parcelas têm segmentos suficientes para não colidir com `/emprestimos/{conta_id}`; declarar estáticas antes de dinâmicas e testar OpenAPI. Dados de sessões históricas são somente leitura via auditoria e histórico; nenhum comando altera sessão encerrada. Consulta de auditoria pode filtrar sessões anteriores para ferramenta do apresentador. Não expor documentação nem rotas de arquivos privados por static mount amplo.

## 4. DTOs de domínio

### Contas e consentimentos

`ContaResumo`: `{conta_id, nome_ficticio, iniciais, perfil, agencia_mascarada, conta_mascarada, saldo_brl, reserva_brl, renda_mensal_brl}`. Detalhes são todos sintéticos. As máscaras não são derivadas de capturas reais.

ConsentimentoOfertasInput exige todas as chaves abaixo; não interpretar campo omitido como autorização. `versao_esperada=0` cria primeira resposta; atualizações exigem versão corrente. Se Pix já estava true e continua true, preservar habilitado_em/eficaz_em; false→true reinicia carência. Qualquer revogação produz nova versão e evidência.

```json
{
  "versao_esperada": 0,
  "texto_versao": "OFERTAS-1",
  "modalidades": {
    "CONSIGNADO": true,
    "EMPRESTIMO_CLT": false,
    "CREDITO_PESSOAL": true,
    "ANTECIPACAO_CREDITO": false,
    "CREDITO_IMOBILIARIO": false,
    "FINANCIAMENTO_VEICULOS_BENS": false,
    "SAQUE_FGTS": false
  },
  "ofertas_credito_pix": false
}
```

ConsentimentoOfertasDTO adiciona `{consentimento_id,conta_id,versao,criado_em,pix_habilitado_em,pix_eficaz_em,carencia_referencia_horas:24,carencia_efetiva_horas,caminho_alteracao:"Menu → Novidades → Preferências de Ofertas"}`. No estado ausente, IDs/horários nullable. Consentimento OF tem escopo fixo demonstrativo `DIVIDAS_OPEN_FINANCE` e `CONSULTA_SCR_SIMULADA`; o segundo não é apresentado como autorização jurídica real ao SCR.

### Capacidade e catálogo

PainelDividasDTO contém conta_id, seis métricas canônicas, renda_mensal_brl, renda_livre_brl, maior_atraso_scr_dias, atualizado_em, execucao_id, semantica_versao e:

- `contratos[]`: `{chave_canonica,instituicao_id,instituicao_nome,contrato_origem_id,modalidade,saldo_devedor_brl,parcela_mensal_brl,atraso_dias,fontes,contrato_id}`. contrato_id é ID fictício conhecido nos ledgers dos mocks; não consultar contrato de outra conta.
- `evolucao_mensal[]`: `{competencia,tipo,divida_total_brl,parcela_mensal_brl}`; tipo HISTORICO_FICTICIO/ATUAL/PROJECAO.
- `por_instituicao[]`: `{instituicao_id,nome,divida_total_brl,parcela_mensal_brl,participacao_pct}`.

MetricaSemantica: `{nome,descricao,formula,unidade,tipo,granularidade,fontes,proprietario,versao,politica_nulos}`. As fórmulas e nulidade são as do Plano §5; não copiar algoritmo divergente no squad consumidor. Linhagem detalhada referencia bronze_id/silver_id/caminhos e conflitos em arquitetura_dados.qualidade; payloads brutos podem ser vistos pelos eventos de fontes no histórico.

### Crédito

```json
{
  "conta_id": "ACC-03",
  "modalidade": "CREDITO_PESSOAL",
  "valor_brl": 100000.00,
  "prazo_meses": 12,
  "canal": "SOLICITACAO_CLIENTE"
}
```

SimulacaoInput: campos acima; `canal` SOLICITACAO_CLIENTE ou PIX; `consulta_pix_id` obrigatório exclusivamente em PIX e vinculado ao mesmo recebedor/valor confirmado. Não aceitar taxa, parcela ou flag de vulnerabilidade vindas do frontend.

SimulacaoDTO: `{simulacao_id,conta_id,modalidade,valor_brl,prazo_meses,taxa_mensal_pct,parcela_brl,parcela_pro_forma_brl,custo_total_simulado_brl,total_juros_brl,exclusoes_custo:["IOF","SEGUROS","TARIFAS"],expira_em,aprovada,exige_ciencia_alerta,cronograma,antes,depois,parcela_maxima_segura}`. Árvore/versões ficam também no envelope. Proposta negada prospectiva pode ter simulacao_id persistido para rastreio; nunca permite contratação.

ContratacaoInput: `{conta_id,simulacao_id,aceito_condicoes:true,ciencia_alerta:boolean}`. `ciencia_alerta=true` obrigatório em MEDIO_FIT; para ALTO_FIT aceita false. Não permitir usar simulação PIX na rota de empréstimo comum: consumir pelo endpoint de confirmação Pix, atomicamente. Falha de revalidação pode retornar nova decisão Antes/Depois sem consumir a simulação, mas não aprovar silenciosamente mudando condições financeiras.

ContratoDTO: `{contrato_id,instituicao_id,conta_id,modalidade,principal_brl,saldo_devedor_brl,taxa_mensal_pct,prazo_meses,parcela_mensal_brl,custo_total_simulado_brl,contratado_em,status,parcelas_url}`. ParcelaDTO: `{numero,vencimento,valor_brl,amortizacao_brl,juros_brl,saldo_apos_brl,status}`. Não implementa pagamento de parcelas; listagem é a função requerida.

### Pix, notificações e evidências

FormasPixDTO: `{consulta_id,destinatario_confirmado:true,formas:[{tipo:"SALDO",disponivel,saldo_brl}, {tipo:"CREDITO",disponivel:true,exige_simulacao:true}],credito_omitido_motivo,carencia_efetiva_horas,carencia_referencia_horas,modo}`. O item CREDITO é **omitido** quando sem autorização/inelegível; o motivo pode explicar indisponibilidade sem oferecer atalho de contratação. A resposta de formas não concede crédito antecipadamente.

ConfirmacaoPixInput: `{conta_id,consulta_id,forma_pagamento:"SALDO"|"CREDITO",tipo_pix:"IMEDIATO",simulacao_id?,aceito_condicoes?,ciencia_alerta?}`. SALDO não aceita simulacao_id; CREDITO exige simulação PIX aprovada e ciências necessárias. Consulta expira em 10min; mudar valor ou destinatário exige nova consulta/confirmação.

NotificacaoDTO: `{oferta_id,modalidade,titulo,mensagem,criada_em,lida_em}`. Somente ofertas PERMITIDA entram no sino; mensagem não promete pré-aprovação sem simulação.

EvidenciaDTO: `{sequencia,evidencia_id,sessao_id,conta_id,correlation_id,acao,origem_api,timestamp_utc,retencao_ate,politica_retencao,http_status,documento_canonico_json,hash_sha256}`. Hash é recalculável conforme Plano §8. Endpoint de auditoria não permite edição/exclusão.

TraceEventoDTO: `{evento_id,correlation_id,sequencia,etapa,estado,origem_api,timestamp_utc,duracao_ms,detalhes}`. Para HTTP, detalhes inclui `{metodo,endpoint,status_http,request,response,evidencia_id}`; etapas de dados incluem contagens/linhagem, e de motor incluem nó/regra/status. A UI usa somente dados retornados, com escaping.

## 5. APIs externas simuladas

Mesmo envelope e propagação de correlação/sessão; `meta.origem_api` é sempre externa correspondente. Chamadas OF/SCR recebem `X-Consentimento-ID`, conferem consentimento atual da conta e registram evidência própria. Não aceitar consulta externa sem autorização só porque o usuário conhece a URL. Não há tráfego para servidores reais do BCB/Open Finance/Sicoob.

| Método/rota | Request | dados / resultado |
| --- | --- | --- |
| GET `/external/open-finance/v1/contas/{conta_id}/contratos` | Headers sessão/correlação/consentimento; query competencia opcional YYYY-MM | `{provider:"OPEN_FINANCE",revisao_dados,atualizado_em,contratos:[ContratoOF],historico:[SnapshotOF]}` /200; 403 consentimento, 404 conta, 503 fixture de falha. |
| GET `/external/scr/v1/clientes/{conta_id}/operacoes` | Mesmo contexto e filtro | `{provider:"SCR_BACEN",revisao_dados,data_base,operacoes:[OperacaoSCR],historico:[SnapshotSCR]}` /200; 403/404/503. |
| POST `/external/banco-externo/v1/emprestimos/contratar` | `{conta_id,valor_brl,prazo_meses}` + idempotência; parâmetros técnicos 100…1.000.000 e 1…24 meses | `{contrato:ContratoDTO,parcela_mensal_brl,revisao_dados,refletido_em:["OPEN_FINANCE","SCR_BACEN"],politica:"SIMULADOR_EXTERNO_SEM_MOTOR_BANESTES"}` /201; 409 replay conflitante/sessão, 422 entrada. |

ContratoOF: `{institutionId,contractId,productCode,outstandingBalance,monthlyInstallment,currency:"BRL",updatedAt}`. Identidade inicial Sicoob sintética: `institutionId="SICOOB"`, `contractId="EXT-ACC-02-001"`, saldo 3000 e parcela 200. Adapter usa institutionId+contractId para chave. Histórico inclui competence, saldo/parcela, sem incluir empréstimo novo antes de sua contratação.

OperacaoSCR: `{instituicao_id,numero_contrato,modalidade,saldo_devedor_centavos,prestacao_mensal_centavos,dias_atraso,data_atualizacao}`. Mesmo contrato inicial acima, saldo 300000 centavos/parcela 20000, atraso 0 (45 no seed Carlos). Mapper faz centavos→BRL uma única vez; SCR não é somado novamente a OF. Os schemas distintos existem para demonstrar adapter e dedupe, não para imitar contratos oficiais reais.

`arquitetura_dados` da chamada externa isolada descreve `aplicavel=false` enquanto não houver pipeline; resposta Sicoob informa revisão nova e invalidação, sem fingir Gold já recalculada. A consulta Banestes subsequente integra as fontes e fornece arquitetura completa. `motor_decisao.aplicavel=false` em Sicoob, que é mecanismo narrativo para mostrar risco adquirido fora do Banestes; não representa um crédito aprovado por risco real.

## 6. Erros de domínio e exemplos de decisão

| HTTP | Código | Condição / ação do cliente |
| --- | --- | --- |
| 403 | OFERTA_NAO_AUTORIZADA | Sem opt-in da modalidade/Pix; orientar preferências sem alterar automaticamente. |
| 403 | CONSENTIMENTO_OF_AUSENTE ou REVOGADO | Não consultar fontes; solicitar escolha explícita. |
| 403 | VULNERABILIDADE_ALTA | Dinheiro novo vedado por política demo; orientar Painel/educação. |
| 403 | MODALIDADE_INCOMPATIVEL_RISCO | MODERADA com produto fora de Consignado/FGTS. |
| 403 | PRODUTO_SEM_FIT | Falta elegibilidade/adequação; explicar qual requisito sintético. |
| 404 | RECURSO_NAO_ENCONTRADO | Conta/contrato/chave/versão inexistente ou fora do escopo. |
| 409 | SIMULACAO_EXPIRADA, SIMULACAO_CONSUMIDA, CONTEXTO_DIVERGENTE | Refazer fluxo na conta correta; não reaproveitar condições vencidas. |
| 409 | VERSAO_CONCORRENTE, IDEMPOTENCIA_CONFLITANTE, SESSAO_ENCERRADA | Atualizar estado ou usar chave de nova intenção. |
| 422 | VALIDACAO, DESTINATARIO_NAO_CONFIRMADO, CIENCIA_NECESSARIA | Corrigir payload/confirmar conscientemente. |
| 422 | PRO_FORMA_EXCEDE_CAPACIDADE | Reduzir valor/parcela usando parcela_maxima_segura. |
| 422 | SALDO_INSUFICIENTE, TIPO_PIX_NAO_SUPORTADO | Não debitar; não habilitar crédito automaticamente. |
| 503 | FONTE_INDISPONIVEL, DADOS_INSUFICIENTES | Não aprovar nem publicar consolidação parcial como completa. |
| 503 | AUDITORIA_INDISPONIVEL | Rollback; auditoria.registrada=false; permitir tentar novamente. |
| 500 | ERRO_INTERNO | Mensagem genérica; correlação para diagnóstico, sem stack trace. |

Exemplo parcial de blocos de recusa 422 (o envelope completo da seção 2 continua obrigatório):

```json
{
  "erro": {
    "codigo": "PRO_FORMA_EXCEDE_CAPACIDADE",
    "mensagem": "A nova parcela ultrapassa sua capacidade segura na simulação.",
    "detalhes": {"parcela_maxima_segura": 2480.00},
    "recuperavel": true
  },
  "motor_decisao": {
    "aplicavel": true,
    "resultado": "NEGADO",
    "regras_versao": "POL-DEMO-1",
    "fit_versao": "FIT-DEMO-1",
    "produto_versao": "PROD-1",
    "canal": "SOLICITACAO_CLIENTE",
    "flag_vulnerabilidade": "BAIXA",
    "fit_produto": "MEDIO_FIT",
    "trilha_arvore": [
      {"ordem": 1, "no": "N1_GOVERNANCA", "nome": "Governança", "status": "PASSOU", "regra_chave": "canal_voluntario", "regra_versao": "POL-DEMO-1", "entrada": "SOLICITACAO_CLIENTE", "limite": null, "motivo": "Solicitação do cliente, com dados autorizados"},
      {"ordem": 2, "no": "N2_VULNERABILIDADE", "nome": "Vulnerabilidade", "status": "PASSOU", "regra_chave": "limite_vulneravel_pct", "regra_versao": "POL-DEMO-1", "entrada": 4.00, "limite": 35.00, "motivo": "Situação atual BAIXA"},
      {"ordem": 3, "no": "N3_FIT", "nome": "Adequação", "status": "ALERTA", "regra_chave": "fit_poupador_pessoal", "regra_versao": "FIT-DEMO-1", "entrada": "POUPADOR", "limite": null, "motivo": "Compare o custo do crédito com sua reserva"},
      {"ordem": 4, "no": "PRO_FORMA", "nome": "Antes e Depois", "status": "BLOQUEADO", "regra_chave": "parcela_maxima_segura", "regra_versao": "POL-DEMO-1", "entrada": 3000.00, "limite": 2480.00, "motivo": "Comprometimento futuro acima de 35%"}
    ],
    "prospectiva": {
      "aplicavel": true,
      "antes": {"renda_mensal_brl": 8000.00, "parcela_mensal_consolidada_brl": 320.00, "indice_comprometimento_renda_pct": 4.00, "renda_livre_brl": 7680.00},
      "depois": {"renda_mensal_brl": 8000.00, "parcela_mensal_consolidada_brl": 3320.00, "indice_comprometimento_renda_pct": 41.50, "renda_livre_brl": 4680.00},
      "parcela_nova_brl": 3000.00,
      "parcela_maxima_segura": 2480.00,
      "aprovado": false,
      "motivos": ["COMPROMETIMENTO_FUTURO_ACIMA_LIMITE"]
    }
  }
}
```

Os R$3.000 do exemplo são saída ilustrativa do cálculo, nunca parcela aceita como entrada do cliente. Testes de endpoint devem gerar valor/prazo correspondente por cálculo do produto e reconciliar o cronograma.

## 7. Matriz de interoperabilidade entre squads

| Produtor → consumidor | Contrato/rota | Invariantes / evidência de alinhamento |
| --- | --- | --- |
| Canais/App → Consentimentos | GET/PUT ofertas; POST/DELETE OF | Opt-in granular, versão concorrente e UTC; EV-01/EV-06. |
| CRM → Motor/Ofertas | POST ofertas/disparar | Sem envio após opt-out, sem dinheiro novo ALTA; identidade da modalidade; EV-04/EV-02. |
| Dados → App PF | GET capacidade, consumidor APP_PF_BANESTES | Gold e catálogo únicos, gráficos reconciliados; EV-05/EV-06. |
| Dados → Risco | GET capacidade, consumidor MOTOR_CREDITO_RISCO | Mesma execução/semântica, revisão atual e origem de limiares; EV-02/EV-05. |
| Dados → CRM | GET capacidade, consumidor CRM_OFERTAS_602 | Flag e qualidade idênticas às do App; EV-04/EV-05. |
| Integração → Dados | OF + SCR /external/* | Correlation-ID, consentimento, identidade canônica e moedas/unidades; EV-05. |
| Crédito → Core | Simular/contratar/parcelas | Pro-forma, atomicidade, revalidação e idempotência; EV-02/EV-03. |
| Pix → Crédito/Consentimentos | Consultar/confirmar/formas/Pix + simulação | Identidade antes de pagamento, opt-in específico, carência sinalizada; EV-01/EV-03. |
| Sicoob simulado → OF/SCR → Dados | POST empréstimo externo e duas leituras | Revisão incrementada, mesmo contrato nas duas fontes e uma parcela consolidada; EV-05/EV-02. |
| Todos → Auditoria | Serviço evidência + GET evidencias | Documento canônico, cinco anos, UTC e append-only; EV-01/EV-05. |
| Todos → Apresentação | Trace/eventos/envelope | Request/response reais, origem externa explícita e sequência única; EV-05/EV-06. |

Adapters são fronteiras de tradução, sem reimplementar política de decisão. Evoluções compatíveis podem adicionar campo opcional com nova versão minor; renomear/remover campo ou mudar unidade/semântica exige major e rota `/api/v2`, alinhamento entre squads e alteração SDD aprovada. Consumers não dependem do nome físico de coluna SQLite.

## 8. OpenAPI e verificação de contratos

Definir modelos Request/Response/Envelope e exemplos para todos os status da tabela, enums e validação estrita de extras. GET `/docs` oferece navegação; GET `/openapi.json` publica 3.0.3 validado, com origem externa em tags `Externa — Open Finance`, `Externa — SCR`, `Externa — Banco Sicoob`. Rotas internas usam tags por capacidade. Docs expõem endpoints simulados, sem credenciais. Schema de auditoria deve refletir os casos registrado/não aplicável/falha e não prometer UUID inexistente.

Verificar: schema/versão real, literais antes de parâmetros, exemplos JSON válidos, 200/201/403/409/422/503 reais, identidade/correlação propagada, campos externos traduzidos e dedupe, mesmos resultados para consumidores, documentação sob prefixo Colab. A matriz é proposta de contrato; não representa aceite já recebido dos squads.

## 9. CHG-02 — contrato documental aprovado

RF-29/30 e CHG02-CA-01…10 receberam aprovação explícita em 24/12/2026. Não se cria rota de negócio ou de execução de API pelo modal. GET `openapi.json` continua retornando diretamente o documento OpenAPI 3.0.3 existente; GET `docs` continua oferecendo a documentação geral. Ambos são resolvidos relativamente ao prefixo da página.

Cada operação de `/api/v1/*` e `/external/*` deverá oferecer `operationId` único e estável, `summary`, `description`, tags e seus parâmetros/requestBody/responses reais. Os tipos/restrições são derivados dos schemas existentes, sem uma segunda especificação manual divergente. Documentação descreve os erros implementados por operação. Tags/operação da resposta do schema determinam o fragmento de navegação no Swagger; não usar caminho concreto/UUID como identificador de operação.

Metadados opcionais por operação, sem alterar o envelope de negócio:

| Campo de `x-demo` | Tipo e finalidade |
| --- | --- |
| `origem_api` | Valor do enum OrigemAPI existente; identifica operação interna ou provedor local simulado. |
| `regras_aplicaveis` | Lista de objetos `{chave, descricao, referencia}` com strings controladas pelo servidor. Explica validações/consentimentos/políticas já implementados; referência é identificador/texto e não URL executável. |
| `etapas_dados` | Lista de strings explicando as etapas de dados aplicáveis à operação, ou lista vazia se não aplicável. |
| `auditoria` | String que descreve se/como a operação produz evidência; não contém UUID fabricado nem substitui a auditoria real da chamada. |

Não colocar parâmetros numéricos independentes ou uma política paralela em `x-demo`; remeter às regras existentes e identificar que são da demonstração. Motor, versões, limites, pro-forma, linhagem e IDs efetivamente usados vêm exclusivamente do response selecionado ao mostrar “Resultado desta chamada”. Respostas antigas não são reinterpretadas com versões atuais.

O consumidor documental identifica método/template, preserva query/caminho concreto como contexto e resolve somente referências locais `#/components/schemas/...`, com controle de ciclos. Não buscar `$ref` remotos nem executar conteúdo HTML/links recebidos. Sem schema/matching, apresentar estado indisponível e acesso geral a `docs`; antes da primeira chamada, o controle contextual permanece indisponível.

Abrir documentação ou ampliar JSON não repete GET de negócio/POST, não altera contratos/saldos/consentimentos e não cria evidência regulatória. Consulta ao schema é documental e não sobrescreve o Raio-X/histórico da chamada que motivou a abertura. Snapshots para os modais são locais em memória. Nenhum impacto no DDL, na política de retenção ou na versão pública 1.0.0.

## 10. CHG-03 — apresentação visual proposta, sem mudança de API

O [CHG-03](changes/CHG-03-redesign-novo-layout.md), RF-31/CA-31, recebeu aprovação explícita em 24/12/2026: “sim, aprovo”. A mudança proposta reorganiza o HTML/CSS e a apresentação da timeline conforme `novo-layout.png`; não altera rotas, métodos, status HTTP, modelos Pydantic, envelopes, versão OpenAPI, semântica de dados ou contratos entre squads. Nenhuma migração SQLite é necessária.

Os dados exibidos continuam derivados da chamada/evento selecionados: origem interna/externa, endpoint, status, duração, request, response, stack, correlação, árvore e auditoria. Círculos verdes, neutros, alertas e bloqueios apenas representam os estados já existentes; não constituem nova regra de decisão. UUIDs, contagens, tempos e respostas presentes na imagem de referência não serão copiados como valores fixos.

Documentação por método/template, snapshots dos modais Request/Response e histórico mantêm o contrato do CHG-02. Interações locais mantêm a distinção de ausência de HTTP/auditoria do CHG-01. A tela pode manter a última chamada no Raio-X enquanto o fluxo descreve navegação local, desde que os contextos sejam identificados claramente.

GET / continua retornando HTML no-store com assets inline/embutidos; fetch, `openapi.json` e `docs` conservam o prefixo relativo do Colab. O navegador não recebe a referência privada nem depende de novas CDNs/fontes remotas. Verificações: CHG03-CA-04…10, além da regressão dos contratos aprovados.

## 11. CHG-04 — apresentação contextual em cadeia (proposta)

O [CHG-04](changes/CHG-04-ordem-paineis-layout-v2.md), RF-32/33/34, recebeu aprovação explícita “aprovo” em 24/12/2026. Propõe mudar a ordem dos painéis e a projeção/animação de etapas existentes, sem acrescentar rotas, campos, parâmetros, DTOs ou schema de banco.

Fontes de verdade continuam sendo a interação local observada, os eventos de `GET api/v1/observabilidade/eventos` filtrados pela correlação e os resultados reais do envelope, incluindo motor_decisao, arquitetura_dados, auditoria e origem. A sequência existente do trace e a ordem dos nós avaliados fundamentam o caminho mostrado. Lista de capacidades possíveis não comprova execução: não incluir fonte não consultada, nova Bronze/Silver/Gold ao usar cache ou nó não avaliado após bloqueio. Uma contratação externa direta não inventa uma passagem pela API interna. Na indisponibilidade de eventos, não preencher um caminho por suposição.

O frontend mantém em memória identidade de interação e fila de apresentação, com primeiro card imediato, demais a cada 120ms e cancelamento ao trocar de ação. Isso não muda tempo medido da API, timestamps, correlação, evidências ou respostas; não introduz espera no backend nem bloqueia retorno HTTP. Polling atualiza estados sem reiniciar/duplicar a sequência. Respostas tardias de outra interação não substituem o fluxo selecionado. Histórico conserva chamadas reais e seleção explícita pode reconstruir seu fluxo com contexto histórico.

Navegação local não gera HTTP financeiro ou evidência; mostra somente App → Ação local → Interface atualizada. A lista de etapas não aplicáveis pode continuar existindo no envelope/JSON documental, mas não produz cards no fluxo. Modais documentais, snapshots e visualizadores completos mantêm os contratos CHG-02. Movimento reduzido elimina espera/transição visual. Recursos permanecem inline, no-store e relativos ao proxy Colab. Verificações: CHG04-CA-01…10 e regressão dos contratos vigentes.
