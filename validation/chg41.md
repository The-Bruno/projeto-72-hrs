# Validação do CHG-41 — Autorização auditável de serviços externos e elegibilidade sob demanda

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4), incluindo trilha *append-only* de auditoria com `evidencia_id`, `correlation_id`, IP, `user_agent`, termo/finalidade, retenção de 5 anos, `hash_sha256` e triggers contra `UPDATE`/`DELETE`.

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **37 passed**, 0 failed, 0 skipped (35,77s).
   - **Cobertura principal do CHG-41:**
     - `test_ca82_01_ten_tables_and_closed_routes`: 15 tabelas (`ALL_TABLES`), integridade referencial válida e OpenAPI 3.0.3 com **24 caminhos / 25 operações**;
     - `test_ca107_ca108_ca110_consent_append_only_and_on_demand_eligibility`: valida catálogo leve `/api/v1/modalidades-emprestimo` (1 chamada), elegibilidade de modalidades internas sem chamadas externas, bloqueio `HTTP 403` (`AUTORIZACAO_EXTERNA_NECESSARIA`) sem chamar Caixa/Receita antes de autorizar, gravação *append-only* com `evidencia_id`/`correlation_id`/`hash_sha256`/`retencao_ate` (+5 anos), bloqueio de `UPDATE`/`DELETE` pelos triggers SQLite, liberação após autorização com encadeamento até `/external/caixa/...` e `/external/receita/...`, revogação *append-only* voltando a exigir autorização e migração aditiva segura de banco anterior;
     - `test_ca98_01_profile_shows_only_employment_data` (Playwright / Chromium): confirma **Menu → Meu perfil** exibindo apenas `dados-profissionais` (1 bloco no Fluxo), sem FGTS nem IR;
     - `test_ca109_ca110_consent_revocation_and_on_demand_modalities` (Playwright / Chromium): confirma **Empréstimos** com 1 bloco no Fluxo e 7 modalidades habilitadas, modal de autorização para **Saque FGTS** (Caixa) e **Antecipação de Crédito** (Receita Federal), exibição contextual do saldo FGTS (`R$ 4.500,00`) e restituição IR (`R$ 3.800,00`), tags `↗ EXTERNO · Caixa` e `↗ EXTERNO · Receita Federal`, revogação em **Menu → Autorizações externas** e reabertura automática do modal de autorização no acesso seguinte.
2. **Constituição:** `sdd/01-constitution.md` preservada sem alteração.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
