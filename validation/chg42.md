# Validação local — CHG-42 (Consentimento seletivo Res. 602/603 e Pix com cartão condicional)

- **Data:** 27/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **39 passed, 0 failed, 0 skipped** (46.97s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA111-01 | `tests/test_acceptance_sdd.py::test_ca111_ca114_offer_consents_append_only_and_conditional_pix_credit` | Tabela *append-only* `consentimentos_ofertas` grava 8 registros individuais (`2 AUTORIZADA`, `6 RECUSADA`), `carencia_ate` (+24h) em `CREDITO_NO_PIX`, retenção +5 anos, `hash_sha256` (64 chars), triggers SQLite bloqueiam `UPDATE`/`DELETE`, e revogação grava nova linha `REVOGADA`. |
| CA112-01 | `tests/test_browser.py::test_ca112_ca113_ca114_offer_consent_popup_preferences_and_pix_credit` | Barra superior exibe `01/07/2027`; 1º acesso abre `#offer-consent-modal` com 8 checkboxes desmarcados e sem "Marcar todas"; aviso pós-salvamento orienta **Menu → Preferências de Ofertas**; relogin não reabre o popup. |
| CA113-01 | `tests/test_browser.py::test_ca112_ca113_ca114_offer_consent_popup_preferences_and_pix_credit` | **Menu → Preferências de Ofertas** permite habilitar e revogar `CREDITO_NO_PIX` individualmente com exibição de carência 24h e histórico de 5 anos. |
| CA114-01 | `tests/test_acceptance_sdd.py` + `tests/test_browser.py` | Sem consentimento Res. 603, cartão fica oculto no Pix e `POST /api/v1/pix/transferencias` com `CARTAO_CREDITO` retorna `HTTP 403` (`CREDITO_NO_PIX_NAO_AUTORIZADO`); com consentimento, exibe opção de cartão, debita `R$ 50,00` do limite (`3.000,00` → `2.950,00`), preserva saldo da conta (`1.000,00`) e credita integralmente Mariana (`2.050,00`). |
| RNF-50 | `test_ca82_01_ten_tables_and_closed_routes` + migração aditiva | OpenAPI 3.0.3 válido com **25 caminhos / 27 operações**, 16 tabelas no SQLite, cartão ativo para Mariana no seed (`final 2002`, `R$ 4.000,00`), migração aditiva sem perda de dados e Constituição intacta. |
