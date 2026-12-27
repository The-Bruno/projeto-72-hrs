# Validação do CHG-34 — Chave Pix ativa para os três usuários

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **32 passed**, 0 failed, 0 skipped (23,73s).
   - **Cobertura principal do CHG-34:**
     - `test_ca94_all_three_users_can_pix_each_other`: valida todas as **6 combinações** de envio entre Carlos, Mariana e Pedro (`HTTP 200` na consulta, `HTTP 201` na transferência, saldos líquidos conciliados, chave `pedro.demo@example.invalid` visível sem mascaramento indevido no trace HTTP e bloqueio `HTTP 422 / MESMO_TITULAR` para Pedro);
     - `test_ca93_01_pix_hides_logged_in_client_keys` (Playwright / Chromium): confirma que Carlos vê Mariana e Pedro, Mariana vê Carlos e Pedro, Pedro vê Carlos e Mariana, e os 3 exibem sua chave própria em **Minhas chaves Pix**;
     - `test_ca83_01_client_without_account_and_two_accounts` e `test_ca83_ca86_without_account_can_read_cards_and_loans`: fixture `without_account` atualizada com remoção de `chaves_pix` da conta 4 preservando integridade referencial.
2. **Contratos, schema e Constituição:** 15 rotas REST OpenAPI 3.0.3, 10 tabelas `BASICO_1` e `sdd/01-constitution.md` preservados.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita. Em bancos locais pré-existentes, **Opções → Resetar Demo** ativa a chave de Pedro no seed.
