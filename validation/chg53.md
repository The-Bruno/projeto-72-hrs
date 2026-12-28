# Validação CHG-53 — Carência Real de 24h no Crédito no Pix (Res. 603) e Relógio Simulado (+24h)

- **Data:** 28/12/2026
- **Branch:** `main`
- **Escopo:** [CHG-53](../sdd/changes/CHG-53-carencia-24h-pix-credito-e-relogio-simulado.md) (`RF-145`, `RF-146`, `RF-147`, `RNF-61`)
- **Aprovação prévia do usuário:** Explícita (`"Aprovo. Publico e publique no github."`) antes da codificação e publicação (`AGENTS.md` §1.4).

## 1. Alterações validadas

1. **Relógio simulado da demo (`app/models.py`, `app/operations.py`, `app/main.py`, `app/http.py`):**
   - Base fixa `2027-07-01T09:41:00Z` (`offset_horas = 0`).
   - Novas rotas técnicas: `GET /api/v1/demo/relogio` e `POST /api/v1/demo/relogio/avancar` (`{"horas": 24}`, `1 <= horas <= 720`).
   - `POST /api/v1/demo/reset` zera automaticamente o relógio simulado para `2027-07-01`.
2. **Bloqueio efetivo da carência de 24h (Res. BCB nº 603):**
   - `carencia_ate` de `CREDITO_NO_PIX` calculado como `agora_simulado + 24h` (`2027-07-02T09:41:00Z`).
   - `POST /api/v1/pix/transferencias` com `forma_pagamento = "CARTAO_CREDITO"` retorna **`HTTP 403 CARENCIA_24H_ATIVA`** enquanto `agora_simulado < carencia_ate`, sem alterar saldo nem limite.
   - Após `POST /api/v1/demo/relogio/avancar` (`+24h`), `agora_simulado >= carencia_ate` libera o uso do cartão normalmente (`HTTP 201`).
3. **Experiência no smartphone e menu `Opções` (`app/templates/index.html`, `app/static/js/app.js`):**
   - Botão **`Opções → Avançar +24h (Res. 603)`** atualizando ao vivo `#phone-date` (`01/07/2027` → `02/07/2027`) e destravando imediatamente a opção **Cartão de crédito** na tela de confirmação do Pix.
   - Aviso amigável na tela de confirmação do Pix enquanto em carência (`data-pix-carencia="true"`), sem exibir o radio de cartão até vencer as 24h.

## 2. Evidência de execução da suíte completa (`pytest`)

```powershell
.venv\Scripts\python.exe -m pytest -v
```

- **47 passed, 0 failed, 0 skipped** em **52,41 s** (Python 3.12.14, pytest 8.3.4), incluindo todo o fluxo E2E no Chromium (`test_ca112_ca113_ca114_offer_consent_popup_preferences_and_pix_credit`).
- Schema preservado: **22 tabelas** SQLite (`ALL_TABLES`).
- Contratos OpenAPI 3.0.3: **35 caminhos / 37 operações** validados por `openapi_spec_validator`.
- Constituição (`sdd/01-constitution.md`): **intacta**; zero arquivos privados no Git.
