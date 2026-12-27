# CHG-04 — Composição v2 e fluxo contextual em cadeia

Data: 24/12/2026 · Estado: **aprovado e implementado; 78 testes aprovados localmente; push em main confirmado em 24/12/2026**.

Aprovação do escopo completo registrada pela mensagem do usuário: “aprovo”. T-56 concluída antes de qualquer alteração da aplicação.

## Objetivo e referência

Adotar a composição indicada pelo usuário em `material-apoio/novo-layout-v2.png`, inspecionada visualmente em 1585×992. A mudança em relação ao CHG-03 é a ordem dos painéis: **Simulador → Fluxo em tempo real → Raio-X da API**. O fluxo passa ao centro e o Raio-X permanece como painel mais largo, à direita. Cabeçalho, telefone, ofertas, paleta, cards e funcionalidades aprovadas continuam como base visual.

O PNG permanece privado e ignorado; não será copiado, versionado ou usado como fundo da aplicação. Nenhuma alteração da Constituição, regra financeira ou contrato de API é proposta.

**Complemento solicitado pelo usuário durante a preparação desta proposta:** mostrar somente cards participantes da interação atual, atualizá-los em tempo real e revelar cada um com intervalo de milissegundos, produzindo um efeito em cadeia. Esse complemento integra o mesmo CHG-04, agora aprovado. A solicitação textual mais recente prevalece sobre os cards cinza não aplicáveis desenhados na referência v2.

## Requisitos

**RF-32 — Composição v2.** Organizar os três painéis conforme a nova referência, tanto na apresentação desktop quanto na ordem estrutural de leitura: simulador, fluxo e Raio-X. Preservar RF-22/23/24/29/30/31 e RNF-01/03/09/10/11/14.

**RF-33 — Fluxo exclusivo da interação atual.** Mostrar somente etapas efetivamente participantes da ação corrente. Navegação local apresenta App bancário → Ação local → Interface atualizada; não mostrar cards de API, fontes, dados, motor ou auditoria ausentes. Na ação HTTP, usar eventos reais da correlação e resultados explícitos da resposta: incluir apenas API acionada, fontes consultadas, etapas de dados executadas, nós avaliados e evidência registrada. Excluir `NAO_APLICAVEL`, `NAO_AVALIADO` e placeholders de etapas não percorridas. Uma etapa iniciada e ainda pendente pode aparecer como “Em andamento”, pois já participa, sem atribuir conclusão antecipada.

**RF-34 — Efeito em cadeia sem atrasar negócio.** Revelar o primeiro card imediatamente e os seguintes com intervalo visual padrão de **120ms**; updates de status de um card visível não repetem sua entrada. O intervalo é uma constante de apresentação, não um sleep no backend ou na chamada HTTP. Uma nova interação cancela timers/entradas pendentes da anterior e começa um fluxo novo; polling e rerender da mesma ação não reiniciam a cadeia nem duplicam cards. Respeitar `prefers-reduced-motion: reduce`, exibindo etapas sem animação ou espera artificial.

RF-33/34 substituem a lista fixa de oito cards locais e treze slots HTTP do CHG-03. As verificações antigas de quantidade de placeholders serão atualizadas explicitamente; os contratos financeiros, as evidências e a distinção local/HTTP permanecem vigentes.

| Região em 1585×992 | Alvo aproximado (x, y, largura, altura), em px |
| --- | --- |
| Simulador | 20; 78; 369; 866 |
| Fluxo em tempo real | 400; 78; 365; 866 |
| Raio-X da API | 777; 78; 789; 866 |

Manter margens próximas de 20px, intervalos de 12px, cabeçalho de 60px e proporções do CHG-03. Tolerância das bordas principais: 8px no viewport de referência, com inspeção renderizada. O telefone conserva alvo de 300×624px e posição aproximada de x58/y145. A mudança não exige refazer a tipografia nem alterar o conteúdo interno do app.

Nas larguras menores, adaptar a grade ou empilhar os painéis sem rolagem horizontal da página, sobreposição ou perda de controles. Quando empilhados, seguir **Simulador → Fluxo → Raio-X**, com ordem de leitura/teclado coerente. Ocultar o fluxo deve retirar seu espaço da grade e redistribuir a largura para os painéis restantes; a próxima interação continua reabrindo o fluxo conforme CHG-01.

## Critérios BDD

**CHG04-CA-01 — Composição desktop.** Dada a página em 1585×992 com fluxo visível; Quando abrir o login; Então exibir simulador à esquerda, fluxo ao centro e Raio-X largo à direita, dentro dos alvos/tolerância definidos, preservando cabeçalho, telefone e ofertas.

**CHG04-CA-02 — Leitura e teclado.** Dada a nova organização; Quando percorrer regiões com tecnologia assistiva ou controles com teclado; Então a ordem estrutural acompanha Simulador → Fluxo → Raio-X, sem usar somente inversão visual de CSS que contradiga a leitura do DOM.

**CHG04-CA-03 — Ocultação.** Dado o fluxo central visível; Quando ocultá-lo pelo controle ou Ferramentas; Então redistribuir os dois painéis restantes sem coluna vazia; polling técnico não o reabre, e a próxima interação local ou de API o restaura no centro.

**CHG04-CA-04 — Comportamentos preservados.** Dadas navegação local, chamadas internas/externas, histórico e crédito negado; Quando interagir após a reorganização; Então manter estados reais, correlação, árvore, stack, JSON e documentação contextual, incluindo modais ampliados, Escape, foco e snapshot, sem reexecutar operações pela visualização.

**CHG04-CA-05 — Responsividade.** Dados 1920×1080, 1585×992, 1440×900, 1280×720 e 390×844; Quando usar a página; Então manter controles legíveis e alcançáveis, sem overflow horizontal da página, com ordem Simulador → Fluxo → Raio-X no empilhamento; permitir rolagem de conteúdo extenso sem cortar dados ou reduzir fontes para encaixe.

**CHG04-CA-06 — Colab, privacidade e regressão.** Dado HTML sob prefixo de proxy; Quando carregar e validar a versão; Então manter recursos inline/no-store, URLs relativas, referência privada ausente e testes anteriores aprovados; registrar resultados reais distinguindo validação local de Colab real e sem inventar evidência de área.

**CHG04-CA-07 — Apenas participantes.** Dadas abertura de menu, consulta de regras, consolidação autorizada e crédito bloqueado; Quando cada ação ocorrer; Então navegação local terá somente seus três cards, consulta simples não terá fontes/pipeline/motor ausentes e consolidação/decisão mostrarão apenas etapas comprovadas pela correlação/resposta. Nós não avaliados após um bloqueio e pipeline não executado por uso de cache ficam ausentes; a justificativa da recusa permanece acessível no card avaliado e no JSON.

**CHG04-CA-08 — Cadência visual.** Dada uma interação com vários cards confirmados; Quando revelar a sequência; Então o primeiro aparece imediatamente e os seguintes têm espaçamento programado de 120ms, sem atrasar envio/resposta HTTP, débito/contratação, navegação ou persistência. A ordem segue a sequência observada dos eventos e, dentro da árvore, a ordem dos nós efetivamente avaliados. O efeito não representa tempo de processamento medido.

**CHG04-CA-09 — Troca de ação e polling.** Dada uma cadeia em andamento; Quando o apresentador fizer outra ação antes do último card ou selecionar uma chamada histórica; Então cancelar a cadeia anterior, limpar seu contexto e renderizar somente a nova interação/chamada selecionada. Respostas/polls tardios não repintam o fluxo atual; resultados reais podem permanecer no histórico. Repetir polling da mesma correlação atualiza estados ou acrescenta novas etapas comprovadas sem reiniciar/duplicar cards. Ocultar o fluxo cancela entradas pendentes sem reabri-lo por timer.

**CHG04-CA-10 — Movimento reduzido e acessibilidade.** Dada preferência por movimento reduzido; Quando interagir; Então apresentar imediatamente todos os cards participantes conhecidos, preservando atualização real e exclusão dos não aplicáveis. Sem essa preferência, a entrada visual não toma foco, não bloqueia cliques/teclado e não desloca o scroll da página automaticamente; estados possuem texto/ícone além da cor.

**CA-32** consolida CHG04-CA-01…06; **CA-33**, CHG04-CA-07/09; **CA-34**, CHG04-CA-08/09/10.

## Impacto técnico

- Reordenar as seções existentes em `app/static/index.html`, preservando IDs e handlers.
- Ajustar colunas/breakpoints e redistribuição com fluxo oculto em `app/static/style.css`, incluindo entrada dos cards e movimento reduzido.
- Em `app/static/app.js`, substituir a lista fixa por projeção contextual dos eventos/resultados, com identidade de interação local ou correlação HTTP e fila de apresentação cancelável. Sem novo estado de negócio.
- Identificar a API realmente acionada pela rota/origem; uma contratação direta no Sicoob não inventa passagem pela API interna Banestes. Bronze/Silver/Gold só aparecem quando percorridas; métricas consolidadas em cache não comprovam nova ingestão. A árvore usa nós realmente avaliados, e auditoria exige resultado/evento que comprove registro. Se o trace estiver indisponível, mostrar somente etapas comprovadas pelo request/response disponível, com indicação de indisponibilidade, sem completar caminho por suposição.
- Separar duração HTTP/timestamps de evidência do relógio da animação. Usar identidade monotônica da interação além da correlação para invalidar timers e callbacks antigos; renderizações/polls da mesma interação reconciliam cards existentes. Eventos duplicados de um mesmo estágio atualizam seu estado, com ordenação estável pela sequência do trace; estágios novos entram na fila uma única vez. Não reordenar o JSON nem modificar evidências para produzir o efeito.
- Atualizar as coordenadas esperadas do teste geométrico CHG-03: sua referência de ordem fica substituída pelo CHG-04 após aprovação. Preservar as verificações de tema, proporções e jornadas anteriores, acrescentando ordem estrutural, foco e ocultação na nova grade.
- Sem novos endpoints, DTOs, parâmetros, migrações, seeds ou alterações de motor/Medallion/auditoria. Documentação e JSON ampliado mantêm CHG-02. Colab continua com assets embutidos.

## Tarefas

- [x] **T-55** — Inspecionar v2, criar CHG-04 e sincronizar README/Spec/Plan/Contracts/Tasks.
- [x] **T-56** — Registrar aprovação explícita desta proposta antes do código.
- [x] **T-57** — Reordenar DOM/grade conforme v2 e adaptar fluxo oculto e responsividade. Depende de T-56.
- [x] **T-58** — Implementar fluxo contextual apenas com etapas participantes, cache/recusas e histórico correto. Depende de T-56.
- [x] **T-59** — Implementar cadeia visual de 120ms, cancelamento, reconciliação de polling e movimento reduzido. Depende de T-58.
- [x] **T-60** — Validar dez BDD, coordenadas, leitura/teclado, cinco resoluções, cadência/cancelamento e regressão integral. Depende de T-57/T-58/T-59.
- [x] **T-61** — Registrar evidências, revisar privacidade e publicar commits separados no remoto autorizado. Depende de T-60.

Commits previstos: `docs(sdd): especifique layout v2 e fluxo contextual`, `style(ui): posicione o fluxo entre simulador e raio x`, `feat(ui): mostre etapas participantes em cadeia`, `test(sdd): valide fluxo contextual e layout v2`. O gate deste incremento foi atendido pela aprovação explícita “aprovo”.

## Evidências da execução

### Correção local de clareza dos rótulos — 24/12/2026

Solicitação explícita do usuário: “Corrija”, após identificar ambiguidade entre participante e ação. Correção de apresentação de RF-33/CA-33, sem nova função: APP deve dizer **Origem · App bancário**, com descrição de participante; LOCAL deve trazer a ação realizada no título. Na abertura: **Origem · App bancário → Abertura do app → Interface atualizada**, com Login Banestes como tela exibida. Preservar chaves, correlação, quantidade de etapas, cadência e política de auditoria. Validar no cenário local existente de CHG04-CA-07, incluindo navegação posterior. Entrega restrita ao workspace; sem commit/push nesta revisão local.

Validação da correção: `tests/test_chg04.py`, **10 aprovados em 63,27s**, sem falhas/pulos; cenário local existente ampliado para verificar os rótulos de abertura e Home. `node --check app/static/app.js` e `git diff --check` aprovados; screenshot `artifacts/browser/flow-opening-labels-local.png` inspecionado. Sem alteração do backend ou da política de auditoria; CHG-05 permanece somente proposta pendente. Constituição com SHA-256 preservado. Não foi repetida a suíte integral nesta correção textual.

Implementação e regressão concluídas após aprovação: 78 aprovados, zero falhas/pulos em 232,09s. Inspeção em cinco resoluções e relógio controlado para cadência/cancelamento. [Relatório e limites](../../validation/chg04.md). Confirmação no Colab real continua pendente.
