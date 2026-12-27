# Validação local — CHG-43 (Título "Preferência de Ofertas", chamada HTTP causal na entrada e scroll fino)

- **Data:** 27/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **39 passed, 0 failed, 0 skipped** (45.12s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA115-01 | `tests/test_browser.py::test_ca83_ca87_login...` + `test_ca112_ca113_ca114...` | `#offer-consent-title` exibe exatamente `Preferência de Ofertas`. |
| CA116-01 | `tests/test_acceptance_sdd.py::test_ca83_02_entry_uses_only_client_and_accounts` | `POST /api/v1/sessao/entrar` encadeia 3 chamadas HTTP loopback filhas (`/clientes/{id}`, `/contas`, `/preferencias-ofertas`, `servico_destino='preferencias'`); cliente bloqueado (`409`) não chama `/contas` nem `/preferencias-ofertas`. |
| CA117-01 | `tests/test_acceptance_sdd.py` + `tests/test_browser.py` | Fluxo exibe os 4 blocos (`Entrada`, `Entrada → Clientes`, `Entrada → Contas`, `Entrada → Preferências de Ofertas`); ao clicar no 4º bloco, o Raio-X exibe `data_referencia: "2027-07-01"`, `vigencia_resolucoes` (`bcb_602`, `bcb_603`, `em_vigor: true`) e `pendente_configuracao_inicial: true`. |
| RNF-51 | `style.css` + regressão completa (39 testes) | `.offer-notice > section` usa `scroll-behavior: smooth`, `scrollbar-width: thin` e barra de `5px` arredondada; 16 tabelas, 25 caminhos / 27 operações e Constituição preservados. |
