# CHG-13 — Fluxogramas por cenário em Ferramentas e PDF paisagem

Data: 25/12/2026 · Estado: **aprovado, implementado e validado localmente**.

Solicitação: acrescentar em Ferramentas uma explicação gráfica de jornadas completas, por exemplo: “o usuário devedor tenta contratar o empréstimo X; esta API é chamada, esta regra é avaliada, o fluxo segue ou para neste ponto”. Permitir baixar esse material em **PDF no modo paisagem**. A proposta inicial criou somente o SDD; a resposta posterior “aprovo”, em25/12/2026, autorizou a implementação deste CHG-13. Constituição preservada; entrega local sem commit/push.

## 1. Objetivo e distinção entre as duas visualizações

O **Fluxo em tempo real** do CHG-12 permanece restrito às chamadas HTTP realmente observadas na interação atual. A nova opção **Ferramentas → Fluxogramas por cenário** abre uma ferramenta didática independente, voltada a gestores de negócio e tecnologia, com jornadas projetadas a partir de cenários fictícios, contratos e política versionada.

Cada diagrama identifica claramente **“Cenário demonstrativo — resultado esperado, não uma execução desta sessão”**. Pode explicar tanto as APIs quanto processamento Medallion, regras, evidência e confirmação financeira. Os tipos de bloco e sua legenda impedem confundir uma função/regra com uma chamada HTTP. Abrir, selecionar, ampliar, fechar ou exportar cenários não altera o Fluxo atual nem realiza uma operação bancária.

O PDF será gráfico e vetorial, com setas, responsáveis, condições e resultados; não será uma impressão de uma lista de endpoints, uma captura rolável da tela ou um diagrama único reduzido até ficar ilegível.

## 2. Requisitos e precedência

| ID | Requisito | Aceite |
| --- | --- | --- |
| RF-51 | Acrescentar uma opção em Ferramentas, com seleção de cenários, visualização gráfica ampliada e legenda. Preservar as cinco opções existentes e o divisor antes de Resetar Demo. | CA-51 |
| RF-52 | Explicar jornadas por perfil/modalidade, exibindo responsabilidade, chamadas em ordem causal, regras, condições, dados, resultado esperado e ponto de interrupção. Vincular a contratos e política versionados, exclusivamente com dados fictícios. | CA-52 |
| RF-53 | Exportar um ou vários cenários selecionados para PDF vetorial, integralmente em paisagem, com paginação legível, continuidade de setas e contexto suficiente para leitura independente da aplicação. | CA-53 |
| RNF-23 | PDF A3 paisagem por padrão, texto mínimo de 11pt, fontes locais incorporadas, sem cortes/sobreposições ou redução automática abaixo do mínimo. Jornadas extensas ganham páginas adicionais. | CA-53 |
| RNF-24 | A ferramenta é somente leitura: não cria/consome simulações, contratos, Pix, preferências, notificações ou evidências regulatórias; não muda conta/tela/Fluxo. Sem dados reais, credenciais ou dependência de assets externos. | CA-51/52/53 |
| RNF-25 | Módulo de documentação sem tabelas; consome contratos e avaliação didática do proprietário Motor por HTTP. Reutiliza a mesma regra de decisão, sem implementar um segundo motor no gerador de diagramas. | CA-52/53 |

Este CHG **não substitui RF-48**: a nova ferramenta é uma documentação gráfica de cenários, separada do trace real. Não muda critérios de crédito, auditoria, propriedade das tabelas, API pública financeira ou dimensões/fontes do simulador.

## 3. Experiência em Ferramentas

1. Menu com a nova opção **Fluxogramas por cenário**, ícone azul coerente com o sistema visual. Resetar Demo continua por último, separado por divisor.
2. Janela ampla, com título, explicação da projeção didática e catálogo agrupado por assunto. Seleção individual ou “Todos”; cada cenário informa perfil, modalidade, pré-condições e objetivo.
3. Visualização SVG local de uma jornada por vez, com zoom e deslocamento, ajuste da visualização e navegação entre páginas do diagrama. Texto com contraste adequado; cores acompanhadas por rótulos/símbolos, sem depender somente da cor.
4. Botão **Baixar PDF paisagem**, habilitado quando existe seleção válida. Informar quantidade de cenários/páginas e o tamanho A3 paisagem antes do download.
5. Estado de carregamento, erro com nova tentativa e fechamento por botão/Escape. Foco inicial e devolução ao acionador; uso por teclado. A seleção e o download não simulam cliques no smartphone.

O app permanece com seus recursos inline/base64 e URLs relativas ao prefixo Colab. A prévia SVG é construída com o modelo do servidor e conteúdo escapado; não insere HTML arbitrário nem depende de CDN, Mermaid externo ou serviço de geração de PDF.

## 4. Catálogo inicial

Os valores abaixo são **premissas fictícias declaradas** de cada cenário, não uma fotografia da conta ativa. A política vigente e as condições da modalidade determinam o resultado. Variações de conta fora do seed são identificadas como variações didáticas e nunca gravadas no SQLite.

| Cenário | História e explicação obrigatória |
| --- | --- |
| SC-01 — Entrada | Entrada na conta, consulta do contexto e preferências; distinguir bootstrap técnico de uma ação de entrada. |
| SC-02 — Devedor solicita crédito | Carlos/ACC-01, renda R$4.000, parcelas R$1.800 e atraso SCR45dias; autorização de fontes, consolidação, vulnerabilidade ALTA, simulação200/NEGADO, sem concessão. Não desenhar fit/pro-forma como executados se houve interrupção anterior. |
| SC-03 — Bom pagador contrata | Mariana/ACC-02, renda R$6.000, parcelas R$600; cotação R$1.000/12meses, aprovação, nova avaliação ao contratar, commit único, idempotência e consulta de parcelas. |
| SC-04 — Alerta de adequação | Pedro/ACC-03, reserva elevada, Crédito pessoal com MEDIO_FIT; alerta educativo e necessidade de ciência antes de contratar. Mostrar o ramo sem ciência422 e o ramo com ciência. |
| SC-05 — Limite prospectivo | Pedro tenta R$100.000/12meses; Antes→Depois, parcela máxima segura e simulação200/NEGADO por pro-forma. O valor da margem vem da política/avaliação didática, não de constante copiada no PDF. |
| SC-06 — Dívida no Sicoob | Mariana assume R$24.000/12meses a0% fictício; API externa→Operações, nova revisão, OF/SCR/deduplicação, parcelas R$2.600 e risco ALTA nas premissas de referência. Diferenciar nova simulação200/NEGADO de efetivar proposta anterior422. |
| SC-07 — Oferta sem opt-in | Oferta ativa de modalidade recusada; Consentimentos nega, API pública403 e cadeia interrompida antes de obter dados financeiros/motor desnecessários. |
| SC-08 — Oferta autorizada | Opt-in não garante elegibilidade: ramo permitido para risco adequado e ramo403 para vulnerabilidade/fit incompatível, sem notificação proibida. |
| SC-09 — Pix com saldo | Chave fictícia, identificação, confirmação do recebedor, saldo e comando financeiro atômico; insuficiência422 sem débito parcial; repetição da mesma chave sem duplicação. |
| SC-10 — Pix com crédito | Opt-in específico/carência/fontes, avaliação, simulação vinculada à consulta/valor, revalidação e pagamento com contrato/parcelas/consumo na mesma transação. |
| SC-11 — Crédito omitido no Pix | Falta de autorização ou carência ativa omite a forma crédito, preservando saldo. Tentativa direta de crédito exige autorização e retorna403 quando recusada. |
| SC-12 — Fontes recusadas/indisponíveis | Autorização ausente403 interrompe antes das fontes. Com autorização, falha de uma fonte503 impede tratar Gold parcial como completa e impede concessão. Distinguir falha de transporte de negativa financeira. |
| SC-13 — Vulnerabilidade moderada | Variação didática com comprometimento entre30% e35%; somente modalidades permitidas pela política, com pro-forma ainda obrigatória. Mostrar Consignado/Saque FGTS e uma modalidade incompatível conforme parâmetros ativos. |

O catálogo identifica modalidades aplicáveis: as sete modalidades estarão representadas e poderão parametrizar os cenários compatíveis. Cenários cuja explicação depende especificamente de Crédito pessoal, Pix ou modalidade de menor custo mantêm essa restrição explícita. Valores/prazos padrão devem respeitar o cadastro de produtos vigente; a interface não fornece renda/risco arbitrários ao motor de concessão.

## 5. Modelo gráfico e conteúdo

Modelo canônico `CenarioGraficoDTO`, usado pela prévia e pelo PDF:

- Identificação/versão do cenário e catálogo, título, objetivo, perfil fictício, modalidade, valores/prazos e pré-condições.
- Versões da aplicação/contratos/política/produto/fit/semântica, instante UTC da geração, modo demonstração e indicação de que as fontes bancárias são simuladas.
- Nós com ID, tipo (`ATOR`, `HTTP`, `PROCESSAMENTO`, `DECISAO`, `PERSISTENCIA`, `RESULTADO`), responsável, texto, endpoint/método quando HTTP e resultado esperado quando aplicável.
- Arestas com origem/destino/condição; ligações de continuidade e identificação da página quando ultrapassam uma página.
- Indicadores separados para sucesso de transporte e decisão de negócio. **HTTP200 não significa crédito aprovado**; status esperados aparecem como “HTTP esperado”, sem tempos ou call_ids inventados.
- Premissas, métricas Antes→Depois, justificativas e referências RF/CA/contrato. Apenas regras realmente avaliadas no ramo projetado são marcadas como executadas; alternativas são identificadas como condicionais.

Não incluir correlação, evidencia_id, hash ou duração fabricados para parecer uma operação realizada. Um bloco de auditoria explica o registro de cinco anos esperado naquela ação, mas não afirma que uma evidência foi criada ao gerar o material.

Cada fluxo explica onde começa e termina a transação financeira e o que fica fora dela. Incluir parada de consentimento, cache sem novas fontes, revalidação, status e os ramos relevantes de indisponibilidade, rollback e confirmação por recibo após resposta perdida.

## 6. Arquitetura, dados e motor

Proposta de módulo `app/modules/documentacao/`, com router, schemas, serviço, clientes HTTP e composição de diagramas; **sem repository ou tabela**. O manifesto de owners ganhará esse proprietário sem tabelas somente após aprovação. O renderer PDF fica junto dessa responsabilidade, utilizando infraestrutura de arquivos temporários/response quando necessária.

O proprietário Motor recebe uma operação **didática somente leitura**, que aceita IDs do catálogo fictício/modalidade compatível. Ele fornece decisões/cotações de referência usando suas regras/produtos/fit e a mesma implementação de decisão existente. As premissas dos cenários são fixtures controladas pelo servidor. Não consultar tabelas de outro dono, não aceitar uma flag/renda livre do browser como aprovação e não criar simulação operacional.

A ferramenta consome essa avaliação e o inventário versionado de contratos por HTTP para compor o grafo. Não importa a implementação/repository do Motor, não copia a árvore de decisão para o frontend e não chama os endpoints financeiros de simular/contratar/Pix/Sicoob para produzir um PDF. A coordenação didática não concede privilégios utilizáveis no fluxo financeiro regular.

Fixtures de cenário são arquivos do código, 100% fictícios; não derivar premissas de evidências de auditoria nem de `material-apoio/`. Não há mudança de DDL, migração, dados de sessão ou política financeira. A classificação técnica do servidor impede auditar consultas/exports como ações regulatórias. Os HTTPs técnicos da ferramenta têm interação própria de inspeção; não substituem o Fluxo atual do apresentador.

## 7. Contratos propostos

| Método/rota | Entrada e saída |
| --- | --- |
| GET `/api/v1/documentacao/cenarios` | Envelope padrão com catálogo, versões, premissas, modalidades compatíveis e indicações de projeção. Consulta técnica. |
| GET `/api/v1/documentacao/cenarios/{cenario_id}/fluxograma?modalidade=...` | Envelope com `CenarioGraficoDTO` e páginas/nós/arestas para a prévia. Sem efeitos bancários. |
| POST `/api/v1/documentacao/cenarios/pdf` | Corpo tipado `{cenario_ids:[...], modalidades:{...}, formato_pagina:"A3_PAISAGEM"}` com lista limitada ao catálogo.200 `application/pdf`; `Content-Disposition: attachment`; `Cache-Control: no-store`. Falhas usam envelope JSON, sem retornar PDF parcial. |
| POST `/api/v1/motor/cenarios/avaliar` | Contexto interno autorizado ao serviço Documentação; IDs/parametrização do catálogo, resultado didático tipado com versões/cotação/trilha/métricas. Somente leitura; não pode ser usado como comprovante para efetivar operação financeira. |

IDs desconhecidos404; seleção vazia/incompatível422; versão solicitada ausente409; dependência/renderização indisponível503. Não exigir Idempotency-Key para gerar documentação somente leitura. Limitar seleção ao catálogo, sem caminhos/HTML/SVG/SQL fornecidos pelo usuário. Usar o mesmo destino TCP/credencial efêmera/orçamento do CHG-12 para a dependência Motor; descrever no OpenAPI tanto o conteúdo binário200 quanto erros JSON.

O endpoint didático deve ser distinguido do endpoint financeiro pelo contexto e pelo tipo de comprovante. Operações Bancárias continua aceitando exclusivamente avaliações financeiras originadas no contrato regular; um comprovante educacional não pode efetivar contrato ou Pix.

## 8. PDF e execução local/Colab

Proposta: **ReportLab**, com versão compatível a fixar/verificar na implementação aprovada. Geração Python no servidor, sem browser headless, instalação de Graphviz, chamada a serviço externo ou download de fontes durante a exportação. A dependência adicional será declarada/fixada em `requirements.txt` e instalada pela primeira célula do notebook existente.

O layout compartilhado organiza nós/arestas por página. Prévia SVG e PDF consomem o mesmo modelo de conteúdo/posicionamento. Cabeçalho com cenário/perfil/premissas; rodapé com página/total, versão e “dados fictícios / integrações simuladas / resultado esperado”. Sumário e legenda na exportação de vários cenários. O PDF incorpora a fonte local licenciada e desenha símbolos vetoriais; não depender de emojis ausentes na fonte.

Todas as páginas, inclusive sumário/legenda, devem ter `MediaBox` com largura maior que altura, formato A3 paisagem. Medir texto antes de desenhar; quebrar endpoints e rótulos longos em linhas, aumentar o bloco ou distribuir em páginas. Respeitar fonte mínima11pt, margens, setas sem atravessar textos e ligações de continuidade inequívocas. Não prometer que qualquer fluxo cabe em uma única página.

Gerar bytes em memória ou temporário controlado, sem publicar diretório de arquivos nem guardar o PDF no SQLite. Download por `fetch` relativo/blob com nome previsível e revogação da object URL após uso. Sem pop-up obrigatório e sem afetar o servidor da porta8000. Falha mostra mensagem e permite tentar novamente; a sessão financeira permanece intacta.

## 9. BDD para aprovação

| ID | Dado | Quando | Então |
| --- | --- | --- | --- |
| CHG13-CA-01 | Ferramentas com cinco ações existentes | Abrir o menu e a nova opção | Exibir seis opções, manter Resetar Demo ao final/divisor, abrir ferramenta acessível e preservar o Fluxo/conta/tela. |
| CHG13-CA-02 | Catálogo exclusivamente fictício e versionado | Consultar cenários/perfis/modalidades | Disponibilizar os13 cenários, as sete modalidades nos casos compatíveis e pré-condições explícitas, sem dados reais ou chamadas financeiras. |
| CHG13-CA-03 | Devedor com fontes autorizadas | Abrir SC-02 | Mostrar cadeia de APIs e vulnerabilidade, HTTP esperado200/NEGADO e interrupção antes de concessão; não marcar fit/pro-forma não executados como concluídos. |
| CHG13-CA-04 | Mariana, Pedro e variação moderada | Visualizar SC-03/04/05/13 | Reproduzir aprovação, ciência de alerta, pro-forma e restrição moderada conforme mesma política/fit/cálculo usados pelo Motor, incluindo Antes→Depois. |
| CHG13-CA-05 | Cenários de Sicoob e ofertas | Abrir SC-06/07/08 | Explicar revisão/OF/SCR/dedupe/revalidação e opt-in antes de dependências proibidas; distinguir simulação200/NEGADO, efetivação422 e oferta403. |
| CHG13-CA-06 | Cenários Pix e fontes | Abrir SC-09/10/11/12 | Mostrar confirmação/vínculo de consulta, crédito condicional, atomicidade e saldo preservado, ausência/carência e falha de fontes, com estados de transporte e negócio separados. |
| CHG13-CA-07 | Sessão com saldos, preferências e evidências existentes | Navegar, gerar prévias e baixar PDFs; tentar usar avaliação didática como financeira | Não alterar tabelas operacionais/evidências/notificações nem o Fluxo atual; recusar o uso do comprovante educacional para efetivação. |
| CHG13-CA-08 | Um, vários ou todos os cenários e texto extenso | Baixar PDF | Obter PDF vetorial integralmente A3 paisagem, conteúdo completo, texto≥11pt, fonte incorporada, paginação/continuidade e legenda; sem cortes/sobreposição. |
| CHG13-CA-09 | Mesmo cenário/versões e valores | Comparar prévia e PDF | Encontrar os mesmos nós, arestas, condições, APIs e resultados esperados, sem call_ids/tempos/evidências inventados. |
| CHG13-CA-10 | IDs/seleção/versão inválidos ou dependência indisponível | Consultar/exportar | Retornar404/422/409/503 tipados conforme contrato; preservar sessão e permitir nova tentativa, sem download parcial ou vazamento de caminho/segredo. |
| CHG13-CA-11 | App local e sob proxy com prefixo equivalente ao Colab | Usar teclado, zoom, Escape e download | Operar com URLs relativas/recursos locais, foco restaurado e PDF correto; manter uma aplicação/porta e notebook enxuto. Colab real só é declarado validado se executado. |
| CHG13-CA-12 | API/regra evoluída e catálogo não sincronizado | Rodar verificação de referências e jornadas em banco temporário | Detectar divergência de rota/ordem/resultado. Comparar cenários com execuções reais isoladas nos testes, sem usar concessões reais na geração do material. |

## 10. Tarefas e rastreabilidade

- [x] **T-120** — Documentar CHG-13, catálogo, arquitetura/contratos, BDD e sincronizar cinco artefatos-base. Somente SDD.
- [x] **T-121** — Obter aprovação explícita deste CHG antes de código/dependência/testes/notebook. Depende de T-120.
- [x] **T-122** — Definir catálogo/DTOs/premissas/versionamento e mapa de contratos, com referência aos13 cenários e às sete modalidades. RF-52; RNF-24/25.
- [x] **T-123** — Criar avaliação didática no proprietário Motor reutilizando a regra e bloqueando comprovante didático na efetivação financeira. RF-52; RNF-25.
- [x] **T-124** — Compor grafo/páginas/layout e prévia SVG com nós/arestas/condições e continuidade legível. RF-51/52; RNF-23.
- [x] **T-125** — Fixar ReportLab, implementar renderer/download PDF paisagem vetorial, fonte incorporada e medições/paginação. RF-53; RNF-23/24.
- [x] **T-126** — Integrar opção/modal/seleção/zoom/teclado/Escape/erros sem alterar Fluxo ou jornada financeira. RF-51; RNF-24.
- [x] **T-127** — Sincronizar OpenAPI/exemplos, propriedade sem tabelas, guias e notebook/dependência, preservando loopback/porta única. RF-51…53; RNF-25.
- [x] **T-128** — Executar12 BDD, paridade com jornadas temporárias, regressão financeira/visual e invariância de dados; renderizar/inspecionar todas as páginas PDF antes da entrega. CA-51…53.
- [x] **T-129** — Registrar evidências, formatos/versões e limitações local/Colab; entregar prévia/PDFs de exemplo exclusivamente fictícios. Sem publicação não solicitada.

| Requisito | BDD principais | Tarefas |
| --- | --- | --- |
| RF-51 / CA-51 | CHG13-CA-01/07/10/11 | T-124/126/127/128 |
| RF-52 / CA-52 | CHG13-CA-02…07/09/12 | T-122/123/124/127/128 |
| RF-53 / CA-53 | CHG13-CA-07…11 | T-124/125/127/128/129 |
| RNF-23/24/25 | CHG13-CA-02/07…12 | T-122…T-129 |

**Gate cumprido:** aprovação explícita “aprovo” em 25/12/2026, antes da implementação, conforme AGENTS.md §1.4. Não alterar a Constituição. Validação CHG-13 concluída:12 BDD e155 testes distintos aprovados no consolidado. Ver `validation/chg13.md`.

## Aprovação registrada

Em 25/12/2026, o usuário respondeu “aprovo” ao CHG-13. Implementação local autorizada, sem commit/push. Constituição preservada.

## CHG-13 — fechamento local

T-120…T-129 concluídas após aprovação explícita. **155 testes distintos aprovados no consolidado**, incluindo53 rechecagens e12 BDD finais;64 páginas PDF A3 paisagem renderizadas/inspecionadas. [Evidências](../../validation/chg13.md). Constituição/DDL preservados. Sem commit/push; Colab real e evidências das áreas não revalidados.
