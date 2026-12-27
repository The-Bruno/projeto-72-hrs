# CHG-34 — Chave Pix ativa para os três usuários demonstrativos

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Cadastrar uma chave Pix fictícia ativa para **Pedro Poupador** (`pedro.demo@example.invalid`, vinculada à conta poupança `id_conta = 4`), garantindo que todos os três clientes demonstrativos possam enviar e receber Pix entre si — cada usuário visualizando exatamente os outros dois como destinatários na tela **Pix** (mantendo a regra `MESMO_TITULAR` do CHG-33).

| Cliente (`id_cliente`) | Conta vinculada à chave Pix | Chave Pix fictícia | Destinatários exibidos na tela Pix |
| --- | --- | --- | --- |
| 1 · Carlos Devedor | Conta 1 (Corrente) | `carlos.demo@example.invalid` | `mariana.demo@example.invalid`, `pedro.demo@example.invalid` |
| 2 · Mariana Boa Pagadora | Conta 3 (Corrente) | `mariana.demo@example.invalid` | `carlos.demo@example.invalid`, `pedro.demo@example.invalid` |
| 3 · Pedro Poupador | Conta 4 (Poupança) | `pedro.demo@example.invalid` | `carlos.demo@example.invalid`, `mariana.demo@example.invalid` |

## 2. Requisitos

- **RF-94** · Garantir que cada um dos três clientes fictícios possua chave Pix ativa no seed (`carlos.demo@example.invalid`, `mariana.demo@example.invalid` e `pedro.demo@example.invalid`), permitindo que qualquer cliente envie Pix para qualquer um dos outros dois, mantendo bloqueado o envio para si mesmo (`HTTP 422 / MESMO_TITULAR`).
- **RNF-42** · Preservar as 10 tabelas `BASICO_1`, as 15 rotas REST, a Constituição (`sdd/01-constitution.md`), a sanitização do trace HTTP (reconhecendo `pedro.demo@example.invalid` como chave sintética cadastrada e mantendo chaves desconhecidas mascaradas como `[CHAVE_NAO_CADASTRADA]`) e o isolamento do teste `without_account`.

## 3. Impacto técnico

- **Seed SQLite (`app/database.py`):** incluir `(3, 4, 'pedro.demo@example.invalid')` na inserção inicial de `chaves_pix` (aplicado em bancos novos e em `Resetar Demo`; bancos compatíveis existentes continuam preservados na abertura).
- **Trace / Sanitização HTTP (`app/http.py`):** incluir `'pedro.demo@example.invalid'` na lista de chaves sintéticas conhecidas de `safe_body`, para que apareça normalmente no Request do Raio-X da API sem mascaramento falso.
- **Frontend (`app/static/js/app.js`):** incluir `{client: 3, key: 'pedro.demo@example.invalid'}` em `pixCatalog`, mantendo o filtro `k.client !== state.client` para que cada usuário veja sempre os outros dois destinatários.
- **Testes (`tests/conftest.py`, `tests/test_acceptance_sdd.py`, `tests/test_browser.py`):**
  - Atualizar a fixture `without_account` em `tests/conftest.py` para remover `chaves_pix WHERE id_conta=4` antes de remover `contas WHERE id_conta=4` (respeitando FK);
  - Adicionar validação BDD cobrindo todos os 6 pares ordenados de envio (3 clientes × 2 destinatários), bloqueio `MESMO_TITULAR` para Pedro (`pedro.demo@example.invalid`) e exibição correta dos 2 destinatários + **Minhas chaves Pix** para os 3 perfis no navegador.

## 4. Critérios de aceite (BDD)

1. **CA94-01 — Cada usuário vê exatamente os outros dois na tela Pix.** Dado qualquer um dos três clientes logado; Quando abrir a tela **Pix**; Então o seletor exibe exatamente as chaves Pix dos outros dois usuários (nunca a própria), e **Minhas chaves Pix** exibe a chave própria do titular (incluindo `pedro.demo@example.invalid` para Pedro Poupador).
2. **CA94-02 — Matriz completa de transferências entre os três usuários.** Dados Carlos, Mariana e Pedro com saldos iniciais; Quando qualquer um deles consultar e enviar Pix para qualquer um dos outros dois (6 combinações possíveis); Então todas as consultas retornam `HTTP 200` com o destinatário correto e todas as transferências concluem com `HTTP 201`, débito e crédito atômicos conciliados em centavos e sem mascaramento indevido de `pedro.demo@example.invalid` no trace HTTP.
3. **CA94-03 — Bloqueio de envio próprio também para Pedro.** Dado Pedro Poupador (`X-Cliente-ID: 3`); Quando tentar consultar ou enviar Pix para `pedro.demo@example.invalid`; Então a API retorna `HTTP 422` com `erro.codigo = "MESMO_TITULAR"` sem alterar saldo ou extrato.
4. **CA94-04 — Compatibilidade e isolamento preservados.** Dado um banco já existente e o cenário isolado `without_account`; Quando reabrir o banco ou rodar a suíte completa; Então o banco existente não é destruído automaticamente, `Resetar Demo` carrega as 3 chaves com extratos conciliados e o teste `without_account` continua passando.

## 5. Tarefas ordenadas

- [x] **T-291** — Inspecionar seed, sanitização HTTP, catálogo JS e fixtures; criar `CHG-34` e sincronizar documentos-base SDD.
- [x] **T-292** — Obter aprovação explícita do usuário para `CHG-34`.
- [x] **T-293** — Adicionar `pedro.demo@example.invalid` em `app/database.py`, `app/http.py` e `app/static/js/app.js`.
- [x] **T-294** — Atualizar `tests/conftest.py` (`without_account`) e adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`.
- [x] **T-295** — Executar suíte completa `pytest` (32 aprovados), registrar `validation/chg34.md`, commitar localmente na branch isolada e reiniciar servidor na porta 8000.

[Relatório de validação do CHG-34](../../validation/chg34.md).
