# Validação do CHG-37 — Endpoint externo simulado da Caixa (FGTS) e destaque no Fluxo

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **35 passed**, 0 failed, 0 skipped (28,06s).
   - **Cobertura principal do CHG-37:**
     - `test_ca82_01_ten_tables_and_closed_routes`: OpenAPI 3.0.3 válido com exatamente **18** rotas;
     - `test_ca99_ca100_external_caixa_fgts_and_origin_classifier`: valida encadeamento HTTP real `GET /api/v1/clientes/1/fgts` (`INTERNA`) → `GET /external/caixa/v1/fgts/1` (`EXTERNA_CAIXA` / `"Caixa"`, `parent_call_id` vinculado), ausência de FGTS para Pedro, isolamento `403` no endpoint externo e classificador reutilizável `origin_info` para futuros `/external/open-finance/...` e `/external/scr/...` (`"Bacen"`);
     - `test_ca98_01_profile_shows_employment_and_fgts` (Playwright / Chromium): confirma 3 cards no Fluxo ao abrir **Menu → Meu perfil**, card externo com classe `.is-external`, borda diferenciada e tag **`↗ EXTERNO · Caixa`**, conector causal SVG, badge **`API EXTERNA · CAIXA`** no Raio-X ao clicar no card e marcador `↗ EXTERNA` no popup de Histórico.
2. **Banco e Constituição:** 12 tabelas e `sdd/01-constitution.md` preservados sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
