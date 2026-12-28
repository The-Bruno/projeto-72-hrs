# CHG-47 — Linguagem amigável ao cliente no Painel de Dívidas e nos modais de autorização

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (41 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Remover jargões técnicos de engenharia de dados e auditoria da **interface voltada ao cliente final no smartphone**, mantendo **100% dos metadados técnicos, Medallion e auditoria de 5 anos intactos no banco SQLite e no Raio-X da API**:

1. **Tela `Painel de Dívidas` (`screens.debtPanel()`):**
   - Remover o bloco visual `.medallion-pill` (*"Pipeline Medallion: Bronze (...) → Silver (...) → Gold · Retenção 5 anos (...)"*) da tela do smartphone (os campos `arquitetura_dados` e `auditoria` permanecem no JSON exibido no Raio-X da API).
   - Ajustar rótulos técnicos para linguagem natural ao cliente:
     - `Resumo consolidado (Gold)` → **`Resumo consolidado`**;
     - `Banestes (Core)` → **`Banestes`**;
     - `Open Finance · Bacen` / `SCR · Bacen` mantêm nomes reconhecíveis ao cliente (`Open Finance` / `SCR (Banco Central)`).
2. **Modais de autorização externa (`consentModalHTML()` — Open Finance, SCR, Caixa FGTS e Receita Federal):**
   - Remover os textos técnicos (*"Órgão externo: ... · Termo TERMO_... Registro auditável com data/hora UTC e retenção de 5 anos."*).
   - Substituir por orientação direta e humana: **`"Você pode cancelar esta autorização a qualquer momento em Menu → Autorizações externas."`** *(todos os campos técnicos continuam gravados em `autorizacoes_servicos_externos` e visíveis no Raio-X da API)*.
3. **Sub-telas `Detalhamento e filtros` e `Gráficos de evolução`:**
   - Em `Detalhamento e filtros`, trocar o selo técnico `Deduplicado` por **`Consolidado (Open Finance + SCR)`**.
   - Em `Gráficos de evolução`, remover a referência técnica ao código de evidência no rodapé, deixando texto simples: **`"Evolução dos últimos 6 meses com marcação de alerta em 40% da renda."`**

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Limpeza de jargões técnicos na interface do smartphone (`app/static/js/app.js`) em `debtPanel`, `debtDetails`, `debtCharts` e `consentModalHTML`. | Remoção de campos no backend, banco ou Raio-X da API (`arquitetura_dados`, `auditoria`, `versao_termo`, `retencao_ate` e `hash_sha256` continuam 100% intactos). |
| Atualização dos testes Playwright (`tests/test_browser.py`) verificando ausência de jargões técnicos no celular e preservação no Raio-X. | Alterações no schema SQLite (22 tabelas), rotas OpenAPI (29/31) ou Constituição. |

## 2. Requisitos

- **RF-130** · Não exibir jargões internos (`Pipeline Medallion`, `Bronze`, `Silver`, `Gold`, `TERMO_*`, `data/hora UTC`, `retenção de 5 anos`, `Evidência auditável`, `Core`) nas telas voltadas ao cliente final do Painel de Dívidas e dos modais de autorização `#consent-modal`.
- **RF-131** · Exibir no modal `#consent-modal` a orientação clara *"Você pode cancelar esta autorização a qualquer momento em Menu → Autorizações externas."* e preservar integralmente no JSON do **Raio-X da API** os blocos `arquitetura_dados` (Bronze/Silver/Gold/duplicatas) e `auditoria` (retenção 5 anos / SHA-256).
- **RNF-55** · Preservar 22 tabelas SQLite, **29 caminhos / 31 operações** OpenAPI 3.0.3, comportamento funcional do Painel e dos modais e Constituição.

## 3. Critérios de aceite (BDD)

1. **CA130-01 — Painel de Dívidas e modais sem jargão técnico no smartphone.** Dado Carlos abrindo o Painel de Dívidas e os modais de autorização de Open Finance e SCR; Então o texto renderizado em `#screen` **não** contém `Pipeline Medallion`, `Bronze`, `Silver`, `Gold`, `TERMO_OPEN_FINANCE_V1`, `TERMO_SCR_BACEN_V1`, `data/hora UTC` ou `retenção de 5 anos`; os modais exibem a orientação amigável para cancelar em **Menu → Autorizações externas**.
2. **CA131-01 — Raio-X da API preserva integralmente Medallion e auditoria.** Dado Carlos conectando Open Finance e SCR no Painel de Dívidas; Então o `#response-json` do Raio-X da API continua exibindo `arquitetura_dados` (`duplicatas_removidas: 1`, `datalake_bronze_raw`, `datalake_silver_dividas`, `semantic_painel_dividas`) e `auditoria` (`BCB_5_ANOS_IMUTAVEL`, `hash_sha256`).

## 4. Tarefas ordenadas

- [x] **T-354** — Especificar remoção de jargões técnicos da tela do cliente (mantendo-os no Raio-X) em `CHG-47` e sincronizar documentos-base SDD.
- [x] **T-355** — Obter aprovação explícita do usuário para `CHG-47`.
- [x] **T-356** — Atualizar textos em `consentModalHTML()`, `debtPanel()`, `debtDetails()` e `debtCharts()` em `app/static/js/app.js`.
- [x] **T-357** — Atualizar testes Playwright em `tests/test_browser.py`, rodar `pytest` completo (41 aprovados), registrar `validation/chg47.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-47](../../validation/chg47.md).
