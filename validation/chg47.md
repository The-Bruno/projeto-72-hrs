# Validação local — CHG-47 (Linguagem amigável ao cliente no Painel de Dívidas e modais)

- **Data:** 28/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **41 passed, 0 failed, 0 skipped** (49.21s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA130-01 | `tests/test_browser.py::test_ca126_ca129_self_service_painel_dividas_connect_filters_and_charts` | `#screen` no Painel de Dívidas e nos modais de autorização de Open Finance e SCR não exibe `Pipeline Medallion`, `Bronze`, `Silver`, `Gold`, `Retenção 5 anos`, `(Core)`, `TERMO_OPEN_FINANCE_V1`, `TERMO_SCR_BACEN_V1` ou `data/hora UTC`; exibe orientação amigável para cancelar em **Menu → Autorizações externas**. |
| CA131-01 | `test_ca126_ca129_...` | `#response-json` do Raio-X da API continua exibindo `duplicatas_removidas: 1` e `BCB_5_ANOS_IMUTAVEL` integralmente. |
| RNF-55 | Suíte completa (41 testes) | 22 tabelas SQLite, 29 caminhos / 31 operações OpenAPI 3.0.3 e Constituição preservados. |
