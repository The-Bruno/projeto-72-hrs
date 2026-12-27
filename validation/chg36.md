# Validação do CHG-36 — Dados profissionais e saldo FGTS

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4), com Pedro Poupador como `SERVIDOR_ESTATUTARIO`.

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **34 passed**, 0 failed, 0 skipped (26,42s).
   - **Cobertura principal do CHG-36:**
     - `test_ca82_01_ten_tables_and_closed_routes`: 12 tabelas no banco novo (`ALL_TABLES`), integridade referencial válida e OpenAPI 3.0.3 com exatamente **17** rotas;
     - `test_ca96_ca97_professional_data_and_fgts_rules`: valida `CLT_PRIVADO` (Carlos, R$ 4.000,00 / FGTS R$ 4.500,00), `CLT_PUBLICO` (Mariana, R$ 6.000,00 / FGTS R$ 18.000,00) e `SERVIDOR_ESTATUTARIO` (Pedro, R$ 8.000,00 / `possui_fgts: false`), enriquecimento de `GET /api/v1/clientes/{id}`, isolamento `403` entre titulares, constraints SQLite (`tipo_vinculo`, `salario_mensal`, `saldo_disponivel <= saldo_total`) e abertura compatível de banco anterior com 10 tabelas sem perda de dados;
     - `test_ca98_01_profile_shows_employment_and_fgts` (Playwright / Chromium): confirma **Menu → Meu perfil** exibindo vínculo, salário e situação do FGTS para os 3 perfis e registrando as 2 chamadas HTTP reais no Fluxo;
     - `test_ca91_menu_without_deposit_withdraw_and_pix_flow`: confirma itens exatos do Menu incluindo **Meu perfil** e mantendo **Depósito**/**Saque** ausentes.
2. **Constituição e compatibilidade:** `sdd/01-constitution.md` intacta; `runtime/simulador.db` existente compatível na abertura (acionar **Opções → Resetar Demo** na tela para carregar os registros iniciais de `dados_profissionais` e `saldos_fgts` no banco local pré-existente).
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
