# Validação do CHG-40 — Base de Antecipação de Crédito (13º Salário e Restituição IR)

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **38 passed**, 0 failed, 0 skipped (36,02s).
   - **Cobertura principal do CHG-40:**
     - `test_ca82_01_ten_tables_and_closed_routes`: 14 tabelas (`ALL_TABLES`), FKs íntegras e OpenAPI 3.0.3 com exatamente **21** rotas;
     - `test_ca104_ca105_ca106_anticipation_receita_and_migration`: valida encadeamento HTTP `GET /api/v1/clientes/2/restituicao-ir` → `GET /external/receita/v1/irpf/2` (`EXTERNA_RECEITA_FEDERAL` / `"Receita Federal"`), isolamento `403`, regras reais de 13º (vínculo + `banco_recebimento_salario` + admissão ≥ 90 dias + `avos_13`) e IR (`banco_destino_restituicao == 'BANESTES'` + `A_RECEBER`) nos 3 perfis + caso de borda (`AUTONOMO` + `MALHA_FINA` → `ANTECIPACAO_CREDITO` desabilitada) + migração aditiva segura de banco anterior sem `banco_recebimento_salario` nem `restituicoes_ir`;
     - `test_ca98_01_profile_shows_employment_and_fgts` e `test_ca102_01_loans_lists_modalities_menu_style_by_profile` (Playwright / Chromium): confirmam exibição de `banco_recebimento_salario` e Restituição IR em **Meu perfil**, resumo de 13º/IR em **Empréstimos**, ambos os cards externos (`↗ EXTERNO · Caixa` e `↗ EXTERNO · Receita Federal`) no Fluxo e `API EXTERNA · RECEITA FEDERAL` no Raio-X.
2. **Constituição:** `sdd/01-constitution.md` preservada sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
