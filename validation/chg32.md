# Validação do CHG-32 — Remoção de depósito e saque

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (a partir de `main` em `11676ef`, mantida intacta para reversão imediata)
- **Aprovação:** explícita pelo usuário antes da codificação, incluindo ajuste pontual em `C-03` (`sdd/01-constitution.md`).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **29 passed**, 0 failed, 0 skipped (20,70s).
   - **Cobertura principal do CHG-32:**
     - `test_ca82_01_ten_tables_and_closed_routes`: 10 tabelas `BASICO_1`, OpenAPI 3.0.3 válido com exatamente **15** rotas, ausência de `/api/v1/contas/{id_conta}/depositos` e `/api/v1/contas/{id_conta}/saques` e retorno `HTTP 404` no envelope padrão;
     - `test_ca92_removed_deposit_withdraw_and_exact_pix_refusal`: ausência de `Movement` (`app/models.py`), `Operations.movement` (`app/operations.py`) e rotas em `app/main.py`, além de validação exata de valores e bloqueios via Pix;
     - `test_ca84_03_concurrency_and_pix_rollback`: concorrência com duas transferências Pix paralelas de `R$ 600,00` (`[201, 422]`) e rollback atômico em falha;
     - `test_ca88_01_inline_assets_and_notebook_contract`: ausência de `/depositos`, `/saques` e `data-form="movement"` no HTML/JS inline e notebook Colab válido;
     - `test_ca83_ca87_login_has_real_http_children_and_no_offer_notice` e `test_ca91_menu_without_deposit_withdraw_and_pix_flow`: Home com exatamente 4 atalhos (sem **Depositar**/**Sacar**), Menu com os 6 itens vigentes (sem **Depósito**/**Saque**) e jornada Pix completa no Chromium;
     - `test_ca90_04_restart_preserves_movements_and_reset_reconciles`: persistência após reinício e conciliação pós-reset usando Pix;
     - `test_notebook_four_main_cells_valid_and_reproducible`: geração determinística de `colab/simulador_banestes.ipynb` via `tools/build_notebook.py`.
2. **HTML e CSS:** inspecionados `app/templates/index.html` e `app/static/css/style.css`; confirmada ausência de elementos ou regras CSS exclusivas de depósito/saque.
3. **Banco de dados:** `runtime/simulador.db` e o schema `BASICO_1` (10 tabelas) preservados sem reconstrução destrutiva.
4. **Limites:** execução e validação locais na branch isolada; sem `push` para `origin/main` e sem execução no Google Colab real até autorização explícita do usuário.
