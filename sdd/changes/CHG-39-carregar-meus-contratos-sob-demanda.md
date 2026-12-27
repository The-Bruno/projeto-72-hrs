# CHG-39 — Carregamento sob demanda de "Meus contratos" em Empréstimos

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Evitar o pré-carregamento automático de `GET /api/v1/clientes/{id_cliente}/emprestimos` ao abrir a tela **Empréstimos**. Ao tocar em **Empréstimos** (Home ou Menu), o app consulta apenas `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` (e seus filhos HTTP reais) e exibe as 7 modalidades + o acesso **Meus contratos**; somente quando o cliente clica em **Meus contratos** o endpoint `GET /api/v1/clientes/{id_cliente}/emprestimos` é chamado, aparecendo no **Fluxo em tempo real** e abrindo a tela com os contratos e parcelas.

| Alterado neste incremento | Preservado intacto |
| --- | --- |
| `actions.loans` (`app/static/js/app.js`): chama apenas `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` e abre `screens.loans()`. | As 19 rotas REST no backend, as 13 tabelas SQLite, os payloads e a Constituição (`sdd/01-constitution.md`). |
| `screens.loans()` (`app/static/js/app.js`): exibe as 7 modalidades estilo Menu + item/botão **Meus contratos ›** (`data-action="contracts"`), sem exibir contratos pré-carregados. | Visual das 7 modalidades habilitadas/desabilitadas e selo *Condição diferenciada* (`CHG-38`). |
| Nova ação `actions.contracts` e tela `screens.contracts()`: ao clicar em **Meus contratos**, dispara `GET /api/v1/clientes/{id_cliente}/emprestimos` (visível no Fluxo e no Raio-X) e exibe os contratos com `Visualizar parcelas ›` (ou estado vazio para Pedro). | Tela de parcelas (`screens.installments()`) e navegação `Voltar`. |

## 2. Requisitos

- **RF-103** · Separar a consulta de modalidades da consulta de contratos existentes:
  - Clicar em **Empréstimos** dispara exclusivamente `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` (e seu encadeamento HTTP real: `/dados-profissionais` + `/fgts` → `/external/caixa/v1/fgts/{id_cliente}`), sem chamar `/emprestimos`;
  - A tela **Empréstimos** oferece o acesso **Meus contratos** no padrão visual do app;
  - Clicar em **Meus contratos** dispara `GET /api/v1/clientes/{id_cliente}/emprestimos`, exibe essa chamada no **Fluxo em tempo real** e no **Raio-X da API**, e renderiza os contratos do titular (ou `Nenhum empréstimo cadastrado.` para Pedro), mantendo o acesso `Visualizar parcelas ›`.
- **RNF-47** · Preservar as 19 rotas OpenAPI 3.0.3, as 13 tabelas SQLite, o estilo visual/fontes e a renderização inline/no-store para o Google Colab.

## 3. Impacto técnico

- **Frontend (`app/static/js/app.js`):**
  - `actions.loans`: remover a chamada automática a `api/v1/clientes/${state.client}/emprestimos`;
  - `screens.loans()`: exibir **Modalidades de crédito** (7 linhas `.modality-row`) + acesso **Meus contratos** (`<button class="menu-row" data-action="contracts"><span>Meus contratos</span><b>›</b></button>`);
  - `actions.contracts`: chamar `GET /api/v1/clientes/${state.client}/emprestimos`, salvar `state.loans` e navegar para `screens.contracts()`;
  - `screens.contracts()`: exibir os contratos existentes com status, valores e `Visualizar parcelas ›` (ou `Nenhum empréstimo cadastrado.`).
- **Backend / Banco / CSS:** nenhuma alteração necessária.
- **Testes (`tests/test_browser.py`):** atualizar as jornadas que consultam contratos (`test_ca83_ca86_without_account_can_read_cards_and_loans`, `test_ca89_01_switch_profiles_and_inspect_loans`) para clicar em **Meus contratos** e validar explicitamente no `test_ca102_01` que **Empréstimos** não chama `/emprestimos` enquanto **Meus contratos** chama e exibe no Fluxo.

## 4. Critérios de aceite (BDD)

1. **CA103-01 — Abrir Empréstimos não pré-carrega Meus contratos.** Dado um cliente logado na Home; Quando clicar em **Empréstimos**; Então o Fluxo em tempo real exibe apenas a cadeia de `/modalidades-emprestimo` (4 blocos: `modalidades-emprestimo`, `dados-profissionais`, `fgts` e `↗ EXTERNO · Caixa`), sem nenhuma chamada a `/api/v1/clientes/{id}/emprestimos`, e a tela exibe as 7 modalidades e o item **Meus contratos**.
2. **CA103-02 — Clicar em Meus contratos dispara `/emprestimos` no Fluxo.** Dada a tela **Empréstimos** aberta; Quando o cliente clicar em **Meus contratos**; Então o Fluxo em tempo real passa a exibir exatamente a chamada `GET /api/v1/clientes/{id}/emprestimos`, o Raio-X exibe seu JSON retornado e a tela lista os contratos do titular (ou `Nenhum empréstimo cadastrado.` para Pedro).
3. **CA103-03 — Parcelas e retorno preservados.** Dada a tela **Meus contratos** com contrato ativo/quitado (Carlos ou Mariana); Quando clicar em `Visualizar parcelas ›` e depois `Voltar`; Então as parcelas são exibidas corretamente e `Voltar` retorna para **Meus contratos** e em seguida para **Empréstimos**.

## 5. Tarefas ordenadas

- [x] **T-316** — Analisar jornada Empréstimos/Contratos; criar `CHG-39` e sincronizar documentos-base SDD.
- [x] **T-317** — Obter aprovação explícita do usuário para `CHG-39`.
- [x] **T-318** — Separar `actions.loans`/`screens.loans()` de `actions.contracts`/`screens.contracts()` em `app/static/js/app.js`.
- [x] **T-319** — Atualizar testes Playwright em `tests/test_browser.py`, rodar `pytest` completo (37 aprovados), registrar `validation/chg39.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-39](../../validation/chg39.md).
