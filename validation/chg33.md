# Validação do CHG-33 — Bloqueio de Pix para o mesmo titular

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **31 passed**, 0 failed, 0 skipped (23,61s).
   - **Cobertura principal do CHG-33:**
     - `test_ca93_01_pix_hides_logged_in_client_keys` (Playwright / Chromium): confirma que na tela **Pix** Carlos vê apenas `mariana.demo@example.invalid`, Mariana vê apenas `carlos.demo@example.invalid`, Pedro vê ambas, e **Minhas chaves Pix** segue exibindo a chave do próprio titular;
     - `test_ca93_pix_blocks_self_transfer_and_self_lookup`: confirma `HTTP 422` (`MESMO_TITULAR`) na consulta (`POST /api/v1/pix/consultas`) de chave própria e na tentativa de transferência (`POST /api/v1/pix/transferencias`) tanto da mesma conta (1→1) quanto entre contas próprias do mesmo titular (Poupança 2→Corrente 1), preservando saldos e mantendo Pix entre titulares distintos (Mariana→Carlos) em `HTTP 201`.
2. **Contratos, schema e Constituição:** 15 rotas REST OpenAPI 3.0.3, 10 tabelas `BASICO_1` e `sdd/01-constitution.md` preservados sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita do usuário.
