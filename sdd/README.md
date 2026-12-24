# SDD — Simulador Banestes e Raio-X da API

Versão: 1.0 · Data: 24/12/2026 · Estado: **SDD aprovado explicitamente; implementação local em andamento**. Ver [aprovação](aprovacao.md) e [execução](../validation/README.md).

## Como ler e apresentar

SDD (*Spec-Driven Development*) transforma a necessidade em especificação verificável antes de construir a aplicação. A sequência deste projeto é Constituição → Especificação → Plano → Contratos → Tarefas → Implementação aprovada → Evidências de aceite. Os exemplos SQL e JSON destes documentos são especificações; nenhum serviço, banco ou notebook foi implementado nesta etapa.

| Ordem | Artefato | Pergunta respondida |
| --- | --- | --- |
| 1 | [01-constitution.md](01-constitution.md) | Quais compromissos do produto são inegociáveis? |
| 2 | [02-spec.md](02-spec.md) | O que o cliente e o apresentador conseguem fazer, e como aceitar? |
| 3 | [03-plan.md](03-plan.md) | Como organizar Colab, interface, dados, cálculos e persistência? |
| 4 | [04-contracts.md](04-contracts.md) | Como APIs, consumidores e squads interoperam? |
| 5 | [05-tasks.md](05-tasks.md) | Em que ordem executar e comprovar cada requisito? |

`RF-xx` identifica comportamento; `RNF-xx`, qualidade/restrição; `CA-xx`, cenário BDD; `T-xx`, tarefa; `EV-xx`, evidência de área. A matriz em `05-tasks.md` liga esses identificadores. Todos os cenários terão cobertura em `tests/test_acceptance_sdd.py`, com verificações visuais complementares.

## Fontes integralmente lidas e referências inspecionadas

As diretrizes locais foram lidas integralmente em `AGENTS.md` (arquivo privado, não versionar). Também foram lidos integralmente os cinco documentos de apoio da raiz:

- [Especificação da apresentação](../especificacao-apresentacao-bcb-601-602-603.md).
- [Fundamentação regulatória e Q&A](../fundamentacao-regulatoria-e-qa-banca.md).
- [Stack e metodologias](../stack-e-metodologias-apresentacao.md).
- [Matriz de evidências](../matriz-evidencias-areas.csv).
- [Modelo de ata](../modelo-ata-evidencia-areas.md).

Inspeção visual local concluída: `mockup-app-raio-x-api.jpg`; capturas `0 - login-v2.jpg`, `1 - home.jpg`, `2 - menu.jpg`, `3 - submenu-emprestimos.jpg`; e os sete arquivos de imagem restantes em `material-apoio/`: `fundo-app-menina.png`, `fundo-desktop.jpg`, `fundo-home.jpg`, `logo-app-banestes.png`, `logo-app.png`, `logo-sicoob.png`, `walpaper.jpg`. Somente composição, cores e navegação das capturas foram usadas. Nenhum dado bancário pessoal foi transcrito para o SDD.

As cinco imagens autorizadas para futura cópia a `app/static/` são `fundo-desktop.jpg`, `fundo-app-menina.png`, `logo-app.png`, `logo-app-banestes.png` e `logo-sicoob.png`. As demais continuam apenas como referência local. Nenhuma imagem foi copiada nesta etapa.

## Decisões de conciliação das fontes

| Divergência | Decisão da proposta |
| --- | --- |
| Apoio abre no desktop; diretriz atual abre no login | Abrir no login Banestes; desktop via Home/Voltar. |
| Apoio adia cálculo real e decide por perfil | Implementar cálculo determinístico, Medallion, árvore e avaliação prospectiva; perfil nunca substitui métricas. |
| Mockup mostra iPhone, banco genérico, DuckDB e Google Sheets/Docs | Preservar quadro, proporções, seta, cards e linguagem visual; usar Android, Banestes, SQLite e cards exigidos. |
| Apoio chama banco externo de Banco B | Identificar Banco Sicoob; mesma conta fictícia acompanha a alternância. |
| Apoio menciona `CHG-02`, sem artefatos existentes | Incorporar motor nesta especificação inicial; não inventar histórico de alterações aprovadas. |
| 30%, 35% e atraso >30 dias apresentados como referências regulatórias | Preservar como política configurável da demo; não atribuir corte universal às Resoluções 601/602. |
| Material simplifica carência Pix | Modo demonstrativo com carência efetiva 0h, referência 24h e indicação explícita de simplificação; decisão para aprovação com EV-01/EV-03. |
| Guarda imutável em Colab | Append-only e retenção lógica; persistência/backup são necessários e SQLite não equivale a WORM. Reset preserva auditoria. |

## Delimitação regulatória e validação com áreas

O produto demonstra jornadas associadas às Resoluções 601/602/603; o SDD não declara certificação de conformidade. A consulta complementar a fontes oficiais em 24/12/2026 encontrou diferenças relevantes: alerta de 40% e integração externa gradual na comunicação do BCB; a trava da demo de 35% é política própria. Bloquear também crédito solicitado pelo cliente é política prudencial do protótipo, distinta da restrição normativa de oferta ativa. A carência de referência no Pix é 24h. [Comunicação oficial do BCB](https://bcb.gov.br/detalhenoticia/21310/noticia).

Links de referência para conferência artigo a artigo pelas áreas: [Resolução 601](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=601), [Resolução 602](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=602), [Resolução 603](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo=Resolu%C3%A7%C3%A3o%20BCB&numero=603). As páginas de texto integral dependeram de JavaScript na consulta; a íntegra não foi recuperada por esse mecanismo. Datas e interpretações do apoio devem receber validação EV-01 antes da apresentação como obrigação legal.

O valor inicial de R$600 toma como referência o [Decreto 11.567/2023](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/decreto/d11567.htm). O uso de 35% no motor é uma adaptação prudencial: a [Lei 10.820/2003](https://www.planalto.gov.br/ccivil_03/leis/2003/l10.820.htm) trata de descontos consignados em contextos específicos e não estabelece esse teto para toda dívida PF. Não foi comprovada nas fontes consultadas a atribuição de um corte universal de 30% ao caderno do BCB.

Todos os registros EV-01 a EV-06 encontrados estão **pendentes**, com campos de modelo. Aprovar SDD autoriza a implementação, mas não substitui o “De acordo” das áreas. Nenhuma entrega será declarada validada sem evidência real de conversa com as áreas. Links de evidências com dados pessoais devem ficar em repositório corporativo restrito, com acesso apropriado aos avaliadores; não serão copiados para o app nem para o Git público.

## Resumo para apresentação

1. Cliente escolhe uma das três contas no login, define sete preferências e opt-in específico de crédito no Pix.
2. Apresentador dispara ofertas; smartphone, HTTP/JSON e árvore explicam autorização ou bloqueio. Para demonstrar uma oferta permitida com avaliação consolidada, autorizar previamente as fontes no Painel; sem dados autorizados, não remeter oferta como se o risco estivesse avaliado.
3. Painel pede consentimento e consolida Core + Open Finance + SCR: Bronze → deduplicação Silver → métricas Gold reutilizadas por App, Risco e CRM.
4. Mariana simula, contrata e consulta parcelas; Sicoob gera dívida externa, muda métricas e bloqueia crédito novo no Banestes.
5. Carlos demonstra vulnerabilidade; Pedro demonstra alerta de adequação e negação por parcela futura excessiva.
6. Toda decisão aponta evidência, correlação, versão de regras e retenção de cinco anos. Tudo roda em uma sessão Colab.

## Revisão, aprovação e evolução

O gate de revisão e aprovação explícita exigido por `AGENTS.md`, seção 1.3, foi atendido em 24/12/2026, conforme [aprovacao.md](aprovacao.md). O estado atual de implementação e validação está em [validation/README.md](../validation/README.md). A autorização para criar a Constituição inicial foi dada no pedido da etapa documental; futuras alterações nela exigem solicitação/aprovação explícita.

Após a aprovação, novas funções ou mudanças de escopo exigem `sdd/changes/CHG-XX-<nome>.md`, com objetivo, RF/RNF, BDD, impactos em contratos/banco e tarefas, sincronização dos documentos-base e nova aprovação antes do código. Esta regra operacional fica neste guia, não na Constituição.

### Registro de incrementos

| Incremento | Estado e escopo |
| --- | --- |
| [CHG-04](changes/CHG-04-ordem-paineis-layout-v2.md) | **Aprovado explicitamente em 24/12/2026 (“aprovo”)**: referência `novo-layout-v2.png` inspecionada em 1585×992; Simulador → Fluxo ao centro → Raio-X largo à direita, somente cards participantes da interação atual e revelação em cadeia de 120ms. RF-32/33/34, CA-32/33/34, dez BDD e T-55…T-61 concluídas; 78 testes aprovados localmente e push em main confirmado; [evidências](../validation/chg04.md). Constituição preservada. |
| [CHG-01](changes/CHG-01-fluxo-em-todas-interacoes.md) | Aprovado e implementado: fluxo visível desde o login e acompanhamento das interações locais/internas/externas. |
| [CHG-02](changes/CHG-02-documentacao-endpoint-json-ampliado.md) | **Aprovado explicitamente em 24/12/2026**: endpoint clicável abre documentação da operação e regras; Request/Response têm visualização ampliada com JSON integral. RF-29/30, dez critérios BDD e T-41…T-47; sem alteração da Constituição ou migração de banco. |
| [CHG-03](changes/CHG-03-redesign-novo-layout.md) | **Aprovado explicitamente em 24/12/2026 (“sim, aprovo”)**: redesign conforme `material-apoio/novo-layout.png`, inspecionada em 1585×992. Cabeçalho azul Banestes, três cards independentes e timeline vertical; mantém CHG-01/02 e jornadas. RF-31, CA-31 e dez BDD; T-48…T-54 concluídas, 68 testes aprovados localmente e push em main confirmado; [evidências](../validation/chg03.md). |

No CHG-03 aprovado, a nova referência substitui a composição externa do mockup anterior (moldura macOS e seta curva), conforme o pedido mais recente do usuário. A proposta mantém smartphone Android, dados fictícios, capacidades e funcionalidades já aprovadas. O PNG continua privado em `material-apoio/`; não será copiado/publicado. Detalhes, critérios geométricos e gate estão no artefato incremental.

Na etapa documental inicial não havia repositório Git. Após aprovação, Git foi inicializado em main; o usuário autorizou o remoto `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`. O perfil padrão mantém `.git` somente leitura e rede restrita. A execução elevada aprovada pelo aplicativo comprovou escrita e acesso ao GitHub/PyPI; `tools/publish.ps1` instala dependências, exige testes sem falhas/pulos e separa commits documentais da implementação antes do push normal. Estado efetivo em `validation/README.md`.

## Verificação desta entrega documental

Os seis arquivos foram conferidos quanto a links locais, codificação UTF-8, blocos Markdown e exemplos JSON. Há 28 RF, 14 RNF, 28 critérios BDD e 35 tarefas sem lacunas nas matrizes de rastreabilidade; quatro exemplos JSON foram parseados com sucesso. O DDL foi executado exclusivamente em SQLite `:memory:` para conferir sintaxe, integridade estrutural e foreign keys: 27 tabelas, integridade `ok`, sem inconsistências de FK; tentativas de UPDATE e DELETE na evidência foram bloqueadas pelos triggers, preservando a linha de validação em memória. Isso verifica o schema proposto, não implementa nem valida o comportamento futuro da aplicação.

Na etapa documental inicial, apenas os seis artefatos foram criados. Os resultados posteriores de implementação e testes estão em [validation/README.md](../validation/README.md). A verificação documental inicial não equivale ao aceite integrado da aplicação nem às evidências das áreas.
