# Validação local — CHG-46 (Tela self-service do Painel de Dívidas, conexão Open Finance/SCR e gráficos Chart.js)

- **Data:** 27/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **41 passed, 0 failed, 0 skipped** (48.58s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA126-01 | `tests/test_browser.py::test_ca126_ca129_self_service_painel_dividas_connect_filters_and_charts` | Banner da Home abre `Painel de Dívidas` em 1 bloco (`CORE_BANESTES`), exibe botões `Conectar` para Open Finance e SCR, autoriza cada fonte via `#consent-modal`, recarrega exibindo `↗ EXTERNO · Open Finance · Bacen` e `↗ EXTERNO · SCR · Bacen`, `50,00%`, `1 duplicata removida` e alerta `Res. BCB 601, Art. 7º, IV`. |
| CA128-01 | `test_ca126_ca129_...` | Sub-tela `Detalhamento e filtros` lista 5 obrigações (com `Cheque especial` e `Deduplicado`), filtra por Instituição (`SICOOB` → 3 itens) e Modalidade (`CHEQUE_ESPECIAL` → 1 item) sem chamadas HTTP redundantes. |
| CA129-01 | `test_ca126_ca129_...` | Sub-tela `Gráficos de evolução` dispara 1 único bloco (`/evolucao`) e monta 2 instâncias Chart.js (`#debt-total-chart` e `#debt-pct-chart` com linha de alerta 40%). |
| RNF-54 | Suíte completa (41 testes) | 22 tabelas SQLite, 29 caminhos / 31 operações OpenAPI 3.0.3, Chart.js 100% inline e Constituição preservados. |
