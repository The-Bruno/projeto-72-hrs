# CHG-26 — Oito atalhos na Home, Menu com FGTS e JSON adaptativo

Data: 26/12/2026 · Estado: **aprovado explicitamente por “Aprovo”; implementado e validado localmente**.

## 1. Solicitação e diagnóstico

Reposicionar o botão azul de Menu no canto inferior direito do smartphone; mover as funcionalidades do menu para oito atalhos em duas linhas de quatro na Home, incluindo Pix e Preferências de Ofertas, mantendo Painel de Dívidas no destaque existente e somente Saque FGTS no menu. Distribuir a altura disponível entre Request e Response igualmente, permitindo que um corpo curto ocupe menos e libere espaço para o outro.

Inspeção: `screens.home()` em `app/static/js/app.js` tem apenas Pix e coloca `.fab` dentro de `.home-actions`. O CSS do CHG-21 tornou o botão estático na mesma faixa do Pix, explicando sua posição atual. `screens.menu()` contém Novidades, dívidas/preferências e acordeão Empréstimos com Todas as opções e sete modalidades. `loanRows()` também é usado fora do Menu, portanto não se deve reduzir o catálogo compartilhado a FGTS. A confirmação das preferências ainda orienta pelo caminho Menu → Novidades. No Raio-X, Request tem altura pequena delimitada e Response ocupa o restante; CHG-16/19 preservam vazio de uma linha e ocultação por presença de corpo.

Este CHG substitui a disposição da Home/Menu definida no CHG-21 e a distribuição de altura dos corpos JSON, conservando a tipografia e as jornadas funcionais. Não modifica o menu **Opções** do apresentador nem o Histórico do CHG-25.

## 2. RF-73 / CA-73 — Home com oito atalhos

Exibir exatamente oito atalhos funcionais em grade de quatro colunas e duas linhas, nesta ordem de leitura:

| Linha | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| 1 | Pix | Antecipação de crédito | Consignado | Empréstimo CLT |
| 2 | Crédito imobiliário | Crédito pessoal | Financiamento de Veículos/Bens | Preferências de Ofertas |

Pix é o primeiro; os seis produtos preservam sua ordem relativa atual. Usar ícones coerentes com as ações e nomes acessíveis completos. Permitir quebra de linha dos rótulos, sem truncamento ou redução da fonte para encaixar a grade. Não criar atalhos ilustrativos. Painel de Dívidas continua no banner próprio, fora da contagem; Saque FGTS fica fora dos oito atalhos.

Cada atalho de produto reutiliza a mesma ação de seleção da modalidade e o mesmo fluxo atual de autorização das fontes/simulação. Preferências reutiliza o carregamento/salvamento existente. Preservar retorno para Home, estado da conta, opt-ins, Pix com instrumentos separados, simulação/contratação/parcelas, regras e dados. Atualizar a orientação pós-salvamento para **Início → Preferências de Ofertas** e os guias/descrições de jornada afetados, sem deixar o caminho antigo como orientação vigente.

## 3. RF-74 / CA-74 — Botão flutuante e Menu somente com FGTS

Retirar o botão azul do alinhamento dos atalhos e ancorá-lo no canto inferior direito da área útil do smartphone, acima da navegação Android e dentro da moldura do aparelho. Preservar formato circular, cor, ícone e nome acessível Menu. O botão acompanha a área visível da Home durante a rolagem interna, sem se fixar no canto da página do navegador.

Reservar espaço ao final do conteúdo para o botão não encobrir banner, texto ou ações; não sobrepor Voltar/Home/Multitarefa. Em alturas menores, permitir a rolagem interna necessária, preservando fontes e acesso ao conteúdo.

Ao abrir o Menu, exibir somente **Saque FGTS** como opção funcional, com acesso direto à modalidade e seta de voltar. Retirar dali dívidas, preferências, seis modalidades transferidas, Todas as opções e agrupamentos Novidades/acordeão sem função remanescente. O catálogo compartilhado das sete modalidades e as telas de operações/parcelas continuam acessíveis pelos caminhos funcionais já existentes; a simplificação é do Menu da Home. Voltar retorna à Home sem execução financeira.

## 4. RF-75 / CA-75 — Altura justa entre Request e Response

1. Quando ambos os cards estiverem visíveis e seus JSONs forem extensos, dividir igualmente a altura útil disponível entre eles, com tolerância de arredondamento de pixels. Descontar cabeçalhos, endpoint, correlação, bordas e espaçamentos antes da distribuição; não deslocar esses controles para fora do painel.
2. Se um JSON couber em altura menor que sua metade, ajustar esse card ao conteúdo e disponibilizar o espaço restante ao outro. Se ambos forem curtos, ambos ficam na altura necessária, sem esticar artificialmente o conteúdo. Cabeçalhos podem ter alturas distintas em telas estreitas e entram no cálculo.
3. Se apenas um card estiver presente, ele pode usar toda a área útil necessária, até o limite disponível; quando curto, deve ajustar-se ao conteúdo. Card sem corpo continua oculto; **GET sem corpo não ganha Request**. JSON vazio efetivamente capturado preserva o corpo de uma linha do CHG-16.
4. Preservar JSON completo, syntax highlighting, fontes, scroll interno vertical/horizontal quando necessário, botões de ampliação e popup. A distribuição deve se atualizar ao selecionar chamada/histórico, receber outra resposta, ocultar/exibir card, limpar/resetar, redimensionar painel/viewport e terminar o carregamento das fontes.
5. Nas menores alturas, garantir cabeçalhos/controles acessíveis e permitir a rolagem prevista pelos breakpoints, sem cortar conteúdo ou reduzir fonte. A divisão refere-se ao espaço útil do Raio-X, não a metade de toda a página. A política deve funcionar em três, duas ou uma coluna, inclusive no proxy do Colab.

## 5. RNF-31 — Legibilidade, navegação e compatibilidade

Preservar tamanhos de fonte, legibilidade e navegação por teclado/nomes acessíveis. Manter grade 4×2 dentro do smartphone de largura atual; ajustar espaçamento e quebra de rótulos, sem encolher letras. Preservar o fundo/topo da Home, saldo, banner de dívidas, demais telas e navegação Android. Manter responsividade CHG-18, Flow causal CHG-24, isolamento das inspeções e Opções/Histórico CHG-25.

Recursos continuam inline/no-store, fetch relativo, uma porta e nenhuma dependência nova. Sem publicação nesta rodada. Constituição e materiais privados preservados.

## 6. Plano técnico após aprovação

1. Preservar baseline de HTML/JS/CSS/manifests e capturas Home/Menu/Raio-X. Inventariar testes/descrições que dependem de Novidades/acordeão ou das alturas antigas; manter fixtures históricas independentes.
2. Definir a lista dos oito atalhos da Home e reutilizar os despachantes atuais de Pix, preferências e `data-product`; manter as sete modalidades no catálogo compartilhado. Retirar o FAB da faixa de atalhos, ancorando-o na área visível do aparelho e reservando espaço de conteúdo.
3. Simplificar `screens.menu()` para a ação direta Saque FGTS; manter cabeçalho branco/Voltar. Atualizar confirmação de preferências e orientações vigentes de navegação, inclusive descrição de cenário quando aplicável.
4. Implementar distribuição de altura por demanda natural dos cards: repartir igualmente o orçamento disponível, limitar cada card curto à necessidade real e redistribuir a sobra ao card longo. Considerar cabeçalhos/paddings/bordas, corpo vazio e cards ocultos. Recalcular após renderização/seleção/resize/fontes, evitando ciclos de observação ou alterações no payload. Preferir CSS quando suficiente; usar medição local apenas onde necessária.
5. Criar BDD de grade/jornadas/FAB/Menu e casos de altura; adaptar somente expectativas superadas dos testes antigos. Validar geometria/fontes, integridade, proxy/no-store e regressão afetada de navegação, consentimentos, produtos, Pix, histórico, ampliação e Fluxo.
6. Sincronizar resultados e tarefas para entrega local. Separar os registros SDD e implementação caso haja versionamento autorizado em rodada posterior.

Arquivos prováveis: `app/static/js/app.js`, `app/static/css/style.css`, eventual estrutura em `app/templates/index.html`, descrições de cenários/guia afetadas, testes/manifests e documentação. Identificar mudanças adicionais de descrição antes de executá-las; nenhuma alteração de regra financeira.

## 7. Contratos e banco

Sem novas rotas, campos, status, tabelas, migrações ou chamadas entre serviços. OpenAPI 3.0.3/60 caminhos e sete modalidades permanecem. Os atalhos usam as ações/API existentes com as mesmas autorizações, recusas e contratos. Navegação local não inventa cards HTTP nem evidências regulatórias. Layout dos JSONs e consulta do histórico não reenviam operações nem alteram o Fluxo.

Nenhuma modificação da Constituição, de AGENTS.md ou de material-apoio/. O único banco SQLite, auditoria de cinco anos e notebook Colab permanecem.

## 8. BDD — Dado / Quando / Então

1. **CA73-01 — Grade completa.** Dada a Home das três contas, quando exibi-la, então mostrar exatamente os oito atalhos da tabela, em duas linhas de quatro, com nomes completos e ícones, sem FGTS/dívidas na grade; o banner de dívidas permanece separado e funcional.
2. **CA73-02 — Destinos funcionais.** Dados os oito atalhos, quando acionar Pix, preferências ou cada uma das seis modalidades, então abrir a jornada correta e preservar autorização das fontes, produto selecionado, preferências e contratos atuais; Voltar permite retornar à Home.
3. **CA73-03 — Orientação coerente.** Dado o salvamento inicial ou edição de preferências, quando concluir, então informar o novo acesso pela Home e permitir usá-lo; orientações vigentes não apontam para Novidades removidas.
4. **CA74-01 — FAB ancorado.** Dada a Home em diferentes alturas e durante rolagem interna, quando observar/acionar Menu, então o botão azul permanece no canto inferior direito útil do smartphone, acima da navegação Android, sem cobrir conteúdo/ações e sem ficar preso ao viewport do navegador.
5. **CA74-02 — Menu FGTS.** Dado o Menu, quando abri-lo, então somente Saque FGTS aparece como opção funcional; acioná-lo abre a modalidade correta com as verificações atuais, e Voltar funciona. Catálogo e parcelas das demais modalidades não são removidos.
6. **CA75-01 — Dois JSONs longos.** Dada uma chamada com Request e Response extensos, quando exibir/redimensionar o Raio-X, então distribuir igualmente a altura útil dos cards, com scroll independente e ampliação integral, preservando cabeçalhos/fontes/controles.
7. **CA75-02 — Conteúdo curto.** Dados corpos curto/longo, longo/curto e curto/curto, quando selecioná-los, então cada card curto usa apenas a altura necessária e o longo aproveita a sobra; não há corte ou espaço excessivo imposto ao curto.
8. **CA75-03 — Presença e vazio.** Dadas chamadas GET sem corpo, com corpo explicitamente vazio, sem Response, abertura inicial e reset, quando renderizar, então conservar ocultação por presença e vazio de uma linha; um card único usa a área necessária disponível sem criar o outro.
9. **CA75-04 — Histórico e ciclos de renderização.** Dadas respostas sucessivas e seleção do histórico, quando alternar corpos/tamanhos ou ampliar JSON, então atualizar alturas sem replay, auditoria extra, alteração do Fluxo ou perda do payload; reset limpa a seleção segundo CHG-25.
10. **CA73/74/75-05 — Responsividade e proxy.** Dados viewports 1920×1080, 1366×768, 1024×768, 768×1024 e 390×844 e altura reduzida, quando navegar Home/Menu/Raio-X em raiz ou proxy prefixado, então preservar fontes comparadas à baseline, grade 4×2, teclado, FAB, acesso por rolagem quando necessário, recursos inline/no-store e ausência de scroll horizontal da página.

## 9. Tarefas e aprovação

- [x] **T-229** — Inspecionar estado atual e registrar CHG-26/documentos-base antes do código.
- [x] **T-230** — Receber aprovação explícita do CHG-26, conforme AGENTS.md §1.4.
- [x] **T-231** — Preservar baseline/capturas e inventariar consumidores de navegação/altura.
- [x] **T-232** — Implementar oito atalhos 4×2 e atualizar orientação de preferências.
- [x] **T-233** — Ancorar FAB no smartphone e simplificar Menu para FGTS sem reduzir catálogo.
- [x] **T-234** — Distribuir altura Request/Response por demanda, preservando presença/vazio/inspeção.
- [x] **T-235** — Validar dez BDD, regressão afetada, fontes/geometria/teclado/proxy.
- [x] **T-236** — Sincronizar SDD, evidências/manifests e verificar integridade/privacidade.
- [x] **T-237** — Entregar resultado local e limites reais, sem publicação nesta rodada.

Dependência: proposta T-229 → aprovação T-230 → baseline T-231 → implementação T-232/233/234 → validação T-235 → evidências/entrega T-236/237. Aprovação explícita registrada antes do início da implementação.

## Refinamento de execução

A inspeção encontrou também `dados.caminho_alteracao` nas preferências retornadas pela API. Atualizar somente seu texto orientativo para Início → Preferências de Ofertas, conservando campo/schema/status e regras; manter a mesma orientação nos cenários e guias vigentes. Esse ajuste de descrição integra a coerência do CA73-03 aprovado. A previsão de ausência de mudança de backend refere-se às regras/arquitetura, não à preservação de um caminho de navegação desatualizado.

## Resultado local

103 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os dez BDD novos; sem pendências de falha, erro ou pulo. [Relatório de BDD, capturas e limites](../../validation/chg26.md). T-229…T-237 concluídas. Home 4×2, FAB em faixa reservada acima do Android, Menu somente FGTS e cards JSON dimensionados por demanda implementados. Na referência 1920×1080, os atalhos e o banner estão visíveis sem reduzir fontes; alturas menores preservam acesso por rolagem interna. Constituição e 33 fixtures históricas intactas; sem commit/push/publicação.
