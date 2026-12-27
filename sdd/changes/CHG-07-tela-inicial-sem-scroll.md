# CHG-07 — Tela inicial ajustada à janela, sem rolagem da página

Data: 24/12/2026 · Estado: **implementado e validado localmente; sem commit/push**.

Aprovação registrada antes do código em 24/12/2026: o usuário respondeu **“aprovo”** à proposta CHG-07. T-78 concluída; autorização para executar T-79…T-82 localmente, sem commit/push.

## Objetivo e diagnóstico

Atender ao pedido de apresentar a tela inicial inteira em um monitor de 24 polegadas. A referência de dimensionamento será a área útil do navegador em pixels CSS, considerando barras do navegador, escala do Windows e zoom. A diagonal física não determina essa área.

O CSS atual impõe aos painéis altura mínima de 866px, além de cabeçalho de 60px e espaçamento vertical de 66px. Em larguras de até 1320px, o Raio-X ocupa uma segunda linha. Essas duas regras explicam a rolagem em janelas desktop menores que a referência visual de 1585×992.

## Requisitos e limites

**RF-38 — Tela inicial inteira no desktop.** Em uma área útil a partir de 1280×640 pixels CSS, a abertura/reabertura do login deverá mostrar cabeçalho, smartphone completo, cinco disparadores de ofertas, Fluxo em tempo real, Raio-X da API, Rastro da Stack e acesso ao Histórico da sessão sem rolagem vertical ou horizontal da página. Manter a ordem Simulador → Fluxo → Raio-X, com maior área para o Raio-X. Ocultar o Fluxo redistribui o espaço sem criar rolagem da página.

**RNF-16 — Dimensionamento adaptativo e conteúdo acessível.** Calcular a altura útil a partir do viewport; reduzir espaçamentos, títulos e dimensões do smartphone conforme largura e altura disponíveis, preservando sua proporção e legibilidade. Não usar zoom/transformação global nem ocultar excedentes da página para simular o aceite. Preservar áreas de interação de pelo menos 44px para navegação Android, Entrar/Trocar e controles principais de inspeção. Nenhum controle inicial pode ficar cortado, sobreposto ou depender de rolagem dentro do login.

Conteúdo variável de Request/Response, listas longas do Fluxo, histórico expandido e jornadas extensas do smartphone pode ter rolagem interna, com acesso integral por mouse/teclado e modais existentes. Cabeçalhos e controles dessas regiões permanecem acessíveis. Abrir histórico ou receber uma resposta grande não deve aumentar a altura externa do workspace no desktop suportado.

Em áreas menores que 1280px de largura ou 640px de altura, usar reorganização responsiva com rolagem de página quando necessária para preservar legibilidade e acesso. A exigência de ausência de rolagem externa aplica-se ao desktop suportado; não comprimir artificialmente os três painéis em um celular. Preservar o layout empilhado e sem rolagem horizontal em 390×844.

**CA-38** reúne os oito BDD abaixo. RF-31/32 continuam definindo identidade visual e ordem; a nova regra de encaixe substitui somente alturas fixas, espaçamentos e breakpoint de segunda linha incompatíveis com RF-38. A cadência de 120ms, participantes do Fluxo e ausência de auditoria na abertura permanecem vigentes.

## Matriz de verificação

Medir o viewport real com Playwright, sem confundi-lo com a resolução física do monitor. Verificar a matriz desktop: **1280×640, 1280×720, 1366×657, 1440×900, 1536×730, 1585×992, 1920×900 e 1920×1080**. As menores dimensões representam áreas úteis reduzidas por barras e escala. Testar também 390×844 e redimensionamento durante a sessão.

Aceite objetivo: `document.scrollingElement.scrollHeight <= window.innerHeight + 1` e `scrollWidth <= window.innerWidth + 1` no desktop da matriz; retângulos dos controles iniciais integralmente no viewport, sem sobreposição entre painéis. Verificar também ausência de excedente interno no login inicial e alcance do último item nas regiões com rolagem permitida. Capturas serão inspecionadas visualmente; números sozinhos não comprovam legibilidade.

## BDD — Dado / Quando / Então

1. **CHG07-CA-01 — Abertura inteira.** Dado cada viewport desktop da matriz e a inicialização concluída, quando abrir ou recarregar a página no login, então a página não terá excedente vertical/horizontal e todos os elementos iniciais definidos em RF-38 estarão integralmente visíveis.
2. **CHG07-CA-02 — Composição adaptativa.** Dado o Fluxo visível, quando reduzir a janela até 1280×640, então os três painéis continuarão lado a lado na ordem aprovada, sem sobreposição, com smartphone proporcional e Raio-X mais largo que o Fluxo.
3. **CHG07-CA-03 — Login e ofertas utilizáveis.** Dado o desktop mais compacto, quando usar Entrar, Trocar, Voltar, Home, Multitarefa e os cinco disparadores, então os controles estarão visíveis e acionáveis; navegação Android e Entrar/Trocar terão área mínima de 44px, sem corte ou rolagem do login inicial.
4. **CHG07-CA-04 — Conteúdo extenso.** Dado uma chamada com JSON grande, vários passos reais e histórico preenchido, quando consultar essas regiões ou expandir o histórico, então o workspace continuará cabendo no desktop e o conteúdo completo será acessível nas regiões internas e nos modais de Request/Response/documentação, com fechamento e foco por teclado preservados.
5. **CHG07-CA-05 — Ocultação e redimensionamento.** Dado uma sessão em andamento, quando ocultar/reexibir o Fluxo e alternar entre os viewports desktop da matriz, então o espaço será recalculado sem recarregar a página, perder estado ou produzir rolagem externa.
6. **CHG07-CA-06 — Refluxo acessível.** Dado 390×844 ou uma janela abaixo dos limites desktop, quando navegar e ampliar o conteúdo, então a página poderá rolar verticalmente conforme necessário, sem rolagem horizontal, controles cortados ou bloqueio de zoom/teclado.
7. **CHG07-CA-07 — Recursos e execução.** Dado o servidor local e uma reprodução local de prefixo de proxy, quando carregar a página, então CSS/JS/imagens/fontes continuarão inline, com no-store e chamadas relativas; o ajuste não criará dependências externas ou mudanças no notebook.
8. **CHG07-CA-08 — Regressão preservada.** Dado o ajuste aprovado e aplicado, quando executar a suíte de aceite, então contratos OpenAPI/DDL, jornadas financeiras, nomes dos repositórios, auditoria técnica/regulatória, participantes/cadência do Fluxo e inspeção de JSON permanecerão aprovados; registrar resultados reais e capturas, sem declarar validação no Colab real a partir de teste local.

## Plano técnico e impactos

- Alterar prioritariamente `app/static/css/style.css`: altura útil do workspace, min-height/min-width das grades e flexboxes, distribuição vertical de Request/Response/Stack/Histórico, tamanho proporcional do smartphone, espaçamentos e breakpoints desktop.
- Ajustar markup apenas se necessário para delimitar regiões de rolagem com semântica e foco corretos. Não alterar projeção do Fluxo, chamadas de API ou regras de domínio para obter encaixe visual.
- Correção de integração identificada na validação de CHG07-CA-05: abrir o seletor Ferramentas não deve reabrir automaticamente o Fluxo antes de executar Mostrar/Ocultar. Excluir somente esse clique de navegação do início de uma nova cadeia, preservando as demais interações, projeção/cadência e ações do menu. A correção pertence ao comportamento de ocultar/reexibir já aprovado, não adiciona função.
- Preservar paleta, imagens autorizadas, Nunito, identidade Banestes, login inicial, Android e ordem aprovada no CHG-04. Não utilizar dados pessoais das referências privadas.
- Substituir nos testes geométricos CHG-03/04 somente expectativas fixas superadas pelo encaixe adaptativo; conservar verificações de ordem, acessibilidade e jornadas. Criar cobertura específica de CA-38.
- A referência histórica de hashes do CHG-05 permanecerá documentada. Se CSS/HTML mudarem, registrar hashes esperados específicos do CHG-07 e a autorização correspondente; manter a comparação de todos os demais recursos, OpenAPI completo e DDL, sem retirar verificações de integridade.

**Contratos REST e dados:** nenhuma nova rota, campo, status, schema, operação, tabela, migração ou evidência de auditoria. Apenas apresentação do HTML de GET `/`; preservar renderização inline/no-store e compatibilidade local/Colab. Constituição inalterada. Não publicar commits/push nesta rodada local.

## Tarefas e rastreabilidade

- [x] **T-77** — Diagnosticar dimensões e preparar CHG-07/README/Spec/Plan/Contracts/Tasks. RF-38; RNF-16.
- [x] **T-78** — Aprovação explícita “aprovo” registrada em 24/12/2026 antes de alterar aplicação/testes. Depende de T-77.
- [x] **T-79** — Adaptar grade desktop e altura útil, incluindo modo sem Fluxo. Depende de T-78. CHG07-CA-01/02/05.
- [x] **T-80** — Dimensionar smartphone/controles, regiões de conteúdo e fallback responsivo acessível. Depende de T-79. CHG07-CA-03/04/06.
- [x] **T-81** — Atualizar expectativas geométricas e integridade dos recursos afetados; verificar oito BDD, regressão, proxy e inspecionar capturas. Depende de T-80. CHG07-CA-01…08.
- [x] **T-82** — Registrar evidências reais, limites, privacidade e Constituição preservada; entregar localmente sem commit/push. Depende de T-81.

Mapa: RF-38 → CA-38 / CHG07-CA-01/02/05 → T-79/T-81; RNF-16 → CHG07-CA-03/04/06 → T-80/T-81; RF-28 e RNF-03/09/10/15 → CHG07-CA-07/08 → T-81/T-82. T-77/78 cobrem proposta e gate. Os 90 testes anteriores permanecem históricos; a versão final CHG-07/08 possui **102 testes aprovados**, zero falhas/erros/pulos em 338,84s (JUnit). [Evidências reais e limites](../../validation/chg07-08.md). Constituição preservada; Colab/Drive reais não repetidos, sem commit/push.
