# CHG-25 — Histórico da sessão no menu Opções

Data: 26/12/2026 · Estado: **aprovado explicitamente por “sim” em 26/12/2026; implementado e validado localmente**.

Solicitação: mover o Histórico da sessão para dentro do menu atualmente chamado Ferramentas e renomear esse menu para **Opções**.

## 1. Diagnóstico e objetivo

Hoje `app/templates/index.html` contém o menu superior Ferramentas com seis ações e, abaixo do Response, um bloco `.history` com o botão `#open-history` e o contador `#history-count`. Esse botão abre o popup `#history-dialog`; o JavaScript mantém uma lista local de até200 chamadas e captura um snapshot ao abrir. Selecionar uma chamada inspeciona seu Request/Response sem reenviar a operação.

O objetivo é concentrar esse acesso no menu superior e liberar o espaço ocupado pelo histórico no Raio-X. Preservar o popup e seu comportamento de consulta. Este CHG substitui apenas a posição/apresentação do acionador prevista no CHG-16, a localização do acesso nos CHGs posteriores e o rótulo Ferramentas. CHG-24 e os registros de validação anteriores continuam históricos.

## 2. RF-71 / CA-71 — Histórico dentro do menu

1. Retirar o botão e seu contêiner/separador do rodapé do Raio-X. O Histórico da sessão passa a ser a primeira opção do menu superior, com ícone de relógio e a mesma aparência dos demais itens. Manter apenas um acionador e um popup, sem duplicação de IDs.
2. Conservar o contador de chamadas junto ao item do menu, inclusive zero chamadas. O contador atualiza com a lista local como hoje; não adicionar chamadas HTTP para consultá-lo. O acesso permanece habilitado quando vazio e abre a mensagem existente de ausência de chamadas.
3. Abrir o mesmo popup de Histórico da sessão e fechar o menu suspenso durante sua exibição. Preservar snapshot estável, ordem/limite atuais, lista rolável, seleção da chamada, Request/Response completos e fechamento por ×/Escape.
4. Ao fechar o popup, devolver o foco a um controle visível: reabrir Opções e focar seu item Histórico da sessão, em coerência com o retorno da ferramenta de cenários. Se outro modal estiver ativo, não reabrir o menu nem roubar o foco. Eventos de fechamento atrasados não podem afetar um popup recém-aberto.
5. Abrir/fechar/selecionar histórico é inspeção local: não reexecuta APIs, não cria auditoria, não limpa/substitui o Fluxo e não altera chamadas ou conectores causais. Respostas novas podem atualizar a lista corrente/contador, mas não substituir o snapshot aberto. Reset bem-sucedido continua limpando histórico/seleção conforme o comportamento atual.
6. Manter o texto técnico de correlação existente separado do histórico; a solicitação não o remove. Request/Response podem aproveitar o espaço liberado pelo bloco antigo, respeitando as regras de ocultação/altura e rolagem atuais.

## 3. RF-72 / CA-72 — Renomear Ferramentas para Opções

1. Trocar o texto do acionador superior para **Opções** e o nome acessível da navegação para **Opções da apresentação**. Atualizar demais textos acessíveis da interface relacionados a esse menu quando necessário, preservando o significado dos botões de fechar seus popups.
2. Menu com sete ações, nesta ordem: Histórico da sessão, Camada Semântica, Regras do Motor, Auditoria 5 Anos, Fluxogramas por cenário, OpenAPI /docs e Resetar Demo.
3. Preservar as seis ações existentes, os ícones azuis, a abertura segura de /docs e o divisor antes de Resetar Demo. Não alterar finalidades, regras, dados ou chamadas de nenhuma delas. Classes internas como `.tools` podem ser mantidas: o pedido trata o nome exibido e acessível, sem exigir renomeação de identificadores técnicos.

## 4. RNF-30 — Apresentação e acessibilidade

Usar o padrão tipográfico dos itens do menu (incluindo a adaptação móvel existente) para o novo item, com contador secundário que não comprima/oculte o título. Preservar fontes do restante da página, marca/dobra verde, colunas, smartphone, cards do Fluxo e JSON. Menu limitado ao viewport com rolagem interna quando necessário; sem scroll horizontal ou sobreposição entre título/contador.

Preservar abertura por teclado, área acionável, nome acessível Histórico da sessão, aria-haspopup/aria-controls do popup, Escape, foco e navegação por Tab. O botão movido não pode continuar recebendo foco quando oculto no menu fechado. Sem nova dependência ou recurso externo; CSS/JS/imagens continuam inline/no-store e URLs relativas ao proxy Colab.

## 5. Plano técnico após aprovação

1. Preservar baseline de HTML/JS/CSS/manifests e capturas da página/menu/popup. Inventariar os testes que clicam diretamente em `#open-history`, esperam seis itens ou procuram Ferramentas por texto.
2. Mover o botão para o `nav` superior, preservando IDs úteis do acionador/contador e usando a estrutura visual comum dos itens. Remover apenas o bloco/separador antigo e estilos exclusivos sem consumidores; manter `#correlation`.
3. Reutilizar `openHistory`/snapshot/seleção. Fechar o menu ao abrir o popup e ajustar a devolução de foco para tornar o item de retorno visível, com proteção para outros modais/fechamentos tardios. Não encaminhar o histórico ao carregamento remoto genérico de ferramentas.
4. Alterar os rótulos visíveis/acessíveis do menu para Opções; preservar classes internas e as seis ações. Adaptar o espaço do contador e a área liberada no Raio-X sem reduzir fontes ou mudar a política dos cards.
5. Atualizar somente expectativas superadas e manifesto incremental, conservando fixtures históricas. Validar cinco BDD e regressão afetada de menu/histórico/foco/reset/inspeção/Fluxo/JSON/inline, com screenshots em tamanhos representativos.
6. Sincronizar SDD, evidências e limites reais para entrega local. Sem publicação nesta rodada.

## 6. Contratos e banco

Nenhuma rota, campo de envelope, status, chamada entre serviços, schema, tabela ou migração novos. O histórico é a mesma coleção local da sessão, não a tabela de auditoria de cinco anos. Preservados OpenAPI3.0.3/60 caminhos, consentimentos, instrumentos Pix, regras de crédito, dados Medallion/semânticos, auditoria/idempotência e conectores do CHG-24.

Arquivos previstos após aprovação: `app/templates/index.html`, `app/static/js/app.js`, `app/static/css/style.css`, `app/static/js/cenarios.js` (proteção do retorno de foco entre modais), testes/manifests e documentação pertinente. Sem alteração da Constituição ou inclusão de arquivos privados. AGENTS.md e material-apoio/ permanecem ignorados.

## 7. BDD — Dado / Quando / Então

1. **CA71-01 — Posição e popup.** Dada a página inicial sem chamadas ou com chamadas capturadas, quando abrir Opções e clicar em Histórico da sessão, então o acesso existe somente no menu, com contador coerente, o menu fecha e o mesmo popup mostra o estado vazio ou a lista correspondente; não sobra o bloco/separador antigo no Raio-X.
2. **CA71-02 — Inspeção sem execução.** Dada uma interação real com Request/Response e Fluxo causal, quando abrir o histórico e selecionar uma chamada, então inspecionar o snapshot completo sem novo HTTP, auditoria, replay, alteração da interação ou de seus cards/arestas. Chegada de nova resposta não modifica os itens do popup já aberto.
3. **CA71-03 — Foco e ciclo de vida.** Dado o popup aberto, quando fechar por ×/Escape ou selecionar um registro, então retornar ao item Histórico visível em Opções; com outro modal ativo, não reabrir/roubar foco. Reabertura rápida e reset confirmado preservam o gerenciamento de geração, limpeza e ausência de referência antiga.
4. **CA72-01 — Nome e ações.** Dado o cabeçalho em desktop ou celular, quando navegar por mouse/teclado, então exibir Opções e Opções da apresentação, sete ações na ordem definida, todas funcionais, com divisor antes de Resetar Demo e sem o antigo rótulo Ferramentas no acionador.
5. **CA72-02 — Layout e contratos.** Dados viewports1920×1080,1366×768,1024×768,768×1024 e390×844, inclusive proxy prefixado, quando abrir menu/histórico e ampliar/selecionar JSON, então manter menu/contador/popup acessíveis sem corte/scroll horizontal, fontes e conectores preservados, uso do espaço liberado e recursos inline/no-store; contratos/SQLite inalterados.

## 8. Tarefas e aprovação

- [x] **T-221** — Inspecionar menu/histórico/foco e criar CHG-25 com documentos-base sincronizados antes do código.
- [x] **T-222** — Receber aprovação explícita do CHG-25 antes de implementar (AGENTS.md §1.4).
- [x] **T-223** — Preservar baseline/capturas e inventariar consumidores/testes afetados.
- [x] **T-224** — Mover histórico/contador para o menu e adaptar abertura/foco/estilos sem alterar snapshot ou Fluxo.
- [x] **T-225** — Renomear o menu e nomes acessíveis para Opções, preservando as seis ações/divisor.
- [x] **T-226** — Validar cinco BDD, regressão afetada, fontes/geometria/capturas e contratos/inline.
- [x] **T-227** — Sincronizar resultados/manifests/evidências; conferir integridade, privacidade e Constituição.
- [x] **T-228** — Entregar localmente com limites reais, sem commit/push/publicação nesta rodada.

Dependência: T-221 → aprovação T-222 → baseline T-223 → T-224/225 → validação T-226 → evidências/entrega T-227/228. Aprovação explícita registrada antes do código; execução local concluída e validada.

## Refinamento de execução — CA71-03 aprovado

A inspeção detalhada encontrou que o reset anterior ocultava a seleção, mas conservava a coleção local de chamadas. Para cumprir a limpeza da sessão prevista no CA71-03 aprovado, limpar coleção/contador/deduplicação somente após reset confirmado com sucesso e ignorar respostas tardias identificadas como pertencentes à sessão anterior. Reset cancelado/falho preserva o histórico. Isso não apaga auditoria ou sessões no SQLite. Também proteger o fechamento atrasado do popup de cenários para não reabrir o menu ou tirar o foco do Histórico já aberto, dentro do ciclo de vida aprovado para os modais.

Após devolver foco ao item Histórico, clicar ou mover o foco para um controle fora de Opções fecha o menu, sem criar requisição ou ação no Fluxo. Para acionar um controle fisicamente coberto pelo menu, fechá-lo pelo acionador Opções primeiro; os testes de inspeção passam a seguir essa navegação explícita.

## Resultado local

244 testes distintos aprovados no consolidado integral/rechecagem, incluindo os cinco BDD novos; sem pendências de falha, erro ou pulo. [Relatório, BDD e limites](../../validation/chg25.md). Inspeção visual das capturas desktop/móvel concluída; HTML servido localmente com Opções e histórico único no menu. Constituição, backend, banco, dependências, notebook e 30 fixtures históricas preservados. Sem commit/push/publicação nesta rodada.
