# CHG-02 — Documentação do endpoint e JSON ampliado

Data: 24/12/2026. Status: **Aprovado explicitamente pelo usuário em 24/12/2026: “Sim, aprovo”. Implementação autorizada.**

## Objetivo

Permitir que o apresentador clique no endpoint do Raio-X para entender seu contrato e suas regras, e amplie Request ou Response para ler o JSON completo em uma área maior. O pedido decorre do volume de conteúdo nos cards atuais. Complementa RF-22/24/25 com RF-29/30 e não altera as decisões financeiras já aprovadas.

## Requisitos e experiência proposta

- **CHG02-RF-01 / RF-29:** transformar o caminho do endpoint em controle acessível, com indicação visual de documentação. Abrir um modal de documentação da operação selecionada, identificada por **método + rota**, tanto para API interna quanto para Open Finance, SCR e Sicoob simulados. Não executar a operação ao clicar, inclusive quando for POST.
- **CHG02-RF-02:** mostrar título, finalidade, origem simulada, caminho concreto da chamada e template documentado, parâmetros de path/query/headers, corpo esperado, campos obrigatórios, tipos/enums/restrições e schemas de respostas/status. O OpenAPI 3.0.3 existente é a fonte dos contratos; resolver referências locais em `components/schemas`, controlando ciclos. Documentar somente comportamentos implementados.
- **CHG02-RF-03:** incluir seção legível de regras aplicáveis: consentimentos, validações, governança, vulnerabilidade/fit/pro-forma, dados Medallion e auditoria, conforme a operação. Distinguir descrição de política de demonstração e **resultado desta chamada**, este extraído exclusivamente do `motor_decisao`, `arquitetura_dados` e `auditoria` da resposta selecionada. Não aplicar parâmetros atuais retroativamente a um registro histórico nem apresentar cortes da política demo como exigência legal universal. Quando não houver motor/dados/evidência, explicar a não aplicabilidade.
- **CHG02-RF-04:** oferecer atalho secundário “Abrir no OpenAPI” para a operação correspondente em `docs`, usando `operationId` e tag do schema, com fragmento corretamente codificado. Conservar o acesso geral a `/docs` em Ferramentas. Rotas concretas e query strings não podem levar à documentação de outra operação. Antes da primeira chamada, documentação contextual fica indisponível; contrato ausente/falha de carregamento produz aviso com opção de tentar novamente e acesso geral ao OpenAPI.
- **CHG02-RF-05 / RF-30:** adicionar botões “Ampliar Request” e “Ampliar Response” nos respectivos cabeçalhos. Cada botão abre modal quase em tela inteira, com título, método, endpoint, origem, status e correlação quando disponíveis, mais o JSON completo formatado com indentação e cores.
- **CHG02-RF-06:** preservar todos os campos, elementos de listas e valores, inclusive resposta de erro, auditoria, árvore e linhagem. Não truncar o JSON ou reduzir a fonte para forçar encaixe. Quebrar linhas longas visualmente, sem alterar strings/valores. Usar a maior área útil do viewport; admitir rolagem vertical quando o documento for maior que a tela. Nenhuma tela finita pode garantir exibição simultânea de um JSON arbitrariamente grande. Request sem corpo é identificado como tal, preservando a representação real da chamada.
- **CHG02-RF-07:** o modal captura uma cópia da chamada exibida no momento da abertura. Novas chamadas, polling ou troca de conta não substituem o conteúdo aberto. Selecionar um item do histórico e depois abrir documentação/JSON utiliza aquele item. A navegação posterior conserva sessão, conta, formulário, histórico e correlação, sem repetir consulta ou contratação para reconstruir dados.
- **CHG02-RNF-01:** modal com área útil alvo de até 96vw × 94dvh, limites pelo viewport e cabeçalho/fechamento visíveis; manter fonte monoespaçada legível, fundo de JSON `#242f3f` e estética existente. Verificar 1920×1080, 1440×900, 1280×720 e largura 390px sem transbordamento horizontal da página. A altura de linhas longas pode crescer com a quebra visual.
- **CHG02-RNF-02:** título acessível, foco inicial, Tab/Shift+Tab contidos no modal, fechamento por botão e Escape e foco devolvido ao acionador. Renderizar JSON e textos do schema como conteúdo inerte. Não executar HTML, Markdown arbitrário, URLs externas ou links recebidos em payloads.
- **CHG02-RNF-03:** leitura de `openapi.json` com URL relativa ao prefixo atual, sem CDN/biblioteca nova para o modal; CSS/JS continuam inline em GET /. A leitura documental não substitui o Raio-X da chamada selecionada nem fabrica evento regulatório. Abrir/fechar os visualizadores é interação local conforme CHG-01, sem chamada bancária inventada.

## Critérios BDD

**CHG02-CA-01 — Documentação interna.** Dada uma chamada POST interna selecionada; Quando clicar no endpoint ou acioná-lo pelo teclado; Então abrir documentação do mesmo método/template, com finalidade, entradas, respostas e regras, sem reenviar a operação nem criar contrato, Pix ou evidência regulatória por esse clique.

**CHG02-CA-02 — Templates e fontes externas.** Dadas chamadas GET/POST com conta/UUID no caminho, query e operações Open Finance/SCR/Sicoob; Quando abrir a documentação de cada uma; Então resolver o template e método corretos, preservar query como contexto e identificar API externa simulada; priorizar caminhos literais, como o catálogo, sobre templates genéricos.

**CHG02-CA-03 — Regras e decisões.** Dadas chamadas aprovadas, negadas e sem motor; Quando consultar a documentação; Então distinguir regras da operação do resultado real selecionado, mostrando motivo/versão/antes-depois somente quando retornados e não aplicabilidade nos demais casos. Uma negativa histórica conserva a versão e os valores daquela resposta.

**CHG02-CA-04 — OpenAPI e indisponibilidade.** Dada documentação resolvida; Quando usar “Abrir no OpenAPI”; Então apontar para `docs` relativo e a operação correta. Dado schema indisponível, operação ausente ou ainda nenhuma chamada; Quando tentar consultar; Então apresentar estado indisponível/erro recuperável sem navegação arbitrária, erro JavaScript ou operação bancária.

**CHG02-CA-05 — Request completo.** Dado request selecionado com objetos/listas e linhas longas; Quando clicar “Ampliar Request”; Então mostrar JSON completo com os mesmos valores, contexto e destaque, sem truncamento e sem nova chamada de domínio. Dado GET sem corpo; Então identificá-lo como sem corpo, sem inventar dados enviados.

**CHG02-CA-06 — Response completo.** Dado response extenso de sucesso ou erro; Quando clicar “Ampliar Response”; Então manter todos os campos e itens, incluindo auditoria/motor/dados quando presentes, com área ampliada e rolagem vertical acessível se necessária; o último campo permanece alcançável.

**CHG02-CA-07 — Histórico e estabilidade.** Dado um item anterior selecionado e seu modal aberto; Quando chegar outra resposta ou polling atualizar a interface; Então o modal conserva o snapshot original; Quando fechar; Então manter o estado atual da aplicação e não duplicar operações ou chamadas do histórico.

**CHG02-CA-08 — Teclado.** Dado cada modal aberto pelo teclado; Quando usar Tab/Shift+Tab, Escape ou Fechar; Então o foco fica contido enquanto aberto e volta ao acionador ao fechar; título e botões têm nomes acessíveis.

**CHG02-CA-09 — Layout e segurança.** Dadas as quatro resoluções e conteúdo com HTML/script em JSON, schema ou descrição; Quando abrir os visualizadores; Então todo o conteúdo permanece inerte, legível e alcançável, sem transbordamento horizontal da página, fonte artificialmente reduzida ou botão Fechar inacessível.

**CHG02-CA-10 — Colab e regressão.** Dada execução via prefixo do proxy Colab ou túnel; Quando consultar documentação/ampliar JSON e seguir com as jornadas; Então usar URLs relativas, recursos inline, OpenAPI 3.0.3 válido e preservar resultados e trace de consentimentos, Pix, crédito, Sicoob e CHG-01. Abrir visualizadores não gera evidência regulatória nem é registrado como chamada bancária.

## Impacto em contratos, banco e implementação

- **Contratos:** manter métodos, caminhos, DTOs, envelopes e versão pública 1.0.0. Enriquecer `/openapi.json` com `summary`, `description`, tags, `operationId` único/estável e extensão opcional `x-demo` por operação interna/externa. As descrições cobrem regras reais e restrições já implementadas. O modal usa o schema, não uma segunda lista divergente de contratos.
- **Extensão proposta `x-demo`:** `origem_api`, `regras_aplicaveis` (lista de `{chave, descricao, referencia}`), `etapas_dados` (lista de descrições) e `auditoria` (descrição). Descrições são metadados documentais controlados pelo servidor, não dados de uma decisão executada. Não adicionar valores monetários/limiares independentes dos parâmetros existentes; identificar política demonstrativa. `referencia` é texto/identificador interno, sem navegação externa automática.
- **Consultas documentais:** GET relativo `openapi.json`, em memória do navegador com tratamento de falha/repetição. Referências de schema suportadas são locais `#/components/schemas/...`; referências externas não são buscadas. Acesso documental não reexecuta GET de negócio nem POST. Não adicionar endpoint de execução/teste ao modal.
- **Frontend:** armazenar explicitamente chamada selecionada separada do histórico e snapshot do modal, integrar documentação ao caminho clicável e ampliar JSON usando dialog nativo/estrutura existente. Não empilhar modais; manter isolamento das ferramentas existentes.
- **Persistência:** nenhuma tabela, coluna, seed, migração ou política de retenção nova. Snapshots de visualização existem somente em memória e não são novas evidências. Constituição permanece inalterada.
- **Validação:** testes de correspondência método/template, OpenAPI/metadata e frontend, com respostas reais do servidor em SQLite isolado. Verificar conteúdo final de payload extenso, estabilidade, segurança, teclado e resoluções, além da regressão aprovada. Colab real recebe confirmação separada; testes locais não substituem essa evidência.

## Tarefas e rastreabilidade

- [x] **T-41:** criar CHG-02 e sincronizar guia, Spec, Plan, Contracts e Tasks, marcando este incremento como pendente.
- [x] **T-42:** obter aprovação explícita deste incremento antes de qualquer código de aplicação/teste da função.
- [x] **T-43:** documentar operações no OpenAPI, seus schemas/regras e identificadores estáveis; verificar compatibilidade 3.0.3. Depende de T-42. Commit `feat(api): documente regras e contratos das operacoes`.
- [x] **T-44:** implementar endpoint clicável, resolução de operação e modal documental acessível, relativo ao proxy e estável para histórico. Depende de T-43. Commit `feat(ui): abra a documentacao do endpoint selecionado`.
- [x] **T-45:** implementar botões e modal de JSON ampliado com snapshot integral, layout responsivo e fechamento/foco. Depende de T-42. Commit `feat(ui): amplie request e response do raio x`.
- [x] **T-46:** verificar os dez critérios BDD, OpenAPI, jornadas existentes e inspeção visual; registrar resultados reais e limites do Colab. Depende de T-43/T-44/T-45. Commit `test(sdd): valide documentacao contextual e json ampliado`.
- [x] **T-47:** atualizar evidências, conferir privacidade e publicar commits separados de documentação/implementação/testes no remoto autorizado. Push em main confirmado em 24/12/2026. Confirmação Colab real permanece pendente, conforme [relatório](../../validation/chg02.md). Commit documental inicial `2c77c39`; API `a609342`; UI `e2ecb98`; testes `c6d2ac4`.

Rastreabilidade: RF-29 → CHG02-RF-01…04 → CA-29 / CHG02-CA-01…04; RF-30 → CHG02-RF-05…07 → CA-30 / CHG02-CA-05…07. Critérios transversais CHG02-CA-08…10 cobrem RNF-03/05/09/10/11/14 e ambos os requisitos. Requisitos anteriores relacionados: RF-22/23/24/25/26/28. A aprovação acima autoriza a implementação; resultados devem ser registrados separadamente.
