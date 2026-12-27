# Validação local — CHG-44 (Atalhos Home, olho SVG, Painel de Dívidas e popup Minhas contas)

- **Data:** 27/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **39 passed, 0 failed, 0 skipped** (43.58s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA118-01 | `tests/test_browser.py::test_ca83_ca87_login...` | 6 atalhos na Home (`Extrato`, `Pix`, `Cartões`, `Empréstimos`, `Preferências`, `Minhas contas`), sem botão secundário antigo, banner exibindo `Painel de Dívidas` e controle de saldo com SVG alternando `#icon-eye` / `#icon-eye-off`. |
| CA118-02 | `tests/test_browser.py::test_ca112_ca113_ca114...` | Atalho `Preferências` (abaixo de `Extrato`) chama `GET /api/v1/clientes/1/preferencias-ofertas` e abre **Preferências de Ofertas**. |
| CA121-01 | `tests/test_acceptance_sdd.py::test_ca83_02...` + `tests/test_browser.py::test_ca83_multiple_accounts_and_local_android` | `POST /api/v1/sessao/entrar` encadeia apenas `/clientes/{id}` e `/preferencias-ofertas` (3 blocos, sem `/clientes/{id}/contas`), retornando `conta_selecionada` padrão; clicar no ícone `Minhas contas` dispara `GET /api/v1/clientes/1/contas` sob demanda, abre `#accounts-modal` e atualiza o saldo da Home para `500,00` ao escolher a poupança. |
| RNF-52 | Suíte completa (39 testes) | 16 tabelas SQLite, 25 caminhos / 27 operações OpenAPI 3.0.3 e Constituição preservados. |
