# CHG-12 — Serviços por HTTP e Fluxo de chamadas reais

Data: 25/12/2026 · Estado: **aprovado pelo usuário em 25/12/2026; implementado e validado localmente**.

## 1. Decisão acordada e limite desta entrega

O usuário definiu: **um app FastAPI, um servidor Uvicorn, uma porta e um arquivo SQLite**, com serviços organizados por responsabilidade, propriedade lógica de tabelas e chamadas HTTP entre serviços. O Fluxo deve mostrar essas chamadas e permitir entender quem chamou quem. Vários apps/bancos são tecnicamente possíveis, mas **não fazem parte desta proposta**.

Aprovação explícita registrada: “Sim”, em 25/12/2026. A implementação deste CHG está autorizada; a nova opção de cenários/PDF será objeto de CHG posterior, ainda sujeito a revisão. Constituição preservada. Entrega local, sem commit/push.

Os123 testes CHG-11 são a referência pré-refatoração. O CHG-12 possui143 testes distintos aprovados no consolidado, incluindo20 BDD novos; execução integral e29 rechecagens finais registradas em validation/chg12.md. Os comentários explicativos recentemente solicitados permanecem e devem acompanhar as novas responsabilidades.

## 2. Diagnóstico e objetivo

Hoje os serviços compartilham `Core`, Store e funções de domínio; apenas parte dos provedores externos usa HTTP ASGI simulado. `Core` combina contas, consentimentos, empréstimos, Pix, pipeline e motor por herança múltipla. Há SQL com JOIN entre dados Silver, instituições e contratos de outros domínios. O Fluxo mistura chamadas, etapas internas, auditoria e ações locais e pode apresentar eventos dos nós depois da auditoria, embora as regras tenham sido calculadas antes.

Separar arquivos não resolve essas dependências. A refatoração proposta substitui o `Core` transversal por serviços com clientes HTTP tipados, contratos explícitos e repositories do próprio domínio. Funções internas continuam existindo dentro de cada serviço; não se transforma cada função em endpoint.

**Fronteira financeira proposta:** Operações Bancárias fica responsável pelo registro operacional de contas, simulações, contratos, parcelas e pagamentos. Empréstimos coordena as APIs e não possui persistência própria. Isso permite confirmar contrato, parcelas, consumo da simulação e saldo numa única transação do proprietário financeiro. Não é o atual objeto `Core`: esse serviço não implementa consentimentos, consolidação, marketing, regras de elegibilidade ou interface.

## 3. Requisitos e precedência

| ID | Requisito | Aceite |
| --- | --- | --- |
| RF-46 | Executar comunicação entre capacidades por HTTP/TCP real em loopback, no mesmo app/porta; sem chamada direta de serviço ou repository de outro domínio. | CA-46 |
| RF-47 | Estabelecer proprietário exclusivo das 27 tabelas existentes; separar operações financeiras, consentimentos, motor, dados, ofertas, Pix, fontes simuladas e infraestrutura. | CA-47 |
| RF-48 | Mostrar no Fluxo somente chamadas HTTP da interação atual do apresentador, com chamador, destinatário, método, endpoint, início, status e duração, preservando hierarquia e chamadas repetidas. | CA-48 |
| RF-49 | Preservar decisão explicável, autorização, atomicidade financeira, revalidação, idempotência e evidência de cinco anos diante das chamadas encadeadas, falhas e concorrência. | CA-49 |
| RF-50 | Tornar a estrutura do código, contratos e documentação coerentes com cada serviço, incluindo comentários sobre regras, dependências HTTP e transações; manter execução local/Colab com uma porta. | CA-50 |
| RNF-19 | Isolamento arquitetural verificável por testes de imports/SQL e manifesto de propriedade; sem `Core` transversal, JOIN entre proprietários, acesso cruzado por views ou objeto de serviço passado a outro domínio. | CA-47/50 |
| RNF-20 | Chamadas internas com destino fixo em loopback, prazos finitos, correlação/hierarquia e tratamento de falhas; sem locks reentrantes controlados pelo cliente ou transação SQLite aberta durante espera HTTP. | CA-46/49 |
| RNF-21 | Trace de transporte fiel ao começo/fim da chamada, separado de auditoria e cálculo; não inferir chamadas por nome de etapa, completude Gold ou resposta HTTP200. | CA-48 |
| RNF-22 | Regressão de jornadas e banco existente; imports sem servidor/banco implícito, cliente HTTP fechado no shutdown, privacidade e recursos inline/no-store sob proxy. | CA-49/50 |

Após aprovação, RF-48 substitui a projeção visual antiga de RF-23/33 e os cards locais do CHG-01/04: saem cards de App/Ação local/Interface, Bronze/Silver/Gold, auditoria e nós de decisão. Não remover esses dados do Raio-X, documentação, smartphone ou auditoria. RF-40/41 continuam valendo: somente interações do simulador/disparadores modificam o contexto do Fluxo; painel sempre presente; Ferramentas/histórico/JSON não o substituem. Dimensões e legibilidade CHG-10 preservadas. Sem mudança de critérios financeiros, sete produtos, seeds, consentimentos ou semântica HTTP do CHG-11.

## 4. Serviços, propriedade e estrutura

### 4.1 Responsabilidades

| Serviço | Responsabilidade | Obtém de outros serviços por HTTP |
| --- | --- | --- |
| Empréstimos | Coordenar simular/contratar, montar a resposta pública e explicar a jornada. Sem SQL próprio. | Autorizações, contexto da conta, painel, avaliação/cotação e registro financeiro. |
| Operações Bancárias | Ser dono dos registros financeiros e da consistência de saldo, cronograma, simulação consumida e pagamento. Servir dados do Core Banestes simulado. | Recebe comprovantes válidos da coordenação; não executa políticas de outros domínios. |
| Consentimentos | Preferências de ofertas/Pix, carência e autorização Open Finance/SCR, com versões. | Contexto mínimo da conta quando necessário. |
| Motor de Crédito | Produtos, taxas/regras/fit, cálculo do cronograma, avaliação atual e pro-forma; decisão tipada sem HTTP na regra pura. | Recebe DTOs/comprovantes de conta, dados e autorização obtidos pela coordenação; não lê suas tabelas. |
| Painel de Dívidas | Bronze/Silver/Gold, deduplicação, cache, linhagem, catálogo e séries. | Consentimentos, dados Core por Operações Bancárias, Open Finance e SCR simulados; regras versionadas quando necessárias ao cálculo semântico. |
| Ofertas | Avaliar disparos, manter ofertas/notificações e leitura. | Consentimentos, contexto da conta, painel e motor; nunca usa a aprovação HTTP da simulação como elegibilidade. |
| Pix | Destinatários/consultas/confirmação, formas de pagamento e coordenação do pagamento. | Consentimentos, conta, avaliação/simulação de empréstimos e efetivação financeira. |
| Fontes Externas Simuladas | APIs Open Finance/SCR e fachada Sicoob; formatos/fixtures externos e snapshots fictícios. | Dados autorizados e registros financeiros por Operações Bancárias; autorização por Consentimentos se ainda não existir comprovante válido na cadeia. |
| Infraestrutura | Sessão demo, migração/seeds/backup, contexto de execução, transações, evidência, idempotência e trace. | Não coordena regras bancárias. Interface técnica comum explicitamente limitada. |

`GET /api/v1/contas`, consultas de operações e contextos da conta pertencem ao proprietário Operações Bancárias. A fachada de entrada `/api/v1/sessao/entrar` compõe conta e preferências por HTTP, sem ler tabelas de Consentimentos. Sicoob continua externo/simulado: solicita ao proprietário financeiro o registro da dívida externa. O valor de instituição e a dispensa do motor Banestes não podem ser escolhidos por um pedido público de contratação Banestes.

### 4.2 Propriedade completa das tabelas existentes

O manifesto complementar [CHG-12-propriedade-tabelas.json](CHG-12-propriedade-tabelas.json) é a referência verificável para T-109/T-118.

| Proprietário | Tabelas |
| --- | --- |
| Operações Bancárias | `instituicoes`, `contas`, `simulacoes_credito`, `contratos_credito`, `parcelas_credito`, `pix_transacoes` |
| Consentimentos | `consentimentos_ofertas`, `consentimentos_ofertas_itens`, `consentimentos_open_finance` |
| Motor de Crédito | `produtos_credito`, `regras_motor_decisao`, `matriz_fit_produto` |
| Painel de Dívidas | `pipeline_execucoes`, `datalake_bronze_raw`, `datalake_silver_dividas`, `silver_linhagem_bronze`, `semantic_painel_dividas`, `semantic_evolucao_mensal` |
| Ofertas | `ofertas_eventos` |
| Pix | `pix_destinatarios`, `pix_consultas` |
| Fontes Externas Simuladas | `snapshots_dividas_fonte` |
| Infraestrutura | `schema_migrations`, `demo_sessoes`, `idempotencia_requisicoes`, `trace_eventos`, `audit_evidencias` |
| Empréstimos | Nenhuma; serviço coordenador. |

Tabela única não será dividida por linha/instituição entre proprietários. Por exemplo, tanto o registro financeiro Banestes quanto o Sicoob são escritos pela API proprietária de `contratos_credito`, sem dar acesso direto dessa tabela à fachada Sicoob ou ao Painel. Fontes simuladas consultam esses registros por API, e seus snapshots históricos continuam sob o próprio domínio.

O repository atual que faz JOIN de Silver com instituições/contratos será substituído por composição de DTOs obtidos por API; identificar contrato/instituição no payload normalizado e no bruto autorizado já existente. `snapshots_dividas_fonte` deixa de ser lida pelo repository de dados e passa à API do proprietário. Foreign keys podem continuar atravessando tabelas no mesmo SQLite: integridade referencial automática não autoriza SELECT/JOIN entre domínios.

Infraestrutura pode acessar suas cinco tabelas e abrir/fechar uma conexão de unidade de trabalho, mas não pode esconder consultas bancárias em um helper genérico. Bootstrap/migração/restauração/reset são operações administrativas coordenadas por infraestrutura, com lista fechada de tabelas e módulos de seed de cada proprietário; são a exceção explícita à inicialização de dados, não um caminho disponível aos serviços de negócio. Auditoria/idempotência/trace participam da unidade de trabalho por interface técnica comum.

Não há renomeação de tabelas/colunas, migração destrutiva ou banco novo propostos. Os campos de rastreamento novos cabem no `detalhes_json` de trace e no documento canônico de novas evidências. DDL, evidências antigas e seus hashes permanecem. Se a implementação revelar necessidade real de DDL adicional, voltar ao SDD antes de aplicá-lo.

### 4.3 Organização proposta

```text
app/
  main.py                         # factory, configuração e registro dos routers
  modules/
    emprestimos/                  # router, schemas, service e clients; sem repository
    operacoes_bancarias/           # router, schemas, service, repository e transação financeira
    consentimentos/               # router, schemas, service, repository e clients
    motor_credito/                # router, schemas, service, repository e regras puras
    painel_dividas/                # router, schemas, service, repository, pipeline e clients
    ofertas/                      # router, schemas, service, repository e clients
    pix/                          # router, schemas, service, repository e clients
    fontes_externas/               # routers/mocks, schemas, repository e clients
  infrastructure/
    http/                         # clientes TCP, middleware e contexto técnico
    persistence/                  # conexão, unidade de trabalho, schema e bootstrap
    audit/                        # evidências, retenção e consulta técnica
    tracing/                      # chamadas HTTP, interação e consulta de eventos
    idempotency/                  # registro e replay
    demo/                         # sessão, saúde e reset
  shared/                         # tipos/cálculos puros, sem lookup de outro domínio
  web/, templates/, static/       # interface e recursos locais já organizados
```

Não manter o `Core` por trás dos módulos novos. Cada serviço recebe somente configuração/infraestrutura necessária e clientes HTTP tipados. Regras puras podem compartilhar utilitários matemáticos; não compartilhar objetos de negócio mutáveis, conexão SQLite, repositories ou a implementação do serviço vizinho. Nomes de operações em português e comentários curtos explicam invariantes/ordem/consistência. Reexports compatíveis de schemas públicos são permitidos; não manter fachada que continue acoplada ao Core antigo.

## 5. Transporte HTTP real no mesmo processo

Produção demonstrativa local e Colab: `httpx.AsyncClient` com transporte TCP normal para `http://127.0.0.1:<porta-do-Uvicorn>`. **Não usar ASGITransport nem invocar handler/função do outro domínio como substituto do HTTP** nesta demonstração. A composição usa uma instância FastAPI e Uvicorn de um worker, capaz de atender outras requisições enquanto um handler aguarda I/O assíncrono.

- Configuração explícita `BANESTES_INTERNAL_BASE_URL`, padrão `http://127.0.0.1:8000`; cliente restrito ao host de loopback e porta configurada. Não derivar destino de Host, parâmetros do usuário, URL pública, túnel ou prefixo Colab.
- Criação/fechamento do cliente no ciclo de vida da aplicação; importar módulos não inicia servidor, rede ou banco. Não chamar o próprio servidor antes de ele estar pronto.
- Testes integrados sobem Uvicorn em porta livre e injetam o endereço correspondente. TestClient serve apenas para testes isolados que não dependam da cadeia TCP; testes de cadeia usam servidor real. O notebook continua em quatro células principais e uma porta8000, sem outro processo/app/banco obrigatório.
- Timeout inicial proposto: conexão/pool/escrita1s, leitura por dependência até5s, respeitando orçamento total da operação raiz de15s. Propagar prazo restante confiável; não reiniciar o orçamento a cada chamada. Timeout/conexão indisponível vira503 `DEPENDENCIA_INDISPONIVEL` no consumidor público, sem aprovação financeira.
- Sem retry automático de mutações. Retry de leitura, se futuramente necessário, deve ser explícito e cada tentativa aparecer como chamada distinta; esta entrega não precisa de retry automático.
- Rotas internas de leitura/registro recebem contexto de serviço validado por infraestrutura: credencial interna efêmera do processo, chamador permitido, alvo/método/conta/sessão e vínculo à execução. Não expor credenciais no browser, URL, trace, evidência ou exemplos. Headers enviados pelo browser não concedem privilégio interno nem permitem burlar auditoria.

Isso demonstra comunicação por HTTP, mas continua um monólito de implantação e falha compartilhadas. A propriedade de dados é uma garantia arquitetural testada, não isolamento de permissões por banco SQLite nem autenticação bancária de produção.

## 6. Contratos entre serviços

### 6.1 Rotas existentes e novos contratos

Preservar rotas públicas existentes, sete modalidades, unidades, validação de conta/sessão, JSON padrão e a semântica CHG-11: simulação concluída200 mesmo quando NEGADO; efetivação financeira recusada422; consentimento necessário ausente403; conflito409; fonte/persistência indisponível503. O caminho público não revela a organização física dos módulos.

| Contrato proposto | Consumidores | Conteúdo e comportamento |
| --- | --- | --- |
| POST `/api/v1/consentimentos/avaliar` | Empréstimos, Ofertas, Pix, Painel/fontes | `{conta_id,canal,modalidade?,finalidade}` →200 com `{autorizada,motivos,versoes,consentimento_fontes_id,carencia_eficaz}`. Avalia autorização existente, sem concedê-la ou alterar escolhas. Resultado autorizada=false leva o consumidor a403 quando a operação solicitada exige a autorização. Não chamar outras capacidades depois de uma autorização obrigatória negada. |
| GET `/api/v1/operacoes/contas/{conta_id}/contexto` | Coordenadores e Motor via DTO obtido pelo chamador | Renda, perfil, elegibilidades e metadados da conta sintética, com revisão. Não permitir que o frontend forneça perfil/flag/renda para obter aprovação. |
| GET `/api/v1/operacoes/contas/{conta_id}/contratos` | Painel, fontes simuladas e consultas de empréstimos | Contratos/parcelas autorizados por conta/instituição/competência, unidades e identificação canônica. Leitura com filtros fechados; sem SQL fornecido pelo consumidor. |
| GET `/api/v1/capacidades/painel-dividas/{conta_id}` | Empréstimos, Ofertas, Pix/App | Contrato semântico existente, mais metadados de transporte/revisão. Cache válido retorna dados sem inventar consultas às fontes; requisição ao próprio Painel continua sendo uma chamada real. |
| POST `/api/v1/motor/avaliacoes` | Empréstimos, Ofertas, Pix | `{conta_id,canal,modalidade,valor_brl?,prazo_meses?,contexto_conta,painel,autorizacao}` com DTOs e comprovantes válidos dos serviços. Regras/taxas/fit vêm das tabelas do Motor. Retorna200 com decisão, motivos, trilha, versões e cotação/cronograma/pro-forma quando aplicáveis; dados insuficientes503 e entrada inválida422. Não aceita aprovação/flag/taxa imposta pelo browser. |
| POST `/api/v1/operacoes/simulacoes/registrar` | Empréstimos | Registro interno da cotação/decisão calculada, com conta/revisões/comprovantes; recusa precoce continua sem registro financeiro de simulação. Não gera concessão de crédito. |
| POST `/api/v1/operacoes/emprestimos/efetivar` | Empréstimos e fachada Sicoob, com comandos distintos | Efetivação financeira atômica. Para Banestes: simulação válida, decisão atual e ciências. Para Sicoob: comando externo sintético com política demonstrativa própria e instituição fixada pelo chamador autorizado. Retorno201 ou422/409/503; nunca aceitar troca de origem pelo corpo público Banestes. |
| GET `/api/v1/pix/consultas/{consulta_id}/contexto` | Empréstimos/Operações por coordenação Pix | Contexto de destinatário/valor/confirmação/expiração, com conta/sessão. Não confundir com o endpoint de formas de pagamento, evitando recursão de avaliação. |
| POST `/api/v1/operacoes/pix/efetivar` | Pix | Validar comprovantes e efetivar pagamento: saldo ou consumo da simulação/contrato Pix. Saldo, contrato, parcelas, consumo e pagamento na mesma transação financeira. |
| GET `/api/v1/observabilidade/interacoes/{interacao_id}/chamadas` | UI do apresentador | ChamadaDTOs da sessão/conta/interação, cursor e término das raízes, sem produzir novas chamadas no próprio Fluxo. Não incluir eventos de regra/auditoria como se fossem HTTP. |

Esses contratos novos recebem modelos tipados, exemplos exclusivamente fictícios, descrições de erros e identificação de serviço no OpenAPI3.0.3. Os endpoints de registro/contexto são internos à coordenação e exigem o contexto validado; não acrescentar botões de administração no smartphone. As rotas `/external/*` continuam sendo os provedores simulados e o segundo app.

### 6.2 Identidade e rastreamento de chamadas

| Identificador | Significado |
| --- | --- |
| `interacao_id` | Um clique/submit/ação do apresentador; pode gerar mais de uma chamada raiz do browser. Navegação local sem HTTP não fabrica chamada. |
| `correlation_id` | Uma requisição raiz e suas dependências; preserva a correlação atual entre auditoria/envelope/trace. Várias raízes da mesma interação podem ter correlações distintas. |
| `call_id` | Uma tentativa HTTP real, raiz ou filha; nunca reutilizado para fundir duas chamadas repetidas ao mesmo endpoint. |
| `parent_call_id` | Chamada HTTP que iniciou a filha; null na raiz App→API. |
| `servico_origem` / `servico_destino` | Chamador e proprietário da operação; não inferir identidade de serviço somente do path ou de um header público. |

Propagar `X-Interaction-ID`, `X-Correlation-ID`, `X-Call-ID`, `X-Parent-Call-ID`, sessão/conta e prazo restante com contexto confiável nas chamadas internas. Browser pode informar interação/correlação válidas, mas não escolher um pai interno ou identidade de serviço. Ampliar meta/trace de novas respostas sem remover os blocos existentes; adaptar DTOs e consumidores junto com OpenAPI e os exemplos, explicitando o novo contrato da demo em desenvolvimento. Não declarar igualdade integral com o snapshot CHG-11.

ChamadaDTO: `{call_id,parent_call_id,interacao_id,correlation_id,servico_origem,servico_destino,metodo,endpoint,origem_api,iniciada_em,finalizada_em,duracao_ms,estado,status_http,erro_transporte,idempotency_replayed,request,response}`. Estado é `EM_ANDAMENTO|CONCLUIDA|FALHOU|CANCELADA`; status_http nullable somente sem resposta HTTP recebida. Request/response saneados; não registrar credenciais internas. Contas e sessão filtradas pelo servidor. Cursor usa eventos persistidos ordenados por sequência de início, não pela conclusão dos filhos.

## 7. Consistência, locks e evidência

### 7.1 Coordenação sem deadlock

Operações raiz mutáveis mantêm uma exclusão de execução demonstrativa por aplicação; filhos HTTP dessa mesma operação recebem um vínculo interno validado e não tentam adquirir o mesmo lock como se fossem raízes novas. Esse vínculo é criado/validado no servidor, tem prazo e é encerrado ao terminar a raiz. Uma chamada direta não pode usar um header booleano para escapar da exclusão. Consultas técnicas/polling não ficam esperando o lock de negócio.

Não manter transação SQLite aberta enquanto aguarda HTTP. Obter autorizações, versões e decisão por HTTP antes de `BEGIN IMMEDIATE`; a serialização das mutações raiz impede que outro fluxo participante altere consentimento, regra ou dívida entre essa avaliação e a efetivação. Todas as escritas de domínio, inclusive Sicoob e revogação, seguem essa disciplina. Comprovantes são vinculados a conta/sessão/execução/revisões e não são reutilizados depois do prazo. Detecção de ciclos observa método+operação na cadeia, com profundidade máxima8; rejeitar encadeamento cíclico com503 e motivo técnico, sem recursão infinita.

### 7.2 Um proprietário do commit financeiro

O último comando HTTP ao serviço Operações Bancárias executa, na sua conexão, todas as alterações financeiras e o consumo da simulação. Infraestrutura grava nessa mesma transação evidência financeira, recibo/resposta idempotente e versões. Uma falha de evidência antes do commit reverte todas essas alterações. Pix não grava `pix_transacoes` numa transação separada depois do débito; o pagamento faz parte desse comando.

Empréstimos/Pix são coordenadores e não fazem uma segunda gravação financeira ou uma segunda evidência obrigatória depois do commit. O comando final recebe contexto raiz confiável para persistir o resultado público recuperável da operação; o coordenador devolve esse resultado sem recalcular ou mudar decisão/status. Leituras/avaliações anteriores podem ter suas próprias evidências, identificadas como tais, sem equivaler a contratação.

Idempotência permanece por sessão/chave e fingerprint público método/rota/conta/corpo. O recibo final vincula a chave raiz ao resultado na mesma transação financeira. A infraestrutura pode usar a tabela idempotente existente e chaves internas derivadas da execução, sem criar nova tabela ou sobrescrever resposta histórica. Nova tentativa de efetivação com a mesma chave recupera o resultado anterior e não concede novamente.

Se houver perda da resposta HTTP **depois** do commit, não prometer rollback de algo já confirmado. Registrar tentativa sem resposta como erro de transporte, informar503 `RESULTADO_A_CONFIRMAR` se o coordenador não conseguir recuperar o recibo e orientar repetição com **a mesma chave**. A resposta201 persistida não pode ser substituída pelo erro de entrega. Testar perda antes/depois do commit. Replays antigos conservam corpo/status/hashes; nova tentativa tem um call_id de transporte próprio e indicação de replay, sem reproduzir no Fluxo chamadas filhas antigas como se tivessem ocorrido agora.

## 8. Fluxo em tempo real

### 8.1 O que aparece

Um card por **call_id efetivamente iniciado**, com uma conexão pai→filho. Card apresenta chamador→destinatário, método/path, API interna/externa, estado inicial Em andamento e somente depois status HTTP real/duração. Atualizar o mesmo card na resposta, sem duplicar request/response. Uma chamada raiz200 pode indicar decisão NEGADO em informação auxiliar; isso não vira403 nem um novo nó de API.

Exemplo de simulação sem cache, sujeito aos ramos realmente executados:

```mermaid
flowchart TD
    A[App: POST emprestimos/simular] --> B[Empréstimos: API Consentimentos]
    A --> C[Empréstimos: API Contexto da conta]
    A --> D[Empréstimos: API Painel de Dívidas]
    D --> E[Painel: API Operações / dados Core]
    D --> F[Painel: API Open Finance simulada]
    D --> G[Painel: API SCR simulada]
    F --> H[Open Finance: API Operações]
    G --> I[SCR: API Operações]
    A --> J[Empréstimos: API Motor de Crédito]
    A --> K[API Operações: registro de simulação, se aplicável]
```

O desenho acima explica dependências possíveis, não é uma lista fixa de cards nem impõe chamadas extras. A implementação usa ordem sequencial de consentimento→conta→painel→motor, com parada antecipada quando necessária. Cache do Painel elimina somente chamadas às fontes/extrações que ele dispensar. Comprovante de autorização já válido na mesma cadeia pode dispensar avaliação repetida nas fontes; não fingir que essa API foi chamada de novo.

### 8.2 O que deixa de ser card

Auditoria/retencão, Bronze/Silver/Gold, nós1/2/3, pro-forma, acesso ao SQLite e navegação local são processamento interno. Permanecem nos JSON, documentos e telas adequadas. O Fluxo não os converte em endpoints nem inclui cartões inventados. Uma consulta real à API de auditoria só é uma chamada HTTP quando ela de fato existir, mas abrir Ferramentas continua fora da interação apresentada no Fluxo conforme CHG-09.

Abertura inicial e ação local sem requisição mostram estado neutro **“Nenhuma chamada de API nesta interação”**, sem cards. Nova ação do simulador limpa a interação anterior; Ferramentas/inspeção/histórico preservam a interação em curso. Cada clique/submit recebe geração/interacao_id; todas as chamadas raiz daquele mesmo gesto pertencem ao contexto, mesmo que uma sequência de UI faça mais de um fetch. Reset confirmado limpa o contexto; dados da sessão antiga não reaparecem.

### 8.3 Eventos e animação

- Browser→API raiz: middleware captura início/fim reais. API→API: cliente HTTP captura envio/resposta/falha; middleware receptor reconhece o mesmo call_id confiável e não duplica a chamada. Uma falha de conexão pode ter tentativa sem execução do destinatário, identificada como tal e sem status HTTP inventado.
- Instrumentar transporte fora do código de regras e fora de transações longas. Registrar início antes de aguardar o filho e fim quando existir resposta/erro; os detalhes bancários continuam no próprio resultado/auditoria. Não reconstituir sequência retrospectiva a partir de ctx.finish ou de nomes dos nós.
- Polling retorna chamadas da interação, suas correlações e cursores; polling/saúde/bootstrap não entram no próprio grafo, evitando autorrecursão. Encerrar quando raízes e filhos terminarem; em interrupção, exibir trace incompleto sem fabricar conclusão. Consulta do histórico não reexecuta negócio.
- Uma consulta técnica usada como dependência real da operação, por exemplo obter regras versionadas, pode aparecer como chamada filha mesmo sem evidência regulatória própria. Excluir tráfego de fundo/inspeção pelo seu contexto causal, não por uma lista que oculte indiscriminadamente endpoints de leitura.
- Preservar intervalo visual de120ms, primeiro card imediato, movimento reduzido sem atraso e cancelamento de timers/respostas obsoletas. O atraso é só visual; não atrasar execução HTTP. Mostrar uma filha depois de seu pai; atualização do status final da raiz não a move para depois dos filhos.
- Repetições e paralelismo usam call_id/pai, nunca path como chave de deduplicação. Atualização/replay/cancelamento mantêm dados selecionáveis para Request/Response/documentação no Raio-X. Uma seleção de inspeção não altera o grafo.
- Eventos antigos sem os novos identificadores continuam consultáveis, identificados como formato anterior; não inventar pais nem chamadas para reconstruir um histórico que não os registrou.
- Cancelar a apresentação de uma interação não desfaz um commit financeiro já confirmado. Se a entrega HTTP for interrompida, consultar/recuperar o recibo com a mesma chave conforme a seção7, sem iniciar concessão duplicada.

## 9. BDD — cenários executáveis após aprovação

1. **CHG12-CA-01 / CA-46 — TCP real.** Dado Uvicorn em porta livre; Quando simular; Então servidor recebe requisições HTTP distintas em Consentimentos, conta, Painel e Motor, com serialização/validação reais; impedir ASGITransport/chamada direta de serviço nessa cadeia.
2. **CHG12-CA-02 / CA-47 — Propriedade completa.** Dadas as27 tabelas; Quando validar manifesto/imports/SQL; Então cada tabela tem exatamente um dono, todas estão cobertas e empréstimos não tem repository/SQL; um JOIN/import cruzado de fixture negativa deve falhar na verificação arquitetural.
3. **CHG12-CA-03 / CA-50 — Código legível.** Dada a nova árvore; Quando localizar um endpoint e seus clientes; Então router/serviço/DTO/repository proprietário estão identificáveis, não existe Core transversal e comentários explicam autorização, HTTP e commit sem duplicar regras.
4. **CHG12-CA-04 / CA-48 — Ordem causal.** Dadas respostas artificialmente lentas; Quando iniciar simulação; Então raiz aparece Em andamento antes dos filhos, cada chamada tem um card/pai e o200 só aparece depois da resposta; fim da raiz não muda a ordem de início.
5. **CHG12-CA-05 / CA-48 — Sem cards de processamento.** Dada a conta devedora; Quando simular com consentimento válido; Então200/NEGADO com motivo e Fluxo apenas HTTP, sem Auditoria/Nó1/Nó2/Bronze/Silver/Gold; Request/Response e evidência preservam esses detalhes reais.
6. **CHG12-CA-06 / CA-48 — Cache.** Dado painel válido em cache; Quando simular; Então a chamada à API Painel aparece, mas fontes/extrações não executadas não aparecem; nenhum card automático é inferido pela Gold existente.
7. **CHG12-CA-07 / CA-48/49 — Autorização.** Dada ausência/revogação de autorização obrigatória; Quando pedir simulação/oferta/Pix; Então chamar a API necessária de consentimentos, interromper antes das dependências proibidas e responder com os códigos públicos previstos, sem acesso a fontes por repository cruzado.
8. **CHG12-CA-08 / CA-49 — Decisões preservadas.** Dadas sete modalidades e três perfis, MODERADA, SEM_FIT, carência e limites exatos; Quando avaliar; Então cálculos/alertas/vedações e200/403/422 permanecem conforme CHG-11 e nenhuma taxa/flag vem do browser.
9. **CHG12-CA-09 / CA-49 — Contrato atômico.** Dada simulação segura e decisão atual; Quando efetivar; Então contrato/parcelas/consumo/saldo/evidência/recibo são confirmados juntos; falha de evidência reverte todos; repetir a mesma chave não duplica concessão.
10. **CHG12-CA-10 / CA-49 — Pix atômico.** Dado destinatário confirmado e crédito/saldo elegível; Quando efetivar Pix; Então pagamento, saldo e eventual contrato/parcelas/consumo são atômicos; simulação de outra consulta, saldo insuficiente ou decisão negada não movimentam dinheiro fictício.
11. **CHG12-CA-11 / CA-46/49 — Sem deadlock.** Dadas duas operações concorrentes e filhos HTTP da primeira; Quando executar; Então filhos progridem, a segunda raiz revalida depois da primeira e não usa a mesma margem; não há transação SQLite aberta durante espera HTTP.
12. **CHG12-CA-12 / CA-49 — Sicoob.** Dada Mariana saudável; Quando contratar no Sicoob e voltar; Então registrar via proprietário financeiro, refletir a dívida uma vez em OF/SCR, negar novos créditos e exibir somente a cadeia HTTP que ocorreu; origem Sicoob não pode ser forjada na contratação Banestes.
13. **CHG12-CA-13 / CA-46/48 — Falha de dependência.** Dado timeout/conexão recusada ou fonte503; Quando chamar; Então consumidor responde503, trace distingue HTTP recebido de erro sem resposta, não aprova nem publica dados incompletos e orçamento finito encerra a interação.
14. **CHG12-CA-14 / CA-49 — Resposta perdida.** Dado commit financeiro concluído e perda de resposta ao coordenador; Quando repetir a mesma chave; Então recuperar o201 persistido sem duplicar efeitos; erro de entrega não sobrescreve recibo nem declara rollback fictício.
15. **CHG12-CA-15 / CA-48 — Identidade de chamadas.** Dadas chamadas repetidas ao mesmo path e duas raízes do mesmo gesto; Quando rastrear; Então call_ids distintos/pais corretos e mesmo interacao_id, sem fundir requests nem misturar outra conta/sessão/interação.
16. **CHG12-CA-16 / CA-48 — Contexto da interface.** Dadas Ferramentas, histórico, modal JSON, Escape, nova ação local, ação HTTP e reset; Quando interagir; Então inspeções preservam o grafo, ação local sem HTTP fica neutra, ação HTTP tem somente suas chamadas e eventos/timers atrasados não reabrem contexto antigo; movimento reduzido e120ms preservados.
17. **CHG12-CA-17 / CA-46/49 — Contexto interno.** Dado browser que falsifica chamador/pai/token/destino; Quando tentar endpoint interno ou alterar o destino do cliente; Então rejeitar a elevação/rota não permitida e não consultar host externo; não expor segredos no JSON/trace/auditoria. Ciclo por operação é encerrado sem recursão infinita.
18. **CHG12-CA-18 / CA-50 — Contratos.** Dado OpenAPI3.0.3; Quando validar endpoints/DTOs/examples e respostas reais; Então contratos novos são tipados e os existentes mantêm caminhos/semântica financeira; novos campos de transporte e diferenças de snapshot são explícitos e não simulam respostas inexistentes.
19. **CHG12-CA-19 / CA-49/50 — Banco existente.** Dado SQLite anterior com contratos/evidências/replays; Quando reabrir e executar; Então DDL/dados/hashes anteriores permanecem, ownership não renomeia tabelas, replay é identificado e não reapresenta filhos antigos como novos.
20. **CHG12-CA-20 / CA-50 — Local e Colab.** Dado servidor local e notebook limpo em porta8000; Quando iniciar/encerrar e navegar sob prefixo Colab; Então uma instância/porta/banco basta, chamadas internas usam loopback configurado e cliente fecha corretamente; recursos inline/no-store, tamanhos CHG-10 e jornadas completas preservados. Diferenciar teste local/proxy simulado de uma execução real no Colab/Drive.

## 10. Execução ordenada e rastreabilidade

- [x] **T-106** — Inspecionar arquitetura/DDL/trace atuais, registrar CHG-12 e sincronizar documentos-base; somente documentação. RF-46…50.
- [x] **T-107** — Obter aprovação explícita deste plano antes de código/testes/notebook. Depende de T-106.
- [x] **T-108** — Fixar referências de contratos/DDL/dados/layout/jornadas; detalhar DTOs/receipts e instrumentos de falha de TCP/commit. Depende de T-107. CA-46…50.
- [x] **T-109** — Organizar módulos/owners/repositories e remover Core/imports/SQL cruzados, mantendo seeds e dados existentes. Depende de T-108. RF-47/50; RNF-19.
- [x] **T-110** — Implementar ciclo de vida do cliente TCP local, configuração de porta, contexto interno, orçamento e tratamento de falha; testes com Uvicorn real. Depende de T-109. RF-46; RNF-20/22.
- [x] **T-111** — Extrair APIs de Consentimentos e contexto/consultas de Operações Bancárias; preservar fachadas públicas e classificação técnica. Depende de T-110. RF-46/47/49.
- [x] **T-112** — Painel/fontes/Medallion por clientes HTTP, dedupe/cache/linhagem e composição de DTOs sem JOIN cruzado. Depende de T-111. RF-46/47/49.
- [x] **T-113** — API Motor/cotação e coordenação HTTP de simular/ofertas/formas Pix; preservar decisões CHG-11 e comentários explicativos. Depende de T-112. RF-46/49/50.
- [x] **T-114** — Efetivação financeira única, vínculo de exclusão raiz/filhos, recibo/idempotência/evidência e recuperação de resposta perdida; integrar contratação/Pix/Sicoob. Depende de T-111/T-113. RF-49; RNF-20.
- [x] **T-115** — Instrumentar transporte com call_id/pai/interação, sem duplicar cliente/middleware; expor consulta de chamadas e replay/falhas legados. Depende de T-110/T-114. RF-48; RNF-21.
- [x] **T-116** — Projetar Fluxo somente de HTTP real, hierarquia/ordem/estado, neutralidade sem HTTP, Raio-X por chamada,120ms/movimento reduzido e isolamento de Ferramentas. Depende de T-115. RF-48/50.
- [x] **T-117** — Sincronizar DTOs/OpenAPI/exemplos/guia e notebook/configuração de porta única, shutdown e funcionamento local/proxy. Depende de T-114/T-116. RF-50; RNF-22.
- [x] **T-118** — Executar20 BDD e regressão integral HTTP TCP/domínio/navegador, arquitetura/owners, contratos, banco/replay existente, concorrência/rollback/falhas e capturas; substituir apenas expectativas revogadas. Depende de T-117. CA-46…50.
- [x] **T-119** — Registrar resultados reais e limites, privacidade/Constituição/Colab e entrega local; não declarar testes/aceites de áreas não executados. Depende de T-118.

| Requisito | BDD principais | Tarefas |
| --- | --- | --- |
| RF-46 / CA-46 | CHG12-CA-01/11/13/17 | T-110…T-115/T-118 |
| RF-47 / CA-47 | CHG12-CA-02/03/19 | T-109/T-111/T-112/T-118 |
| RF-48 / CA-48 | CHG12-CA-04…07/13/15/16 | T-115/T-116/T-118 |
| RF-49 / CA-49 | CHG12-CA-07…14/17/19 | T-111…T-115/T-118 |
| RF-50 / CA-50 | CHG12-CA-03/18/19/20 | T-109/T-117/T-118/T-119 |
| RNF-19/20/21/22 | CHG12-CA-01/02/11/13…20 | T-109…T-119 |

Pré-condição de saída: nenhum bypass direto de domínio, chamada HTTP fictícia, perda de atomicidade ou código de decisão trocado por sucesso de transporte. Gates de evidência das áreas continuam independentes. Implementação autorizada pelo usuário; commits e publicação permanecem fora desta entrega local.


## 11. Entrega e validação efetiva

Implementado localmente: módulos proprietários, clientes TCP reais, contratos de coordenação, confirmação financeira atômica/recibo durável, trace HTTP causal e UI restrita às chamadas observadas. Nenhuma mudança de DDL ou Constituição. Guias refletem os caminhos atuais; schemas públicos anteriores permanecem como reexports.

Leituras auxiliares concretizadas: GET `/api/v1/operacoes/simulacoes/{simulacao_id}/contexto`, GET `/api/v1/operacoes/contratos/{contrato_id}/parcelas` e GET `/external/fontes/v1/contas/{conta_id}/historico?fonte=CORE_BANESTES`. São coordenação/consulta, sem novas ações financeiras. Cursor por interação é incremental; finalização da correlação não depende da página retornada. Vínculo Pix consulta evidência por sessão/conta/correlação/ação/simulação, não somente correlação.

143 testes distintos aprovados: execução completa143/143, seguida de29 rechecagens finais. P95 local em30 simulações:389,1ms navegador/342ms backend, zero erros JS. [Relatório completo](../../validation/chg12.md). Colab/Drive reais e evidências das áreas não foram declarados validados. Entrega local sem commit/push. CHG-13 é proposta posterior, ainda sem implementação.
