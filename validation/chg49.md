# Validação local — CHG-49 (Modalidade #1: Saque FGTS — Simular, Bloqueio Caixa e Contratar)

- **Data:** 28/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **44 passed, 0 failed, 0 skipped** (54.69s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA136-01 | `tests/test_acceptance_sdd.py::test_ca136_ca137_saque_fgts_simulate_block_and_contract` | Bloqueia `403` sem consentimento `CAIXA_FGTS`; retorna `422 FGTS_INELEGIVEL` para Pedro e `422 SALDO_FGTS_INSUFICIENTE` quando bloqueio supera saldo; para Carlos (`R$ 1.000,00` / 2 anos) encadeia `/saque-fgts/simular` → `/fgts` → `/external/caixa/v1/fgts/1` (`↗ EXTERNO · Caixa`) + `/capacidades/painel-dividas/1/simular`. |
| CA137-01 | `test_ca136_ca137_...` | Recusa `422` sem `ciente_condicoes: true`; com ciência formal retorna `HTTP 201`, chama `POST /external/caixa/v1/fgts/1/bloquear` (`↗ EXTERNO · Caixa`), reduz `saldos_fgts.saldo_disponivel`, grava contrato `SAQUE_FGTS` + 2 parcelas anuais, credita conta 1 (`1000.00` → `2000.00`) e lança `EMPRESTIMO_CREDITO` no extrato. |
| CA138-01 | `tests/test_browser.py::test_ca138_saque_fgts_end_to_end_browser` | Fluxo completo no navegador: autorização Caixa → simulação (4 blocos incluindo Painel e `↗ EXTERNO · Caixa`) → ciência formal → contratação (5 blocos incluindo `/bloquear`) → `Visualizar parcelas` (2 anuais) → saldo `R$ 2.000,00` na Home → `Saque FGTS #` em **Meus contratos**. |
| RNF-57 | `test_ca82_01_ten_tables_and_closed_routes` + suíte completa (44 testes) | OpenAPI 3.0.3 válido com **33 caminhos / 35 operações**, 22 tabelas SQLite, migração aditiva segura de `codigo_modalidade` e Constituição intacta. |
