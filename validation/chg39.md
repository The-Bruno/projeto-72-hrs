# Validação do CHG-39 — Carregamento sob demanda de "Meus contratos"

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **37 passed**, 0 failed, 0 skipped (35,50s).
   - **Cobertura principal do CHG-39:**
     - `test_ca102_01_loans_lists_modalities_menu_style_by_profile` (Playwright / Chromium): confirma para os 3 perfis que clicar em **Empréstimos** exibe exatamente 4 blocos no Fluxo (`/modalidades-emprestimo`, `/dados-profissionais`, `/fgts` e `↗ EXTERNO · Caixa`) **sem** chamar `/emprestimos`; ao clicar em **Meus contratos**, dispara exatamente `GET /api/v1/clientes/{id}/emprestimos` no Fluxo em tempo real;
     - `test_ca89_01_switch_profiles_and_inspect_loans` e `test_ca83_ca86_without_account_can_read_cards_and_loans`: confirmam contratos, parcelas, estado vazio de Pedro e retorno `Voltar` íntegros.
2. **Backend, banco e Constituição:** 19 rotas OpenAPI 3.0.3, 13 tabelas SQLite e `sdd/01-constitution.md` preservados sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
