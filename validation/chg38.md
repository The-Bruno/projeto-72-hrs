# Validação do CHG-38 — Listagem visual das modalidades de empréstimo

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4), no estilo de lista de linhas do Menu.

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **37 passed**, 0 failed, 0 skipped (32,20s).
   - **Cobertura principal do CHG-38:**
     - `test_ca82_01_ten_tables_and_closed_routes`: 13 tabelas no banco novo (`ALL_TABLES`), integridade referencial válida e OpenAPI 3.0.3 com exatamente **19** rotas;
     - `test_ca101_loan_modalities_by_profile_and_http_chain`: valida elegibilidade diferenciada nos 3 perfis (Carlos `CLT_PRIVADO` sem Consignado e com CLT/FGTS; Mariana `CLT_PUBLICO` com Consignado e CLT habilitados com `condicao_diferenciada: true` + FGTS; Pedro `SERVIDOR_ESTATUTARIO` com Consignado e sem CLT/FGTS), encadeamento HTTP real `/modalidades-emprestimo` → `/dados-profissionais` + `/fgts` → `/external/caixa/v1/fgts/{id}` (`EXTERNA_CAIXA`) e isolamento `403`;
     - `test_ca102_01_loans_lists_modalities_menu_style_by_profile` (Playwright / Chromium): confirma 7 linhas `.modality-row` estilo Menu para os 3 perfis, atributos `disabled` / habilitados corretos, selo *Condição diferenciada* para Mariana, card `↗ EXTERNO · Caixa` no Fluxo, e ausência de ação de contratação ao clicar em modalidade habilitada;
     - `test_ca89_01_switch_profiles_and_inspect_loans` e `test_ca83_ca86_without_account_can_read_cards_and_loans`: seção **Meus contratos** e visualização de parcelas preservadas intactas.
2. **Constituição:** `sdd/01-constitution.md` preservada sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
