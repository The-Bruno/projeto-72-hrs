# CHG-10 — Reversão do redimensionamento para restaurar a leitura

Data: 24/12/2026 · Estado: **dimensões restauradas e validadas localmente; sem commit/push**.

Autorização registrada antes do código: “Nao gostei do remedimensionamento, diminui as letras e ficou mais dificil de enxergar, volte como estava antes”. O usuário determinou o retorno à composição já aprovada anterior ao CHG-07; não se propõe um novo redesign. A reversão é limitada ao dimensionamento e preserva CHG-08/09. Sem commit/push.

## Objetivo e requisitos

**RF-42 — Restaurar dimensões e legibilidade anteriores ao CHG-07.** Retirar o encaixe forçado no viewport, a redução proporcional do smartphone e a reorganização compacta do login. Restaurar fontes, margens, alturas, smartphone 300×624 e breakpoints do layout v2 previamente aprovado, usando o CSS histórico de SHA-256 `4eb14c01407c8640433cb377068eaf1db04aebd1dda1e6efc8f25d509f94770b` como referência independente. A página poderá voltar a rolar verticalmente; em até 1320px, o Raio-X volta à segunda linha. A prioridade atual é legibilidade.

RF-38 e a parte de RNF-16/CA-38 que exigem ausência de rolagem externa, redução automática e login compacto ficam **revogados por solicitação do usuário**. Preservar acessibilidade, recursos inline, inspeção integral de JSON, rolagem responsiva e integridade dos controles. Fontes/medidas anteriores variam por breakpoint conforme a referência histórica, sem inventar ampliação adicional.

Preservar RF-40/41: Fluxo exclusivo do simulador e sempre presente, sem × ou opção de ocultação; Ferramentas com cinco opções, SVG e estilo do CHG-08. Não reverter JavaScript, HTML, backend, organização modular, contratos, auditoria ou dados. Constituição intacta.

## CA-42 — BDD

1. **CHG10-CA-01 — Leitura restaurada.** Dado desktop 1920×1080, 1585×992, 1440×900 e 1280×720, quando abrir a página, então smartphone, fontes e espaçamentos corresponderão à referência anterior ao CHG-07, sem encolhimento por altura ou login compacto; rolagem vertical será permitida.
2. **CHG10-CA-02 — Evoluções preservadas.** Dado o layout restaurado, quando navegar no simulador, consultar Ferramentas e selecionar histórico, então o Fluxo continuará exclusivo do simulador e sempre presente, com cinco opções no menu e sem controles de ocultação; JS/HTML mantêm os hashes CHG-09 e nenhum contrato/dado muda.
3. **CHG10-CA-03 — Acesso ao conteúdo.** Dado desktop ou celular 390×844, quando navegar/rolar e inspecionar JSON, documentação e histórico, então todos os controles e conteúdo serão alcançáveis, sem corte global, bloqueio de zoom ou rolagem horizontal da página; manter inline/no-store e prefixo local.

## Plano, impactos e validação

Restaurar o CSS histórico, normalizando somente os seletores de workspace para o painel permanente do CHG-09 e retirando estilos exclusivos do ×, sem reintroduzir seus controles. Acrescentar o bloco visual vigente de Ferramentas CHG-08. Remover as regras CHG-07 de viewport/container queries/compactação. Registrar novo hash do CSS, preservando referências anteriores.

Atualizar apenas expectativas de altura/rolagem/fontes/breakpoints explicitamente revogadas: CHG-03 recupera a geometria anterior, CHG-04 considera três colunas acima de1320px, e testes CHG-07/08/09 permitem rolagem vertical e acesso por rolagem. Manter verificações úteis de controles, modais, proxy, auditoria e isolamento do Fluxo. Validar testes afetados e três BDD com capturas; a suíte financeira anterior de110 testes é evidência histórica, não nova execução desta reversão visual.

Nenhuma alteração em REST/OpenAPI/DDL, dependências, notebook, JS/HTML ou política de auditoria. Compatibilidade local/Colab preservada; Colab/Drive reais não são executados nesta rodada local.

## Tarefas

- [x] **T-93** — Registrar a reversão explicitamente solicitada, verificar o CSS histórico e sincronizar os documentos-base antes do código. RF-42.
- [x] **T-94** — Restaurar dimensões/fontes/breakpoints mantendo menu e painel permanente. Depende de T-93. CHG10-CA-01/02.
- [x] **T-95** — Atualizar expectativas revogadas/hash CSS; validar testes afetados e três BDD, com inspeção visual. Depende de T-94. CA-42.
- [x] **T-96** — Registrar evidências reais/limites, conferir preservação de JS/HTML/Constituição e entregar localmente sem commit/push. Depende de T-95.

Rastreabilidade: RF-42 → CA-42 / CHG10-CA-01…03 → T-94/T-95; RF-40/41 e RNF-03/09/10/17 preservados → T-95/T-96. Resultados anteriores não certificam esta reversão.

Resultado: **26 testes distintos afetados aprovados**. Medidas/fontes iguais ao CSS histórico em cinco viewports; JS/HTML, menu e Fluxo CHG-09 preservados. [Evidências e limites](../../validation/chg10.md). A suíte financeira integral anterior não foi repetida nesta reversão restrita ao CSS.
