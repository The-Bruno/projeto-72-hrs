# Plano técnico, visual e de dados

Incremento **aprovado explicitamente em 24/12/2026**: [CHG-04](changes/CHG-04-ordem-paineis-layout-v2.md), composição Simulador → Fluxo → Raio-X da API. Após aprovação, o plano incremental da seção 13 substitui a ordem/posições de colunas definidas no CHG-03; tema, capacidades e jornadas permanecem vigentes.

Incremento visual **aprovado explicitamente em 24/12/2026**: [CHG-03](changes/CHG-03-redesign-novo-layout.md). O plano da seção 12 substitui a composição externa da seção 3 após aprovação; demais jornadas e contratos permanecem vigentes.

Incremento **aprovado explicitamente em 24/12/2026**: [CHG-02](changes/CHG-02-documentacao-endpoint-json-ampliado.md), com documentação contextual no Raio-X e modais para JSON integral. Plano incremental na seção 11; nenhuma mudança de DDL ou Constituição.

Incremento aprovado em 24/12/2026: [CHG-01](changes/CHG-01-fluxo-em-todas-interacoes.md), aprovado explicitamente pelo usuário. Alteração somente no frontend: fluxo inicialmente visível, passos locais em memória, trace real em chamadas e reabertura na próxima interação após ocultação manual. Sem migração SQLite ou alteração da Constituição.

Versão 1.0 · Plano aprovado em 24/12/2026; implementação e validação técnica local/Colab efêmero realizadas; Drive real e aceites de áreas pendentes. Resultados efetivos em `validation/README.md`.

## 1. Arquitetura no Google Colab

Uma aplicação FastAPI serve HTML e APIs na porta 8000. Uvicorn roda em `threading.Thread` do notebook, com verificação de saúde antes da abertura. O frontend é Vanilla ES6+, Chart.js e SVG para fluxograma. SQLite é o único armazenamento operacional. Open Finance, SCR e Sicoob são provedores locais simulados, não integrações de produção.

```mermaid
flowchart LR
  U[Smartphone Android / apresentador] --> F[FastAPI /api/v1]
  F --> G[Governança e consentimentos]
  G --> P[Capacidade Painel de Dívidas]
  P --> C[Core Banestes]
  P --> O[/external/open-finance/v1]
  P --> S[/external/scr/v1]
  B[App Sicoob] --> E[/external/banco-externo/v1]
  E --> O
  E --> S
  C --> BR[Bronze bruto]
  O --> BR
  S --> BR
  BR --> SI[Silver normalização e dedupe]
  SI --> GO[Gold / Camada Semântica]
  GO --> A[App PF]
  GO --> M[Motor: governança / vulnerabilidade / fit]
  GO --> CRM[CRM 602]
  M --> PR[Pro-forma Antes e Depois]
  PR --> CT[Contrato / parcelas ou recusa]
  F --> AU[SQLite audit_evidencias: 5 anos]
  E --> AU
  F --> TR[Eventos de trace / Raio-X / fluxograma]
```

Organização da implementação:

| Caminho | Responsabilidade |
| --- | --- |
| `app/main.py` | Fábrica FastAPI, rotas internas/externas, handlers uniformes de erro. |
| `app/models.py` | DTOs Pydantic de request, response, enums e envelope. |
| `app/core.py`, `app/domain.py` | Casos de uso, contexto de canal, erros e transações. |
| `app/capabilities/painel_dividas/` | Bronze, ETL Silver, Gold, catálogo e leitura multi-consumidor. |
| `app/engine/` | Regras SQLite versionadas, fit e avaliação pro-forma Decimal. |
| `app/capabilities/painel_dividas/pipeline.py` (`source`/`normalize`) | Adaptação Core/OF/SCR; Sicoob publica nas fontes pelas rotas de `app/main.py`. |
| `app/storage/`, `app/audit.py` | Migração/seed, repositórios, unidade transacional e evidência. |
| `app/static/` | HTML/CSS/JS/Chart.js local e somente os cinco ativos autorizados. |
| `colab/simulador_banestes.ipynb` | Quatro células principais e duas opcionais. |
| `tests/test_acceptance_sdd.py` | Todos os CA-01…CA-28; auxiliares de contrato e checagens visuais. |

Dependências a fixar e comprovar após aprovação: FastAPI, Pydantic, Uvicorn, httpx, pytest e validador OpenAPI; Playwright/Chromium no ambiente de testes de interface. O notebook padrão não depende de instalar navegador; a célula opcional de testes instala os componentes de navegação quando necessário. Chart.js terá distribuição local com licença preservada. A saída OpenAPI deve ser efetivamente 3.0.3: não basta mudar o campo `openapi`; schemas gerados devem ser compatíveis com o dialeto 3.0 (nullable, unions, exemplos e referências validados). A versão de dependências será selecionada por compatibilidade comprovada, pois versões recentes podem gerar 3.1 por padrão.

## 2. Ciclo de chamada e execução em tempo real

1. UI gera correlation UUID, envia cabeçalhos de sessão/conta e registra horário monotônico local. Navegação sem acesso a dados não fabrica chamada.
2. Rotas validam DTOs, sessão, conta e contexto; nó de governança evita consultas externas não autorizadas.
3. Capacidade chama rotas OF/SCR por cliente HTTP ASGI local (httpx/ASGITransport), preservando semântica request/status/response/tempo. Adaptadores Core leem fonte interna. As respostas reais dos simuladores abastecem trace e Bronze; não reconstituir payloads na UI.
4. Eventos `INICIADO`/`CONCLUIDO`/`FALHOU` são gravados por etapa, com sequência por correlação. UI consulta eventos a cada 250ms enquanto houver ação pendente, com cursor e encerramento após resposta final. Não há dependência de WebSocket através do proxy Colab. Tempos exibidos são medidos, sem latência artificial.
5. Normalizar Silver, validar completude e calcular Gold. Motor e pro-forma leem a mesma versão semântica. Evidência final e mutação de negócio são atômicas.
6. Retorno inclui trace resumido e IDs de eventos; histórico permite selecionar chamada externa individual. Pipeline pode terminar rapidamente; os eventos persistidos preservam a sequência observada sem fingir tráfego futuro.

Proposta para “tempo real”: refresh após retorno de uma ação externa e ao retomar Banestes; se a conta estiver ativa no painel, consulta leve de revisão a cada 1s e reconsolidação quando mudar. Sem consentimento, exibir necessidade de autorização, sem consulta OF/SCR. Indicador `atualizado_em` e revisão de dados sempre visíveis.

## 3. Plano visual derivado das imagens

**Precedência visual proposta pelo CHG-03:** a referência `material-apoio/novo-layout.png` passa a orientar cabeçalho, grade, cards, tipografia e fluxo da página após aprovação explícita. A descrição de quadro macOS/seta abaixo documenta a base anterior, não a meta do redesign. O conteúdo interno do smartphone continua sujeito às jornadas Banestes/Android aprovadas.

O mockup inspecionado tem quadro único, margem externa ampla, painel do celular próximo de 40% e Raio-X próximo de 60%, seta curva tracejada, dois cards JSON empilhados e três cards de stack. A referência usa dispositivo iOS e conteúdo genérico; a especificação atual exige Android/Banestes.

| Elemento | Especificação de implementação/verificação |
| --- | --- |
| Janela | Fundo `#f1f5f9`, branco elevado, borda cinza fina, raio 14px, sombra suave, barra cinza clara com três pontos. Largura alvo até 1600px, margem ≥24px em desktop. |
| Cabeçalho | Título exato `Simulador de App e Raio-X da API`, pill `Banestes App • BCB 601, 602 e 603`, menu `⋮ Ferramentas` alinhado à direita. |
| Grade | Fluxograma oculto: aproximadamente 40/60. Visível: telefone 320–400px, Raio-X flexível mínimo 420px, fluxograma 240–300px; cabeçalho único. Em larguras insuficientes, reorganizar painéis verticalmente dentro do mesmo quadro. |
| Telefone | Corpo escuro com cantos arredondados, viewport de projeto 328×700px ajustável mantendo proporção; não reduzir fonte para caber JSON. Painel externo cinza-azulado. Punch-hole circular discreto central. |
| Android | Status e navegação sobrepostos e transparentes; safe areas em conteúdo rolável. ◁ volta na pilha (login → desktop), ▢ abre desktop, ||| alterna apps. Cor de texto muda conforme fundo. |
| Seta | SVG curva tracejada entre borda do celular e endpoint; recalcular âncoras em resize/abertura de fluxograma. Não atravessar controles; em grade vertical adaptar ou ocultar em favor do trace textual acessível. |
| Raio-X | Ícone sliders SVG, badge API INTERNA/API EXTERNA com provedor; endpoint método/caminho/status/ms; cabeçalhos claros Request/Response, corpo `#242f3f`, monoespaçada 12–14px, scroll próprio, destaque de chaves/strings/números/booleanos escapados. |
| Rastro | Três cards: `SQLite Auditoria 5a`, `Motor / Data Lake`, `APIs Externas`; status/IDs reais e histórico recolhível da sessão. |
| Fluxograma | Blocos quadrados/arredondamento discreto, conectores direcionais, estados com texto + ícone ✅/⚠️/❌ e NAO_AVALIADO/NAO_APLICAVEL; correlação compartilhada com Raio-X. Abre automaticamente no próximo evento externo mesmo após ocultação manual anterior. |
| Responsividade | Referência principal 1440×900, também 1920×1080; 1280×720 admite rolagem, 390px empilha. Nenhuma sobreposição do FAB/navegação ou dos controles externos. |

### Telas e transições

| Tela | Fundo/topo e conteúdo | Destino |
| --- | --- | --- |
| Login inicial | Fundo menina em cover, logo oficial branco ~52px de altura respeitando proporção, menu superior ilustrativo; card flutuante branco, avatar verde/iniciais sintéticas, saudação/máscara, divisória e Entrar acima de Trocar com mesmo estilo; rodapé Alterar conta/Pix/BToken. | Entrar → preferências se ausentes, senão Home. Trocar/Alterar conta → seletor no app. Pix exige sessão demonstrativa; BToken mostra aviso ilustrativo. |
| Seletor | Dentro Banestes; três contas/perfis fictícios, sem dados reais. | Seleciona conta e retorna login. |
| Desktop | `fundo-desktop.jpg` em cover; somente relógio/data e ícones oficiais Banestes/Sicoob com seus nomes. | Abre app respectivo; sem seletor, subtítulo ou instruções. |
| Preferências / confirmação | Topo branco, seta azul, sete checkboxes e Pix separado ao final; nenhum pré-marcado. Confirmação ensina o caminho do menu. | Salvar → confirmação → Home. |
| Home | Único topo pós-login azul `#0052e0`; avatar/sino/sair, card saldo sobreposto com olho, atalhos Pix/Transferir/Pagar/Recarga, Painel destacado, favoritos sintéticos e FAB Menu. | Jornadas reais de escopo ou aviso ilustrativo. |
| Menu | Topo branco, seta azul, avatar/busca, divisores e Novidades com Novo; Conta Global Banestes, Painel de Dívidas (Res.601), Preferências de Ofertas (602/603). | Painel/Preferências/Empréstimos; demais ilustrativos. |
| Empréstimos | Acordeão no Menu; Todas as opções, Antecipação de crédito, Consignado, Empréstimo CLT, Crédito imobiliário, Crédito pessoal, Financiamento de Veículos/Bens, Saque FGTS. | Operações de Crédito. |
| Pix | Topo branco; chave/valor → recebedor → confirmação → formas → simulação se crédito → resultado. | Respeita autorização e risco no backend. |
| Consentimento OF | Topo branco; propósito, fontes OF/SCR simuladas, escopo e escolha aceitar/recusar; revogação acessível pelo próprio Painel. | Pipeline ou retorno sem consolidação externa. |
| Painel de Dívidas | Topo branco; seis métricas/resumo, linha mensal 6 meses, projeção diferenciada, composição por instituição, contratos e data de atualização. | Detalhe de parcelas e orientação de risco. |
| Crédito / parcelas | Topo branco; modalidade, valor/prazo, taxa/custos, Antes/Depois, margem segura; contratar ou recusa com ação educativa. | Contrato → cronograma. |
| Sicoob | Logo oficial, paleta teal/verde derivada do ícone (`#003641`, `#00ae9d`, `#c9d200` aproximados); conta atual, campo valor/prazo e botão contratar; badge simulado. | Resultado externo; sem outros produtos ou navegação bancária adicional. |

Sair limpa estado de navegação autenticada fictícia, não consentimentos persistidos. Multitarefa preserva sessão de tela; trocar conta invalida operações/formulários pendentes e não mistura cache de outra conta. Notificações novas surgem no sino e toast discreto, sem encobrir navegação. Campos e botões têm labels, foco, erro junto ao campo e estados carregando/desabilitado.

## 4. Modelo financeiro e motor

Dinheiro em SQLite usa inteiros de centavos; API usa números JSON com no máximo duas casas via DTO Decimal. Taxas são strings decimais no banco e Decimal no cálculo. Percentuais só são arredondados para exibição; decisões usam comparação cruzada de inteiros (`100 × parcela` contra `35 × renda`, por exemplo).

Proposta de catálogo sintético (taxas mensais educativas, não preços reais Banestes):

| Produto | Taxa a.m. | Prazos demo | Elegibilidade sintética | Permitido MODERADA |
| --- | ---: | --- | --- | --- |
| CONSIGNADO | 1,20% | 6–60 meses | vínculo consignável | Sim |
| EMPRESTIMO_CLT | 1,80% | 6–48 | vínculo CLT | Não |
| CREDITO_PESSOAL | 3,00% | 3–36 | cadastro PF | Não |
| ANTECIPACAO_CREDITO | 1,50% | 1–12 | recebível sintético | Não |
| CREDITO_IMOBILIARIO | 0,80% | 12–120 | garantia imobiliária fictícia | Não |
| FINANCIAMENTO_VEICULOS_BENS | 1,40% | 6–60 | bem fictício | Não |
| SAQUE_FGTS | 1,00% | 1–12 | elegibilidade FGTS sintética | Sim |

Valor mínimo R$100 e máximo demonstrativo R$1.000.000, sempre sujeito à pro-forma; limite técnico não é limite de crédito aprovado. Plano mensal padronizado é simplificação explícita para antecipação/FGTS; não reproduz cronogramas reais desses produtos. Sem IOF, seguros ou tarifas: informar exclusão e chamar `custo_total_simulado`, sem rotular como CET regulatório completo.

Parcela fixa Price: `P × i / (1 − (1+i)^(-n))`; se taxa zero, `P/n`. Calcular com Decimal, arredondar parcelas a centavos HALF_UP e ajustar última para eliminar resíduo, reconciliando juros/amortização/saldo. Para pro-forma usar a maior parcela do cronograma, inclusive ajuste final, e comparar contra margem truncada para centavos. Primeiro vencimento em um mês calendário; limitar dia ao último dia do mês. Fixtures Sicoob usam taxa zero e 12×R$2.000 para cenário determinístico, sem aplicar política Banestes.

Oferta ativa sem valor não simula capacidade de um contrato inexistente: árvore verifica opt-in, vulnerabilidade e fit e retorna `prospectiva.aplicavel=false`. Oferta com proposta de valor/prazo deve também passar pro-forma. UI não apresenta notificação sem valor como crédito pré-aprovado. Pix CREDITO usa produto CREDITO_PESSOAL e o mesmo simulador.

Regras iniciais em versão `POL-DEMO-1`: limite saudável 30; alerta/vulnerável 35; mínimo 60000 centavos; atraso 30 dias; proibir dinheiro novo vulnerável=true; allowlist MODERADA Consignado/FGTS; carência Pix referência 24h/demo 0h; validade simulação 600s. Fit `FIT-DEMO-1`: sete produtos elegíveis ALTO_FIT nos três perfis, exceto Pedro/Pessoal MEDIO_FIT; ausência de garantia/vínculo requerido sobrepõe SEM_FIT. Configuração SQLite pode evoluir em nova versão por procedimento de manutenção; não há ferramenta pública de edição de política nesta entrega.

Seeds de carteira: dois contratos por conta, um Banestes e um Sicoob, nos valores de saldo/parcela da Spec §2, todos no produto CREDITO_PESSOAL `PROD-1`. Por serem contratos históricos de origem, têm taxa sintética contratada 0%, sem recalcular pela taxa de oferta atual de 3%. Principal inicial = saldo inicial; cronograma restante = parcelas mensais até quitar, última com o saldo remanescente, prazo = teto(saldo/parcela). Custo total restante = saldo. `contrato_origem_id` é `INT-<conta_id>-001` ou `EXT-<conta_id>-001`; UUID interno é novo por sessão. Atraso SCR externo de Carlos=45d, demais=0d. Dados datados de seed são fictícios e identificados como tal. Campos de amortização/juros das parcelas históricas obedecem saldo e taxa zero; novas operações seguem taxa de produto vigente e Price.

Invariantes adicionais de seed: Carlos tem renda livre 2.200, margem segura 0 e exposição externa 62,5%; Mariana tem renda livre 5.400, margem segura 1.500 e exposição externa 33,333…%; Pedro tem renda livre 7.680, margem segura 2.480 e exposição externa 33,333…%. Essas verificações complementam os índices 45/10/4% sem usar valores arredondados para decidir.

`margem_segura_disponivel_brl` Gold e `parcela_maxima_segura` pro-forma usam a mesma fórmula. Índice não implica sozinho aprovação: atraso, residual, fit e disponibilidade de fontes também contam. No modo MODERADA, produto permitido ainda precisa respeitar 35% e mínimo existencial. Sem dados suficientes, decisão = NAO_CONCLUIDA, HTTP 503; falta de autorização é 403, não fonte “vazia”.

## 5. Medallion, linhagem e catálogo semântico

### Bronze

Cada execução captura um payload por fonte `CORE_BANESTES`, `OPEN_FINANCE`, `SCR_BACEN`, com conta/sessão/revisão/data de coleta/hash/correlação. Bruto preservado como JSON, inclusive contratos duplicados e histórico sintético. Contratos internos e externos são ledgers de origem dos simuladores, não a própria Silver. Não consultar suas tabelas diretamente para contornar integração na capacidade.

### Silver

Chave canônica `instituicao_id + ':' + contrato_origem_id`, normalizada pelo adapter e contextualizada por conta/sessão. A mesma identidade é fornecida pelos mocks OF/SCR; nenhuma deduplicação por nome, valor aproximado ou CPF. Por competência e execução, preferir Core para instituição Banestes e OF para instituição externa; SCR complementa e fornece maior atraso observado. Entre registros da mesma fonte, preferir `atualizado_em` mais recente. Divergência de valor fica registrada em qualidade com fonte escolhida e motivos; não somar cópias nem apagar Bronze. Contrato sem identidade é rejeitado em quarentena lógica de qualidade, impedindo publicação completa quando houver impacto no total.

Silver tem uma linha por contrato/competência/execução, valores em centavos, atraso máximo, fonte vencedora e referências a todas as linhas Bronze. Snapshot corrente é a competência do relógio de negócio; histórico mantém seis competências reais de demonstração (sintéticas), não repetição do saldo atual rotulada como histórico real.

### Gold

Uma linha publicada por execução completa e conta com revisão de fonte e versão de política; consultas reutilizam mesma execução se revisão/consentimento/regras não mudarem. Ao revogar consentimento ou mudar dívida, invalidar leitura atual; nova publicação só depois de pipeline completo. Gold guarda centavos e razões; nomes canônicos em BRL são apresentados pelo mapper e catálogo. Colunas com sufixo `_centavos` correspondem às métricas `_brl`; não realizar conversão duplicada na UI.

| Métrica canônica | Fórmula/semântica | Unidade / origem |
| --- | --- | --- |
| `divida_total_consolidada_brl` | Soma saldos devedores correntes únicos, sem duplicar OF/SCR. | BRL; Silver corrente. |
| `parcela_mensal_consolidada_brl` | Soma compromissos mensais correntes únicos. | BRL/mês; Silver corrente. |
| `indice_comprometimento_renda_pct` | 100 × parcelas / renda mensal; renda inválida impede publicação completa. | %; Silver + renda Core. |
| `exposicao_externa_pct` | 100 × saldo devedor fora do Banestes / dívida total; dívida zero →0. | % do saldo, não % das parcelas. |
| `margem_segura_disponivel_brl` | max(0,min(35% renda − parcelas, renda − parcelas −600)), truncada em centavos. | BRL/mês; política versionada. |
| `flag_vulnerabilidade_semantica` | ALTA se índice>35 ou residual<600 ou atraso>30; MODERADA se índice>30; senão BAIXA. | Enum; Gold + versão regras. |

Catálogo contém descrição, fórmula, unidade, granularidade conta/sessão/execução/competência, proprietário `SQUAD_DADOS`, fontes, versão `SEM-1`, política de nulidade, dedupe e frequência sob demanda. Renda livre e maior atraso são campos auxiliares usados pelo motor. App, CRM e Risco não recalculam fórmulas.

Histórico mensal: adapters fornecem seis snapshots por contrato a partir de seeds declarados; último mês reconcilia com corrente. Para saldos históricos usar fatores sintéticos `[1,25;1,20;1,15;1,10;1,05;1,00]` sobre saldo inicial, com parcelas históricas iguais às iniciais. Identificar “Histórico fictício”. Novas contratações afetam somente competência atual/futura, sem reescrever passado. Projeção futura usa cronogramas restantes e é identificada como projeção, inclusive linha Antes/Depois na simulação; empréstimos novos não retroagem em competências anteriores.

## 6. DDL completo proposto — SQLite

Este bloco é a definição de schema para implementação posterior. SQLite deve oferecer JSON1 e foreign keys; verificar no notebook. Dinheiro ≥0, timestamps UTC ISO-8601, UUIDs validados na camada tipada. Escopos compostos impedem misturar dados de conta/sessão. Auditoria deliberadamente não depende de linhas mutáveis de domínio para manter evidências históricas. Triggers protegem append-only das evidências; não substituem controle de acesso ao arquivo.

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;

CREATE TABLE schema_migrations (
  versao INTEGER PRIMARY KEY,
  aplicada_em TEXT NOT NULL,
  checksum_sha256 TEXT NOT NULL CHECK(length(checksum_sha256)=64)
);

CREATE TABLE demo_sessoes (
  sessao_id TEXT PRIMARY KEY,
  criada_em TEXT NOT NULL,
  encerrada_em TEXT,
  ativa INTEGER NOT NULL CHECK(ativa IN (0,1)),
  modo TEXT NOT NULL CHECK(modo IN ('DEMONSTRACAO','REFERENCIA')),
  seed_versao TEXT NOT NULL,
  revisao_dados INTEGER NOT NULL DEFAULT 1 CHECK(revisao_dados>0)
);
CREATE UNIQUE INDEX ux_sessao_ativa ON demo_sessoes(ativa) WHERE ativa=1;

CREATE TABLE instituicoes (
  instituicao_id TEXT PRIMARY KEY,
  nome TEXT NOT NULL,
  interna INTEGER NOT NULL CHECK(interna IN (0,1))
);

CREATE TABLE contas (
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  conta_id TEXT NOT NULL CHECK(conta_id IN ('ACC-01','ACC-02','ACC-03')),
  nome_ficticio TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK(perfil IN ('DEVEDOR','BOM_PAGADOR','POUPADOR')),
  agencia_ficticia TEXT NOT NULL,
  numero_ficticio TEXT NOT NULL,
  renda_mensal_centavos INTEGER NOT NULL CHECK(renda_mensal_centavos>0),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  reserva_centavos INTEGER NOT NULL CHECK(reserva_centavos>=0),
  elegibilidades_json TEXT NOT NULL CHECK(json_valid(elegibilidades_json)),
  PRIMARY KEY(sessao_id,conta_id),
  UNIQUE(sessao_id,numero_ficticio)
);

CREATE TABLE produtos_credito (
  produto_id TEXT NOT NULL CHECK(produto_id IN
    ('CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO',
     'CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS')),
  versao TEXT NOT NULL,
  nome TEXT NOT NULL,
  taxa_mensal_decimal TEXT NOT NULL CHECK(CAST(taxa_mensal_decimal AS REAL)>=0),
  prazo_min INTEGER NOT NULL CHECK(prazo_min>0),
  prazo_max INTEGER NOT NULL CHECK(prazo_max>=prazo_min),
  valor_min_centavos INTEGER NOT NULL CHECK(valor_min_centavos>0),
  valor_max_centavos INTEGER NOT NULL CHECK(valor_max_centavos>=valor_min_centavos),
  requisito_elegibilidade TEXT NOT NULL,
  permite_moderada INTEGER NOT NULL CHECK(permite_moderada IN (0,1)),
  finalidade TEXT NOT NULL CHECK(finalidade='DINHEIRO_NOVO'),
  PRIMARY KEY(produto_id,versao)
);

CREATE TABLE regras_motor_decisao (
  versao TEXT NOT NULL,
  chave TEXT NOT NULL,
  valor_json TEXT NOT NULL CHECK(json_valid(valor_json)),
  unidade TEXT NOT NULL,
  origem_politica TEXT NOT NULL,
  vigente_desde TEXT NOT NULL,
  PRIMARY KEY(versao,chave)
);

CREATE TABLE matriz_fit_produto (
  fit_versao TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK(perfil IN ('DEVEDOR','BOM_PAGADOR','POUPADOR')),
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  fit TEXT NOT NULL CHECK(fit IN ('ALTO_FIT','MEDIO_FIT','SEM_FIT')),
  motivo TEXT NOT NULL,
  PRIMARY KEY(fit_versao,perfil,produto_id,produto_versao),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE consentimentos_ofertas (
  consentimento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  versao INTEGER NOT NULL CHECK(versao>0),
  pix_autorizado INTEGER NOT NULL CHECK(pix_autorizado IN (0,1)),
  pix_habilitado_em TEXT,
  pix_eficaz_em TEXT,
  carencia_efetiva_horas INTEGER NOT NULL CHECK(carencia_efetiva_horas>=0),
  texto_versao TEXT NOT NULL,
  criado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,versao),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE consentimentos_ofertas_itens (
  consentimento_id TEXT NOT NULL REFERENCES consentimentos_ofertas(consentimento_id),
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  autorizado INTEGER NOT NULL CHECK(autorizado IN (0,1)),
  PRIMARY KEY(consentimento_id,produto_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE consentimentos_open_finance (
  consentimento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  versao INTEGER NOT NULL CHECK(versao>0),
  status TEXT NOT NULL CHECK(status IN ('AUTORIZADO','RECUSADO','REVOGADO')),
  escopo_json TEXT NOT NULL CHECK(json_valid(escopo_json)),
  texto_versao TEXT NOT NULL,
  criado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,versao),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE contratos_credito (
  contrato_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  origem TEXT NOT NULL CHECK(origem IN ('CORE_BANESTES','BANCO_SICOOB')),
  principal_centavos INTEGER NOT NULL CHECK(principal_centavos>0),
  saldo_devedor_centavos INTEGER NOT NULL CHECK(saldo_devedor_centavos>=0),
  parcela_mensal_centavos INTEGER NOT NULL CHECK(parcela_mensal_centavos>=0),
  taxa_mensal_decimal TEXT NOT NULL,
  custo_total_centavos INTEGER NOT NULL CHECK(custo_total_centavos>=principal_centavos),
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses>0),
  atraso_dias_scr INTEGER NOT NULL DEFAULT 0 CHECK(atraso_dias_scr>=0),
  contratado_em TEXT NOT NULL,
  atualizado_em TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('ATIVO','QUITADO')),
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,instituicao_id,contrato_origem_id),
  UNIQUE(contrato_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE parcelas_credito (
  contrato_id TEXT NOT NULL REFERENCES contratos_credito(contrato_id),
  numero INTEGER NOT NULL CHECK(numero>0),
  vencimento TEXT NOT NULL,
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  amortizacao_centavos INTEGER NOT NULL CHECK(amortizacao_centavos>=0),
  juros_centavos INTEGER NOT NULL CHECK(juros_centavos>=0),
  saldo_apos_centavos INTEGER NOT NULL CHECK(saldo_apos_centavos>=0),
  status TEXT NOT NULL CHECK(status IN ('A_VENCER','PAGA','VENCIDA')),
  PRIMARY KEY(contrato_id,numero),
  CHECK(valor_centavos=amortizacao_centavos+juros_centavos)
);

CREATE TABLE snapshots_dividas_fonte (
  snapshot_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  fonte TEXT NOT NULL CHECK(fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  atraso_dias INTEGER NOT NULL CHECK(atraso_dias>=0),
  atualizado_em TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,fonte,instituicao_id,contrato_origem_id,competencia),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE pipeline_execucoes (
  execucao_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consumidor TEXT NOT NULL,
  consentimento_id TEXT NOT NULL REFERENCES consentimentos_open_finance(consentimento_id),
  revisao_dados INTEGER NOT NULL CHECK(revisao_dados>0),
  regras_versao TEXT NOT NULL,
  semantica_versao TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  iniciada_em TEXT NOT NULL,
  concluida_em TEXT,
  status TEXT NOT NULL CHECK(status IN ('EM_EXECUCAO','CONCLUIDA','FALHOU')),
  qualidade_json TEXT NOT NULL CHECK(json_valid(qualidade_json)),
  UNIQUE(execucao_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE datalake_bronze_raw (
  bronze_id TEXT PRIMARY KEY,
  execucao_id TEXT NOT NULL REFERENCES pipeline_execucoes(execucao_id),
  fonte TEXT NOT NULL CHECK(fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  coletado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 100 AND 599),
  payload_json TEXT NOT NULL CHECK(json_valid(payload_json)),
  hash_sha256 TEXT NOT NULL CHECK(length(hash_sha256)=64),
  UNIQUE(execucao_id,fonte)
);

CREATE TABLE datalake_silver_dividas (
  silver_id TEXT PRIMARY KEY,
  execucao_id TEXT NOT NULL REFERENCES pipeline_execucoes(execucao_id),
  chave_canonica TEXT NOT NULL,
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  atraso_max_dias INTEGER NOT NULL CHECK(atraso_max_dias>=0),
  fonte_preferida TEXT NOT NULL CHECK(fonte_preferida IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  fontes_json TEXT NOT NULL CHECK(json_valid(fontes_json)),
  qualidade_json TEXT NOT NULL CHECK(json_valid(qualidade_json)),
  UNIQUE(execucao_id,chave_canonica,competencia),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE silver_linhagem_bronze (
  silver_id TEXT NOT NULL REFERENCES datalake_silver_dividas(silver_id),
  bronze_id TEXT NOT NULL REFERENCES datalake_bronze_raw(bronze_id),
  caminho_json TEXT NOT NULL,
  PRIMARY KEY(silver_id,bronze_id,caminho_json)
);

CREATE TABLE semantic_painel_dividas (
  execucao_id TEXT PRIMARY KEY REFERENCES pipeline_execucoes(execucao_id),
  competencia_atual TEXT NOT NULL CHECK(length(competencia_atual)=7),
  renda_centavos INTEGER NOT NULL CHECK(renda_centavos>0),
  divida_total_consolidada_centavos INTEGER NOT NULL CHECK(divida_total_consolidada_centavos>=0),
  parcela_mensal_consolidada_centavos INTEGER NOT NULL CHECK(parcela_mensal_consolidada_centavos>=0),
  saldo_externo_centavos INTEGER NOT NULL CHECK(saldo_externo_centavos>=0),
  indice_comprometimento_renda_pct TEXT NOT NULL,
  exposicao_externa_pct TEXT NOT NULL,
  margem_segura_disponivel_centavos INTEGER NOT NULL CHECK(margem_segura_disponivel_centavos>=0),
  renda_livre_centavos INTEGER NOT NULL,
  maior_atraso_scr_dias INTEGER NOT NULL CHECK(maior_atraso_scr_dias>=0),
  flag_vulnerabilidade_semantica TEXT NOT NULL CHECK(flag_vulnerabilidade_semantica IN ('BAIXA','MODERADA','ALTA')),
  calculada_em TEXT NOT NULL,
  catalogo_versao TEXT NOT NULL
);

CREATE TABLE semantic_evolucao_mensal (
  execucao_id TEXT NOT NULL REFERENCES semantic_painel_dividas(execucao_id),
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  tipo TEXT NOT NULL CHECK(tipo IN ('HISTORICO_FICTICIO','ATUAL','PROJECAO')),
  divida_centavos INTEGER NOT NULL CHECK(divida_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  PRIMARY KEY(execucao_id,competencia,tipo)
);

CREATE TABLE simulacoes_credito (
  simulacao_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  execucao_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  regras_versao TEXT NOT NULL,
  fit_versao TEXT NOT NULL,
  canal TEXT NOT NULL CHECK(canal IN ('SOLICITACAO_CLIENTE','OFERTA_ATIVA','PIX')),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses>0),
  parcela_pro_forma_centavos INTEGER NOT NULL CHECK(parcela_pro_forma_centavos>0),
  custo_total_centavos INTEGER NOT NULL CHECK(custo_total_centavos>=valor_centavos),
  resultado TEXT NOT NULL CHECK(resultado IN ('APROVADO','APROVADO_COM_ALERTA','NEGADO')),
  fit TEXT NOT NULL CHECK(fit IN ('ALTO_FIT','MEDIO_FIT','SEM_FIT')),
  antes_json TEXT NOT NULL CHECK(json_valid(antes_json)),
  depois_json TEXT NOT NULL CHECK(json_valid(depois_json)),
  trilha_json TEXT NOT NULL CHECK(json_valid(trilha_json)),
  cronograma_json TEXT NOT NULL CHECK(json_valid(cronograma_json)),
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  contrato_id TEXT UNIQUE REFERENCES contratos_credito(contrato_id),
  correlation_id TEXT NOT NULL,
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(execucao_id,sessao_id,conta_id) REFERENCES pipeline_execucoes(execucao_id,sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE ofertas_eventos (
  oferta_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  resultado TEXT NOT NULL CHECK(resultado IN ('PERMITIDA','BLOQUEADA')),
  motivo TEXT NOT NULL,
  motor_json TEXT NOT NULL CHECK(json_valid(motor_json)),
  criada_em TEXT NOT NULL,
  lida_em TEXT,
  correlation_id TEXT NOT NULL,
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE pix_destinatarios (
  destinatario_id TEXT PRIMARY KEY,
  chave_ficticia TEXT NOT NULL UNIQUE,
  nome_ficticio TEXT NOT NULL,
  documento_mascarado_ficticio TEXT NOT NULL,
  instituicao_ficticia TEXT NOT NULL
);

CREATE TABLE pix_consultas (
  consulta_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  destinatario_id TEXT NOT NULL REFERENCES pix_destinatarios(destinatario_id),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  confirmada_em TEXT,
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(consulta_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE pix_transacoes (
  pix_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL UNIQUE,
  forma_pagamento TEXT NOT NULL CHECK(forma_pagamento IN ('SALDO','CREDITO')),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  valor_recebido_centavos INTEGER NOT NULL,
  contrato_id TEXT UNIQUE REFERENCES contratos_credito(contrato_id),
  criada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  CHECK(valor_recebido_centavos=valor_centavos),
  CHECK((forma_pagamento='SALDO' AND contrato_id IS NULL) OR
        (forma_pagamento='CREDITO' AND contrato_id IS NOT NULL)),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id)
);

CREATE TABLE idempotencia_requisicoes (
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  chave TEXT NOT NULL,
  metodo TEXT NOT NULL,
  rota TEXT NOT NULL,
  request_hash TEXT NOT NULL CHECK(length(request_hash)=64),
  response_status INTEGER NOT NULL,
  response_json TEXT NOT NULL CHECK(json_valid(response_json)),
  criada_em TEXT NOT NULL,
  PRIMARY KEY(sessao_id,chave)
);

CREATE TABLE trace_eventos (
  evento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  conta_id TEXT,
  correlation_id TEXT NOT NULL,
  sequencia INTEGER NOT NULL CHECK(sequencia>0),
  etapa TEXT NOT NULL,
  estado TEXT NOT NULL CHECK(estado IN ('INICIADO','CONCLUIDO','FALHOU')),
  origem_api TEXT NOT NULL,
  timestamp_utc TEXT NOT NULL,
  duracao_ms INTEGER CHECK(duracao_ms>=0),
  detalhes_json TEXT NOT NULL CHECK(json_valid(detalhes_json)),
  UNIQUE(correlation_id,sequencia)
);

CREATE TABLE audit_evidencias (
  sequencia INTEGER PRIMARY KEY AUTOINCREMENT,
  evidencia_id TEXT NOT NULL UNIQUE,
  sessao_id TEXT,
  conta_id TEXT,
  correlation_id TEXT NOT NULL,
  acao TEXT NOT NULL,
  origem_api TEXT NOT NULL CHECK(origem_api IN
    ('INTERNA','EXTERNA_OPEN_FINANCE','EXTERNA_SCR','EXTERNA_BANCO_SICOOB')),
  timestamp_utc TEXT NOT NULL,
  retencao_ate TEXT NOT NULL CHECK(retencao_ate>timestamp_utc),
  politica_retencao TEXT NOT NULL CHECK(politica_retencao='BCB_5_ANOS_IMUTAVEL'),
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 100 AND 599),
  documento_canonico_json TEXT NOT NULL CHECK(json_valid(documento_canonico_json)),
  hash_sha256 TEXT NOT NULL CHECK(length(hash_sha256)=64)
);
CREATE TRIGGER audit_sem_update BEFORE UPDATE ON audit_evidencias
BEGIN
  SELECT RAISE(ABORT,'audit_evidencias append-only: UPDATE proibido');
END;
CREATE TRIGGER audit_sem_delete BEFORE DELETE ON audit_evidencias
BEGIN
  SELECT RAISE(ABORT,'audit_evidencias append-only: DELETE proibido');
END;

CREATE INDEX ix_audit_correlacao ON audit_evidencias(correlation_id,sequencia);
CREATE INDEX ix_audit_conta_data ON audit_evidencias(sessao_id,conta_id,timestamp_utc);
CREATE INDEX ix_audit_retencao ON audit_evidencias(retencao_ate);
CREATE INDEX ix_pipeline_atual ON pipeline_execucoes(sessao_id,conta_id,revisao_dados,status);
CREATE INDEX ix_bronze_execucao ON datalake_bronze_raw(execucao_id);
CREATE INDEX ix_silver_competencia ON datalake_silver_dividas(execucao_id,competencia);
CREATE INDEX ix_trace_cursor ON trace_eventos(sessao_id,correlation_id,sequencia);
CREATE INDEX ix_ofertas_conta ON ofertas_eventos(sessao_id,conta_id,criada_em);
CREATE INDEX ix_contratos_conta ON contratos_credito(sessao_id,conta_id,status);
```

Constraints de domínio adicionais a verificar no serviço/seed: sete itens exatos por snapshot de preferências; consentimento pipeline da mesma conta/sessão e vigente; linhas Bronze/Silver de mesma execução; regra e fit de versões existentes; taxa decimal válida, finita e não negativa; total/quitação do cronograma; concordância de conta em empréstimo/Pix. `CAST AS REAL` no CHECK do catálogo é apenas guarda mínima de schema, nunca cálculo financeiro. GET de dados não altera conteúdo de evidências existentes.

## 7. Transações, concorrência e recuperação

Conexão SQLite por operação, foreign_keys/busy_timeout em todas; não compartilhar conexão entre threads. Coordenar mutações com lock por sessão no processo, incluindo Sicoob, preferências, Pix, contratação e reset. Fazer consultas externas antes de abrir transação de escrita; provedores GET só leem e não adquirem o lock de mutação. Na persistência usar BEGIN IMMEDIATE, verificar de novo revisão de fontes, consentimento e regras. Se mudou, repetir avaliação com dados novos; nunca contratar usando versão antiga silenciosamente. Não manter transação aberta aguardando HTTP.

Sucesso de contratação: crédito/cronograma, atualização do saldo (somente Banestes), revisão de dados, simulação consumida, evidência e resultado idempotente são atômicos. Pix crédito credita e debita no mesmo commit, sem saldo residual fictício do valor transferido. Sicoob escreve ledger externo, parcelas e revisão; dívida é exposta pelos dois mocks com a mesma identidade. Reconsolidação posterior publica nova Gold; não editar snapshots anteriores.

Recusa: persistir evidência e resultado idempotente sem mutar saldo/contratos. Falha ao persistir auditoria de comando regulatório causa rollback e 503 `AUDITORIA_INDISPONIVEL`; resposta explica `auditoria.registrada=false` sem inventar UUID/hash. Trace pode registrar falha sem substituir evidência. Para falhas de validação com conta inválida, evidência guarda conta nula e somente campos sintéticos saneados.

Idempotência por sessão/chave, fingerprint de método/rota/conta/corpo canônico, resultado retido durante a sessão e após encerramento para retries. Antes de rejeitar sessão encerrada, permitir replay exato de reset; novas operações em sessão encerrada retornam 409. GET /demo/estado informa sessão ativa para recuperação. Mesmo comando reexecutado com chave nova passa por unicidade da simulação/consulta Pix.

Reset encerra sessão anterior e cria outra com novos UUIDs e seeds, sem DELETE de auditoria, snapshots, contratos ou consentimentos. Idempotência do reset fica vinculada à sessão anterior. Tabelas de versões de produto/regras e destinatários são globais e não se duplicam. Retenção dos dados históricos acompanha evidências; não há job de expurgo automático nesta entrega.

## 8. Evidências e cinco anos

Uma evidência para cada ação regulatória e subchamada OF/SCR/Sicoob, com mesma correlação e UUID próprio; auditoria da resposta aponta evidência principal e IDs relacionados. Definir ações: CONSENTIMENTO_OFERTAS_SALVO, CONSENTIMENTO_OF_AUTORIZADO/RECUSADO/REVOGADO, CONSULTA_OPEN_FINANCE, CONSULTA_SCR, PAINEL_CONSULTADO, OFERTA_PERMITIDA/BLOQUEADA, CREDITO_SIMULADO/NEGADO/CONTRATADO, PIX_CONSULTADO/CONFIRMADO/NEGADO, EMPRESTIMO_EXTERNO_CONTRATADO, DEMO_RESET e AUDITORIA_CONSULTADA. Rotas técnicas de eventos/saúde não criam evidência por polling. Leituras de regras/catálogo/notificações incluem evidência principal de consulta de domínio; lista de auditoria consulta até um watermark e só depois insere sua evidência para não entrar em recursão.

Documento canônico preservado inclui identificação, UTC, retenção, ação, status, request saneado, resultado de negócio, versões, consentimentos e métricas usadas. JSON UTF-8 com chaves ordenadas, separadores compactos, strings Unicode não escapadas, sem NaN/Infinity, sem duplicidade de chaves; valores decimais são strings com escala definida dentro do documento canônico. SHA-256 é calculado sobre esses bytes, excluindo o próprio hash e o envelope de auditoria para evitar autorreferência. A reprodução usa exatamente o documento armazenado.

Adicionar cinco anos calendários ao UTC; 29/02 passa a 28/02 no ano alvo não bissexto, preservando horário. `timestamp_utc` é relógio real de evidência, nunca alterado para simular carência. O storage Colab é efêmero: guarda de cinco anos é política lógica demonstrada; continuidade requer backup persistente e governança de acesso. Triggers/SHA-256 não defendem contra administrador que substitua o arquivo e recalcule hashes; produção requer retenção e armazenamento imutável próprios.

## 9. Notebook e persistência Drive

| Célula | Conteúdo futuro e resultado esperado |
| --- | --- |
| 1 — Obter e instalar | Configurar URL GitHub real/ref aprovado; clonar ou atualizar checkout controlado, instalar dependências fixadas, informar commit e versões. Não colocar tokens em notebook/output. |
| 2 — Banco | Escolher modo efêmero ou persistente, montar Drive se escolhido, restaurar backup para disco local, aplicar migrações idempotentes e seeds somente se não houver sessão. |
| 3 — Servidor | Criar app, iniciar Uvicorn em thread daemon porta 8000, checar /api/v1/saude, reutilizar servidor saudável ou encerrá-lo controladamente antes de reiniciar. |
| 4 — Abrir | `google.colab.output.serve_kernel_port_as_window(8000)`, mostrar link de acesso e instrução de manter runtime ativo. |
| Opcional A | Túnel cloudflared voluntário, somente dados sintéticos, sem exigir túnel para funcionar. |
| Opcional B | Executar suíte BDD/contratos e apresentar resultado; testes usam outro DB. |

Preferir SQLite ativo em `/content/...` e backup consistente para Drive via API `sqlite3.backup`, com arquivo temporário e substituição após backup concluído. Evita depender de locking/WAL em filesystem montado remoto. Backup após mutações regulatórias e ação explícita de salvar; exibir último backup e estado de falha sem afirmar persistência bem-sucedida. Reinício restaura banco completo, incluindo histórico e auditoria. Não copiar arquivo `.db` em escrita ignorando WAL. Em disco local, checkpoint e encerramento controlado no shutdown. O Drive é opcional; montagem interativa ocorrerá com o usuário no Colab.

Renderização de GET / lê assets locais autorizados, injeta CSS/JS/Chart.js e data URI das imagens; retorna HTML com no-store. Não servir capturas pessoais nem caminhos de `material-apoio/`. Fetch usa caminhos relativos à página (`api/v1/...`, `external/...`), sem barra inicial que descarte o prefixo do proxy. Links /docs/openapi também resolvem o prefixo; configurar Swagger para não requisitar schema em raiz absoluta e, se necessário, embutir seus assets localmente.

## 10. Validação planejada

A aprovação da especificação foi registrada em 24/12/2026. A validação requerida abrange DDL em SQLite temporário; seeds/totais/linhagem; Decimal e calendário; contratos/Pydantic/OpenAPI; BDD integral; concorrência/idempotência/reset; navegação renderizada; Colab efêmero e Drive; tempos em runtime aquecido. Consultar [resultados de execução](../validation/README.md) para distinguir verificações concluídas de pendências. A aprovação das áreas permanece um gate de aceite final, com os limites regulatórios registrados no [guia](README.md).

## 11. CHG-02 — plano incremental aprovado

Referência normativa do incremento: [CHG-02](changes/CHG-02-documentacao-endpoint-json-ampliado.md), RF-29/30 e CHG02-CA-01…10. O usuário aprovou explicitamente sua implementação em 24/12/2026.

1. Enriquecer operações internas/externas em `app/main.py` ou módulo documental dedicado com summaries, descrições, tags, `operationId` estável e metadados `x-demo` definidos nos Contratos. Manter o OpenAPI 3.0.3 validável e os schemas reais como fonte dos campos. Descrever regras implementadas e referências aos parâmetros existentes, sem duplicar limiares em uma política documental independente.
2. Em `app/static/app.js`, representar a chamada selecionada (método, caminho/query, origem, status, tempo, request, response e correlação) independentemente da posição no array de histórico. Criar snapshot ao abrir um visualizador. Histórico, polling e chamadas concorrentes não podem sobrescrevê-lo.
3. Resolver `openapi.json` relativo à página e identificar operação por método + path: remover query para matching, priorizar literal e casar templates por segmento. Mostrar caminho concreto e template. Resolver somente `$ref` locais, com controle de ciclos e apresentação de tipos obrigatórios/nullable/enums/listas/objetos e respostas. Uma falha documental é recuperável e não reexecuta a chamada selecionada.
4. Acrescentar indicação de documentação no endpoint e um modal com finalidade, parâmetros, corpo, respostas, regras e resultado capturado quando aplicável; fornecer atalho relativo a `docs` com tag/operationId codificados. Texto do schema e valores da resposta são inertes. O modal integrado não depende dos assets CDN do Swagger para renderizar seu próprio conteúdo.
5. Adicionar botões nos cabeçalhos Request/Response e visualizador grande baseado em dialog nativo/estrutura existente. Área alvo até 96vw × 94dvh, título/fechamento sempre alcançáveis, JSON integral monoespaçado e colorido, quebra visual de linhas longas e rolagem vertical quando exceder a altura. Não cortar arrays/chaves, alterar strings ou diminuir fonte para forçar encaixe. Nenhum modal adicional fica empilhado sobre outro.
6. Aplicar foco inicial, contenção de teclado, Escape/Fechar e devolução ao acionador. Integrar abertura/fechamento como interação local do CHG-01 sem inventar chamadas financeiras. Consulta ao schema é documental e não substitui request/response/correlação exibidos no Raio-X.
7. Verificar matching, referências recursivas, ausência/falha de schema, versão 3.0.3, JSON extenso até último campo, snapshots históricos, teclado, conteúdo malicioso inerte e quatro resoluções. Executar regressão e registrar separadamente a confirmação no Colab/proxy real, quando disponível.

Banco, Medallion, regras financeiras, seeds, envelopes de negócio e retenção permanecem com seus contratos atuais. Não há migração; estado de visualização e schema carregado ficam em memória. CSS/JS continuam inline em GET / e documentação/fetch conservam prefixo Colab. Constituição não é alterada.

## 12. CHG-03 — plano visual aprovado

Referência: [CHG-03](changes/CHG-03-redesign-novo-layout.md), RF-31/CA-31 e CHG03-CA-01…10; **aprovação explícita registrada: “sim, aprovo”**. A imagem foi inspecionada localmente em 1585×992. Sua composição externa substitui a moldura macOS e o conector curvo da base; as telas internas Android/Banestes, regras, dados e observabilidade continuam com comportamento aprovado.

1. Reestruturar `app/static/index.html`: cabeçalho azul de aproximadamente 60px com logo branco, divisor verde, título, pill e Ferramentas; três cards separados para simulador, Raio-X e fluxo. Incluir títulos e SVGs inline de telefone, sliders, sinal, alvo, documento, relógio, camadas, banco de dados e integração. Decoração verde/ciano é não interativa e fica fora da árvore acessível.
2. Em `app/static/style.css`, criar tokens do tema externo e estilos restritos à página, evitando alterar indiscriminadamente as telas do telefone. Alvo 1585×992: margem 20px, gap 12px, painéis 369/789/365px e altura próxima de 866px; smartphone próximo de 301×624px. Usar grid proporcional com limites mínimos legíveis. Comparar bordas principais com tolerância de 8px e telefone de 12px; registrar desvios por acessibilidade/conteúdo dinâmico. Não usar screenshot como elemento visual da aplicação.
3. Ajustar título do simulador e ofertas para distribuição 3+2. Preservar chaves de modalidade, handlers, conta selecionada, áreas seguras Android, login inicial e navegação. Na referência, o card do smartphone continua sendo a aplicação funcional, não uma captura estática.
4. Estilizar barra de endpoint, cabeçalhos, corpos JSON azul-marinho, syntax highlighting ciano/amarelo-lima, retenção, stack e histórico. Manter o endpoint como acionador documental e os dois botões Ampliar; harmonizar modais sem alterar seus snapshots, schemas ou gestão de foco.
5. Adaptar renderer do fluxo em `app/static/app.js` somente onde necessário para círculos/linha vertical/cards/rodapé contextual. Mapear estados existentes para ícones e texto; não inferir aprovação pelo estilo. Remover ou desativar de forma segura o conector antigo, incluindo listeners e medições que dependem de seu DOM. Preservar ocultação manual, reabertura na próxima interação, correlação e seleção histórica.
6. Responsividade: conferir 1920×1080, 1585×992, 1440×900, 1280×720 e 390×844. A composição de três colunas é prioritária onde cabe; reduzir/empilhar cards nas larguras menores, sem overflow horizontal da página e sem esconder ações. Manter rolagem de conteúdo longo, fonte legível, contraste AA, foco visível e alvos ≥44px no telefone. Tipografia arredondada local/embutida quando disponível/licenciada, com fallback; sem nova dependência de fonte/CDN externa.
7. Preservar GET / inline/no-store e URLs relativas para proxy Colab. Reutilizar somente as cinco imagens limpas já autorizadas; o PNG privado não entra em assets, snapshots públicos, notebook ou commits. Não há migração, novos endpoints ou alterações de modelo.
8. Criar testes incrementais de geometria/visibilidade/ações reais e inspecionar screenshots do sistema nas cinco resoluções. Executar suíte integral e critérios dos CHG-01/02; verificar JSON extenso, histórico, menu, estados locais/HTTP e externos. Registrar resultados e limites reais separando teste local e Colab; publicar documentação, estilos e testes em commits distintos após os gates.

## 13. CHG-04 — composição v2 e fluxo contextual (aprovado)

Referência: [CHG-04](changes/CHG-04-ordem-paineis-layout-v2.md), RF-32/33/34 e dez critérios CHG04-CA-01…10. Aprovação explícita “aprovo” registrada antes do código em 24/12/2026.

1. Reordenar as regiões no DOM como Simulador → Fluxo → Raio-X. Em 1585×992, usar alvos x20/400/777, larguras 369/365/789 e altura 866, com gaps 12px e tolerância 8px. Preservar cabeçalho, telefone, tema e controles CHG-02/03. Adaptar larguras menores com ordem de leitura coerente; fluxo oculto não deixa coluna vazia.
2. Substituir a projeção fixa do fluxo por etapas participantes da interação corrente. Na navegação local, apenas App/Ação local/Interface atualizada. No HTTP, derivar participação de eventos da correlação e resultados explícitos; não exibir slots sem evento, nós NAO_AVALIADO/NAO_APLICAVEL ou pipeline presumido a partir de métricas em cache. Identificar a API realmente acionada, inclusive Sicoob direto, e auditoria somente quando comprovada. Etapa iniciada pode mostrar pendência; não antecipar aprovação/conclusão.
3. Separar estado lógico observado e apresentação. Cada ação tem identidade própria e cada chamada real conserva a correlação. Reconciliar cards por chave de etapa e sequência observada; atualizar estado sem recriar a lista nem reapresentar entradas já visíveis. A árvore respeita a ordem dos nós realmente avaliados. Não fabricar fontes, medições, evidências ou durações.
4. Criar fila cancelável de revelação em memória: primeiro card imediato e próximos com intervalo padrão de 120ms. Não aguardar animação para enviar request, retornar resultado, renderizar tela ou efetivar operações. Novos eventos comprovados entram uma vez na fila; polls e rerenders da mesma interação não reiniciam a cadeia. CSS anima apenas entrada; o relógio visual não altera timestamp UTC/retencao/HTTP ms.
5. Nova ação local/HTTP ou seleção histórica invalida a geração anterior, limpa sua apresentação e cancela timers. Aplicar a mesma guarda a callbacks de eventos/respostas tardios antes de alterar o fluxo; resultados reais anteriores podem entrar no histórico. Ocultar cancela entradas pendentes e não permite reabertura por polling/timer; próxima interação segue CHG-01. Se trace falhar, mostrar apenas o que estiver comprovado, com indicação de indisponibilidade.
6. Com prefers-reduced-motion: reduce, apresentar cards conhecidos imediatamente sem transição/intervalo. Atualização não toma foco nem força scroll de página; estados usam texto/ícones e cor. Manter rolagem manual para etapas longas e modais acessíveis.
7. Atualizar verificações antigas cuja ordem/quantidade fixa de placeholders foi substituída expressamente. Acrescentar testes de participação, cache, recusa antes de outros nós, Sicoob direto, ordem DOM/teclado e troca rápida de interação. Verificar cadência/cancelamento com relógio de navegador controlado, polling repetido, callbacks tardios, histórico e movimento reduzido. Executar regressão integral e inspeção em 1920/1585/1440/1280/390px.
8. Preservar SQLite/motor/Medallion, contratos públicos, fonte licenciada e assets inline/no-store/URLs relativas. Registrar evidências locais e limites de Colab real; commits separados de documentos, estilo, funcionalidade e testes. T-55…T-61 governam execução e publicação. Constituição permanece intacta.
