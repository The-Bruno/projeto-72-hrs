# CHG-32 — Remoção das funções de depósito e saque do app e da API

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4), incluindo o ajuste pontual em `C-03`. Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Remover do aplicativo móvel simulado e do backend FastAPI as funções de **Depositar** e **Sacar**, por não fazerem sentido como ações diretas em um aplicativo bancário móvel. A remoção cobre interface (Home, Menu, tela de movimentação e handlers JS/HTML/CSS associados) e backend (endpoints REST, DTO e operação de domínio).

| Removido neste incremento | Preservado intacto |
| --- | --- |
| Atalhos **Depositar** e **Sacar** na Home e itens **Depósito** e **Saque** no Menu (`app/static/js/app.js`). | Demais telas e ações do `BASICO_1`: Login/Trocar, Home, Extrato, Pix com saldo (consulta + transferência), Minhas contas, Cartões e limites, Empréstimos e parcelas, Opções/Histórico/Reset. |
| Tela `screens.movement()`, ações `actions.deposit`/`actions.withdraw` e tratamento `form.dataset.form === 'movement'` em `app/static/js/app.js`. | Estrutura HTML/CSS compartilhada (`app/templates/index.html` e `app/static/css/style.css`); inspeção confirmou ausência de marcação ou seletores exclusivos de depósito/saque (a grade `.quick-actions` de 4 colunas passa a acomodar os 4 atalhos restantes em uma única linha). |
| Rotas `POST /api/v1/contas/{id_conta}/depositos` e `POST /api/v1/contas/{id_conta}/saques` (`app/main.py`). | As 15 rotas restantes (12 de negócio + 3 técnicas), OpenAPI 3.0.3, envelope JSON padrão, encadeamento HTTP loopback e Raio-X/Fluxo causal. |
| Classe `Movement` (`app/models.py`) e método `Operations.movement` (`app/operations.py`). | Modelo SQLite `BASICO_1` (10 tabelas, `PRAGMA user_version = 1`), lançamentos históricos do extrato (inclusive o crédito inicial de abertura `DEPOSITO` do seed) e compatibilidade com bancos/backups existentes sem migração destrutiva. |

## 2. Requisitos

- **RF-91** · Remover completamente da interface do smartphone (Home, Menu e navegação interna) quaisquer botões, telas, formulários e ações de **Depositar** e **Sacar**, mantendo na Home os 4 atalhos restantes (*Extrato*, *Pix*, *Cartões* e *Empréstimos*) e no Menu apenas as operações vigentes.
- **RF-92** · Remover do backend FastAPI as rotas `POST /api/v1/contas/{id_conta}/depositos` e `POST /api/v1/contas/{id_conta}/saques`, o DTO `Movement` e o método `Operations.movement`, reduzindo o inventário fechado para **15 operações** (12 de negócio + 3 técnicas). Chamadas às rotas removidas devem retornar `HTTP 404` no envelope padrão e não constar em `/openapi.json`.
- **RNF-40** · Preservar integralmente o schema SQLite `BASICO_1` (10 tabelas e conciliação de extratos), o visual/fontes/responsividade do simulador, a renderização inline/no-store para o Google Colab e a cobertura automatizada (atualizando os testes de concorrência, persistência e navegador para usar Pix em vez de depósito/saque).

## 3. Impacto em banco, contratos, Constituição e arquivos

- **Banco de dados (`app/schema.sql` e `app/database.py`):** sem alteração estrutural. As 10 tabelas e o domínio `tipo_operacao` da tabela `transacoes` permanecem inalterados porque o extrato histórico pode registrar lançamentos de abertura/agência (`DEPOSITO`/`SAQUE`) e manter compatibilidade total com `runtime/simulador.db` e backups existentes.
- **Contratos REST (`app/main.py`, `app/models.py`, `app/operations.py`):**
  - Saem `POST /api/v1/contas/{id_conta}/depositos` e `POST /api/v1/contas/{id_conta}/saques`.
  - Total no OpenAPI 3.0.3 passa de **17** para **15** caminhos.
  - `app/http.py` preserva a sanitização de `valor` em `safe_body` porque `POST /api/v1/pix/transferencias` continua utilizando o campo.
- **Frontend (`app/static/js/app.js`, `app/templates/index.html`, `app/static/css/style.css`):**
  - `app/static/js/app.js`: remover atalhos/itens de depósito e saque, `screens.movement`, `actions.deposit`, `actions.withdraw` e o ramo `movement` no listener `submit`; ajustar desabilitação para cliente sem conta de `['statement','pix','deposit','withdraw']` para `['statement','pix']`.
  - `app/templates/index.html` e `app/static/css/style.css`: verificação explícita de limpeza (nenhum elemento HTML ou regra CSS exclusiva de depósito/saque existe atualmente; nenhum resquício será deixado).
- **Documentação/Notebook/Testes:** atualizar `tests/test_acceptance_sdd.py`, `tests/test_browser.py`, `tests/test_chg31.py`, `tools/build_notebook.py`, `colab/simulador_banestes.ipynb` e `README.md`.
- **Ajuste pontual aplicado na Constituição (`sdd/01-constitution.md` — aprovado explicitamente):**
  - **C-03:** substituído *"depósito, saque e Pix"* por *"as operações de movimentação disponíveis (como Pix com saldo)"*. Nenhum outro princípio constitucional foi alterado.

## 4. Critérios de aceite (BDD)

1. **CA91-01 — Home e Menu sem depósito nem saque.** Dado um cliente fictício ativo que entra no aplicativo; Quando visualizar a Home e abrir o Menu; Então os botões **Depositar**, **Sacar**, **Depósito** e **Saque** não existem no DOM nem na tela, e a Home exibe os 4 atalhos (*Extrato*, *Pix*, *Cartões* e *Empréstimos*) alinhados na grade sem erros de console.
2. **CA91-02 — Ausência de tela e handlers residuais no frontend.** Dada a página carregada em `GET /`; Quando inspecionar o código JS/HTML/CSS servido inline; Então não existem referências às rotas `/depositos` ou `/saques`, à tela `movement` nem às ações `deposit`/`withdraw`, e o fluxo Pix, Extrato, Cartões e Empréstimos continua operando normalmente.
3. **CA92-01 — Rotas removidas fora do OpenAPI e respondendo 404.** Dado o servidor FastAPI iniciado; Quando consultar `/openapi.json`; Então existem exatamente **15** caminhos válidos em OpenAPI 3.0.3 e nem `/api/v1/contas/{id_conta}/depositos` nem `/api/v1/contas/{id_conta}/saques` estão presentes; Quando enviar `POST` a qualquer uma das duas rotas; Então a API responde `HTTP 404` no envelope padrão `{dados, erro, meta}` sem alterar saldos ou extrato.
4. **CA92-02 — Remoção limpa de DTO e lógica de domínio.** Dado o código Python da aplicação; Quando inspecionar `app/models.py`, `app/operations.py` e `app/main.py`; Então a classe `Movement`, o método `Operations.movement` e os handlers `deposit`/`withdrawal` não existem mais.
5. **CA92-03 — Concorrência, atomicidade e persistência preservadas via Pix.** Dadas duas transferências Pix concorrentes de `R$ 600,00` a partir de uma conta com saldo `R$ 1.000,00`; Quando executadas em paralelo; Então exatamente uma retorna `HTTP 201` e a outra `HTTP 422` por saldo insuficiente, mantendo conciliação em centavos, rollback atômico em falha e preservação após reinício até `Resetar Demo`.

## 5. Tarefas ordenadas

- [x] **T-280** — Inspecionar código, UI, testes e documentação; criar `CHG-32` e sincronizar os documentos-base SDD (`README`, `02-spec`, `03-plan`, `04-contracts`, `05-tasks`).
- [x] **T-281** — Obter aprovação explícita do usuário para `CHG-32` (incluindo o ajuste pontual de `C-03` em `sdd/01-constitution.md`).
- [x] **T-282** — Remover rotas, DTO `Movement` e método `Operations.movement` no backend (`app/main.py`, `app/models.py`, `app/operations.py`) e aplicar `C-03`.
- [x] **T-283** — Remover atalhos, itens de menu, tela `movement`, ações e handler de submit no frontend (`app/static/js/app.js`) e validar limpeza em `index.html` e `style.css`.
- [x] **T-284** — Atualizar testes (`test_acceptance_sdd.py`, `test_browser.py`, `test_chg31.py`), `README.md` e notebook Colab (`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`).
- [x] **T-285** — Executar suíte completa `pytest` (29 aprovados), reiniciar o servidor local na porta 8000 para teste do usuário e registrar evidências em `validation/chg32.md` (sem `push` até autorização).

[Relatório de validação do CHG-32](../../validation/chg32.md).
