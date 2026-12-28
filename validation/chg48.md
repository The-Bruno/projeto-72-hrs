# Validação local — CHG-48 (Simulador de custos, projeção futura e alertas de risco no Painel de Dívidas)

- **Data:** 28/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **42 passed, 0 failed, 0 skipped** (49.73s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA132-01 | `tests/test_acceptance_sdd.py::test_ca132_ca133_painel_simulator_costs_alerts_and_audit` | Mariana (`10%`) simulando Consignado R$ 6.000/12x usa taxa diferenciada `CLT_PUBLICO` (`0.0135`), retorna `APROVAVEL`, 6 meses em `evolucao_futura`, `ciencia_formal_obrigatoria = true` e 1 bloco no trace; simulando Crédito Pessoal R$ 25.000/12x ultrapassa `40%`, dispara `COMPROMETIMENTO_40_PCT` e retorna `BLOQUEADO_RISCO`. |
| CA133-01 | `test_ca132_ca133_...` | Pedro (poupança R$ 50k) simulando Crédito Pessoal dispara `SUITABILITY` (Art. 7º, I); Carlos (`50%` + atraso 45d) dispara `COMPROMETIMENTO_40_PCT` e `ENDIVIDAMENTO_DESPROPORCIONAL` (`BLOQUEADO_RISCO`); todas as 4 simulações gravam `SIMULACAO_CREDITO` em `evidencias_painel_dividas`. |
| CA134-01 | `tests/test_browser.py::test_ca126_ca129_self_service_painel_dividas_connect_filters_and_charts` | Opção `Simular novo crédito` no Painel dispara 1 bloco (`/simular`), exibe resultados, alerta de `40%`, gráfico `<canvas id="sim-future-chart">` em Chart.js, checkbox de ciência formal e zero jargão técnico no smartphone. |
| RNF-56 | `test_ca82_01_ten_tables_and_closed_routes` + suíte completa (42 testes) | OpenAPI 3.0.3 válido com **30 caminhos / 32 operações**, 22 tabelas SQLite, precisão exata em `Decimal`/centavos e Constituição intacta. |
