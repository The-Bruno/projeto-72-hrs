# CHG-33 — Bloqueio de Pix para o mesmo titular e filtro de chaves na tela Pix

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Impedir que um cliente envie Pix para si mesmo — tanto na interface do aplicativo (removendo as chaves Pix do cliente logado do seletor de destinatário) quanto no backend FastAPI (bloqueando consulta de envio e transferência Pix quando a chave de destino pertence ao próprio titular, inclusive entre contas diferentes do mesmo cliente).

| Entra neste incremento | Preservado intacto |
| --- | --- |
| Filtro no seletor da tela **Pix** (`app/static/js/app.js`): exibir apenas chaves Pix fictícias de **outros clientes** (`id_cliente !== cliente logado`). | Tela **Minhas chaves Pix** (`GET /api/v1/contas/{id_conta}/chaves-pix`), que continua exibindo as chaves da conta do próprio titular. |
| Validação em `POST /api/v1/pix/consultas` (`Operations.lookup`): recusar com `HTTP 422` (`MESMO_TITULAR`) se a chave pertencer ao cliente identificado em `X-Cliente-ID`. | Fluxo de consulta e transferência Pix entre clientes diferentes (ex.: Carlos ↔ Mariana, Pedro → Carlos/Mariana). |
| Validação em `POST /api/v1/pix/transferencias` (`Operations.transfer`): recusar com `HTTP 422` (`MESMO_TITULAR`) na consulta encadeada e na releitura transacional se a conta de destino pertencer ao mesmo `id_cliente` da origem (mesmo sendo outra conta do titular, ex.: Poupança → Corrente de Carlos). | Inventário fechado de **15 rotas REST**, modelo `BASICO_1` (10 tabelas), envelope JSON padrão, encadeamento HTTP loopback, Constituição (`sdd/01-constitution.md`) e demais telas. |

## 2. Requisitos

- **RF-93** · Impedir transferência Pix para o próprio titular:
  - Na tela **Pix**, o seletor de chave destinatária não deve listar chaves pertencentes ao cliente logado (Carlos vê apenas a chave de Mariana; Mariana vê apenas a chave de Carlos; Pedro vê as chaves de Carlos e Mariana).
  - Na API, `POST /api/v1/pix/consultas` e `POST /api/v1/pix/transferencias` devem recusar qualquer chave ou conta de destino cujo `id_cliente` seja igual ao cliente solicitante (`X-Cliente-ID`), retornando `HTTP 422` com código `MESMO_TITULAR`, independentemente de origem e destino serem a mesma conta ou contas distintas do mesmo titular.
- **RNF-41** · Preservar a regra transacional atômica no SQLite (sem alteração de saldo ou extrato em recusas), o inventário de 15 rotas OpenAPI 3.0.3, a renderização inline/no-store, o Fluxo HTTP causal (sem adicionar chamadas artificiais ao abrir a tela Pix) e a compatibilidade com bancos existentes.

## 3. Impacto técnico

- **Backend (`app/operations.py`, `app/main.py`):**
  - `Operations.lookup(self, key, client)`: recebe `client` (já extraído via `client(request)` em `app/main.py`) e valida `record['id_cliente'] != client`, lançando `BusinessError(422, 'MESMO_TITULAR', 'Não é permitido enviar Pix para o próprio titular.')`.
  - `Operations.transfer(self, client, body, identified)`: além da recusa herdada da chamada HTTP loopback a `POST /api/v1/pix/consultas`, valida também dentro da transação SQLite que `destination['id_cliente'] != client` (e mantém a checagem `id_conta_origem != id_conta_destino_confirmada`), evitando envio entre contas próprias mesmo em cenário de concorrência/troca de chave.
- **Frontend (`app/static/js/app.js`):**
  - Substituir as `<option>` fixas em `screens.pix()` por uma lista filtrada pelo cliente logado (`state.client`), exibindo apenas chaves Pix de terceiros.
- **Banco de dados / Constituição / Rotas:** sem alteração em `app/schema.sql`, `app/database.py`, `sdd/01-constitution.md` ou na contagem de 15 rotas REST.
- **Testes:** adicionar cobertura BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`.

## 4. Critérios de aceite (BDD)

1. **CA93-01 — Seletor da tela Pix oculta chaves do cliente logado.** Dado um cliente logado com conta ativa; Quando abrir a tela **Pix**; Então o seletor de chave destinatária exibe somente chaves de outros clientes: para Carlos Devedor exibe apenas `mariana.demo@example.invalid`; para Mariana Boa Pagadora exibe apenas `carlos.demo@example.invalid`; para Pedro Poupador exibe ambas. **Minhas chaves Pix** continua exibindo as chaves do próprio titular.
2. **CA93-02 — Consulta Pix de chave própria retorna 422.** Dado Carlos Devedor (`X-Cliente-ID: 1`); Quando chamar `POST /api/v1/pix/consultas` com `carlos.demo@example.invalid`; Então a API retorna `HTTP 422` com `erro.codigo = "MESMO_TITULAR"` no envelope padrão, sem alterar saldos ou extrato.
3. **CA93-03 — Transferência Pix para o próprio titular (mesma conta ou outra conta própria) retorna 422.** Dado Carlos Devedor (`X-Cliente-ID: 1`, titular das contas 1 e 2); Quando tentar `POST /api/v1/pix/transferencias` da conta 1 (Corrente) ou da conta 2 (Poupança) para `carlos.demo@example.invalid` (conta 1); Então a API retorna `HTTP 422` com `erro.codigo = "MESMO_TITULAR"`, e os saldos e extratos de ambas as contas permanecem inalterados.
4. **CA93-04 — Transferência Pix entre titulares distintos permanece íntegra.** Dado Carlos Devedor enviando Pix para `mariana.demo@example.invalid` (ou Mariana enviando para `carlos.demo@example.invalid`); Quando consultar destinatário e confirmar; Então o Pix é concluído com `HTTP 201`, débito e crédito atômicos conciliados em centavos e Fluxo HTTP causal preservado.

## 5. Tarefas ordenadas

- [x] **T-286** — Inspecionar fluxo Pix (backend, frontend e testes); criar `CHG-33` e sincronizar documentos-base SDD.
- [x] **T-287** — Obter aprovação explícita do usuário para `CHG-33`.
- [x] **T-288** — Implementar bloqueio `MESMO_TITULAR` em `app/main.py` e `app/operations.py` (`lookup` e `transfer`).
- [x] **T-289** — Filtrar o seletor de chaves na tela Pix em `app/static/js/app.js` para excluir chaves do cliente logado.
- [x] **T-290** — Adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, executar suíte completa `pytest` (31 aprovados), registrar `validation/chg33.md`, commitar localmente e reiniciar o servidor na porta 8000.

[Relatório de validação do CHG-33](../../validation/chg33.md).
