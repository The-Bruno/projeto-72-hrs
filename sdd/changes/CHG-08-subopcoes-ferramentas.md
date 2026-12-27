# CHG-08 — Subopções de Ferramentas conforme a referência

Data: 24/12/2026 · Estado: **implementado e validado localmente; sem commit/push**.

Aprovação registrada antes do código do menu: o usuário respondeu **“Aprovo o CHG-08”** em 24/12/2026. T-84 concluída; executar T-85/86 localmente, sem commit/push.

## Objetivo e referência

Reproduzir o menu aberto de `material-apoio/novas-subopcoes.png`, inspecionado visualmente em 1210×1300: painel branco flutuante, borda azul suave, cantos arredondados, sombra discreta, ícones de contorno azul, rótulos em azul-escuro e divisor antes de Resetar Demo. A imagem é referência privada; não copiar seu arquivo para o produto ou Git. As dimensões serão proporcionais ao cabeçalho existente, sem reproduzir a ampliação da captura como tamanho absoluto.

## Requisitos

**RF-39 — Menu Ferramentas fiel à referência.** Ao abrir Ferramentas, mostrar nesta ordem: Camada Semântica (camadas), Regras do Motor (engrenagem com ajustes), Auditoria 5 Anos (escudo com check), Mostrar/Ocultar Fluxograma (árvore), OpenAPI /docs (documento com código e indicador de nova janela) e, após divisor, Resetar Demo (seta circular). Ícones SVG inline decorativos, alinhados em uma coluna; texto e espaçamentos reproduzem a referência. Preservar ações atuais, rótulos acessíveis e link relativo `docs` com nova aba e noopener.

Complementa RF-31/38 e RNF-09/10/16: menu sobreposto e ancorado ao botão, sem deslocar os painéis ou reintroduzir rolagem externa no desktop CHG-07. Restringir largura e altura à janela; em telas pequenas, permitir rolagem interna para alcançar todas as opções. Alvos de interação com altura mínima de 44px, foco visível e acionamento por teclado via controles nativos. Sem alteração nas telas das ferramentas, jornadas, auditoria, backend ou notebook.

## CA-39 — BDD

1. **CHG08-CA-01 — Apresentação.** Dado o menu fechado, quando abrir Ferramentas, então ver as seis opções na ordem definida, cada qual com o ícone correspondente e o divisor antes de Resetar Demo; inspecionar captura ao lado da referência privada.
2. **CHG08-CA-02 — Ações preservadas.** Dado o menu aberto, quando acionar cada opção, então executar a ferramenta já existente, incluindo ocultar/reexibir Fluxo, abrir docs relativa em nova aba e pedir confirmação antes do reset; não efetivar reset ao apenas abrir o menu.
3. **CHG08-CA-03 — Responsividade e acesso.** Dado desktop 1280×640, 1536×730, 1920×1080 e celular 390×844, quando abrir e navegar pelo menu com mouse/teclado, então todas as opções terão alvo de pelo menos 44px e acesso por foco/rolagem interna quando necessária, sem excedente horizontal, corte na janela ou deslocamento do workspace.
4. **CHG08-CA-04 — Compatibilidade.** Dado o ajuste visual aprovado, quando carregar por prefixo de proxy e executar regressão, então recursos permanecerão inline, ações/contratos/auditoria e RF-38 permanecerão válidos; apenas abrir o menu não fará requisições nem criará evidências.

## Plano e impactos

Alterar somente o markup do menu/definições SVG em `app/templates/index.html` e estilos de Ferramentas em `app/static/css/style.css`, reutilizando `data-tool` e handlers existentes. Sem biblioteca de ícones externa. Atualizar conscientemente os hashes de CSS/HTML afetados, com rastreabilidade e preservação das referências históricas e demais recursos. Verificar testes de menu, ferramentas, proxy e tela sem scroll; registrar capturas/resultados reais.

Contratos REST/OpenAPI, DDL, dados e Constituição: nenhuma alteração. Entrega local, sem commit/push. O CHG-07 já aprovado continua independente e em execução; sua aprovação não aprova automaticamente este incremento.

## Tarefas

- [x] **T-83** — Inspecionar referência e preparar CHG-08 com sincronização dos documentos-base. RF-39.
- [x] **T-84** — Aprovação explícita “Aprovo o CHG-08” registrada em 24/12/2026 antes do código do menu. Depende de T-83.
- [x] **T-85** — Reproduzir ícones, composição, divisor e comportamento responsivo do menu, preservando ações. Depende de T-84. CHG08-CA-01/02/03.
- [x] **T-86** — Validar quatro BDD, hashes afetados, regressão e capturas; registrar evidências e limites, sem commit/push. Depende de T-85. CHG08-CA-01…04.

Rastreabilidade: RF-39 → CA-39 / CHG08-CA-01/02 → T-85/T-86; RNF-09/10/16 e RF-38 → CHG08-CA-03/04 → T-85/T-86. T-83/84 cobrem proposta e gate.

Resultado final conjunto CHG-07/08: **102 testes aprovados**, zero falhas/erros/pulos em 338,84s (JUnit); 12 testes específicos aprovados também isoladamente. Menu comparado visualmente à referência e verificado com mouse/teclado e prefixo local. [Evidências e limites](../../validation/chg07-08.md). Constituição intacta; Colab/Drive reais não repetidos; sem commit/push.
