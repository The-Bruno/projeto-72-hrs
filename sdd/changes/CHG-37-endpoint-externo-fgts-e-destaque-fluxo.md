# CHG-37 — Endpoint externo simulado da Caixa (FGTS) e destaque visual no Fluxo

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Modelar a consulta ao saldo FGTS como uma chamada HTTP real da API Interna do Banestes para um **endpoint externo simulado da Caixa (`GET /external/caixa/v1/fgts/{id_cliente}`)** e estabelecer um **padrão visual diferenciado no Fluxo em tempo real** (borda destacada + tag explícita de endpoint externo) reutilizável para todas as futuras integrações externas (como Open Finance e SCR do Bacen).

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Nova rota simulada `GET /external/caixa/v1/fgts/{id_cliente}` (tag `Integrações Externas`), invocada via HTTP loopback por `GET /api/v1/clientes/{id_cliente}/fgts`. | Endpoints de Open Finance, SCR do Bacen, Data Lake Medallion ou novas modalidades de crédito (apenas o padrão visual/classificador genérico `/external/*` fica pronto para reuso futuro). |
| Captura de `/external/*` no middleware de trace (`app/http.py`) e campos técnicos `origem_api` / `entidade_externa` (`INTERNA` vs. `EXTERNA_CAIXA` / `"Caixa"`, com suporte genérico a futuros `/external/*` como `"Bacen"`). | Alterações no schema SQLite (12 tabelas preservadas) ou na Constituição (`sdd/01-constitution.md`). |
| Destaque visual no **Fluxo em tempo real** (`app/static/js/app.js` e `app/static/css/style.css`): borda diferenciada (estilo externo em teal com borda tracejada + filete lateral) + tag curta indicando o órgão/origem externa (**`↗ EXTERNO · Caixa`** agora; **`↗ EXTERNO · Bacen`** futuramente para Open Finance/SCR). | Chamadas de rede reais para a Caixa ou qualquer serviço externo real. |

## 2. Requisitos

- **RF-99** · Encadear `GET /api/v1/clientes/{id_cliente}/fgts` (API Interna) para `GET /external/caixa/v1/fgts/{id_cliente}` (API Externa simulada da Caixa) por HTTP/TCP real em loopback, propagando `X-Correlation-ID`, `X-Interacao-ID` e `X-Parent-Call-ID`, mantendo o mesmo payload de retorno `{possui_fgts, fgts}` e isolamento por titular (`403`).
- **RF-100** · Identificar toda requisição `/external/*` como API externa no `meta.origem_api`, `meta.entidade_externa` e no evento `HTTP_CALL_V1` do trace (ex.: `origem_api: "EXTERNA_CAIXA"`, `entidade_externa: "Caixa"`; futuros `/external/open-finance/*` e `/external/scr/*` mapeados para `entidade_externa: "Bacen"`), exibindo automaticamente:
  - No **Fluxo em tempo real**: card com **borda diferenciada** (`.flow-block.is-external`) e **tag curta com a entidade externa** (**`↗ EXTERNO · Caixa`**, e futuramente **`↗ EXTERNO · Bacen`**, etc.), ligado por seta causal ao endpoint interno chamador;
  - No **Raio-X da API** e no **Histórico**: badge `API EXTERNA · CAIXA` e marcador `↗ EXTERNA` ao selecionar a chamada externa.
- **RNF-45** · Estabelecer uma convenção extensível baseada no prefixo `/external/{provedor}/...` para que futuras integrações (como `/external/open-finance/...` e `/external/scr/...` do Bacen) herdem automaticamente a captura no trace, a marcação `EXTERNA_*` e o destaque visual de borda + tag no Fluxo sem retrabalho de CSS/JS.

## 3. Impacto técnico

- **API e Transporte (`app/main.py`, `app/http.py`):**
  - Inventário REST passa de **17** para **18** operações (14 internas de negócio + 1 externa simulada + 3 técnicas).
  - `GET /api/v1/clientes/{id_cliente}/fgts` valida o cliente (`client(request, id_cliente)`) e chama `await transport.call(request, 'GET', f'/external/caixa/v1/fgts/{id_cliente}')`.
  - `GET /external/caixa/v1/fgts/{id_cliente}` valida o contexto do titular e retorna `operations.fgts(id_cliente)`.
  - `app/http.py`:
    - `install_capture` captura tanto `/api/v1/` quanto `/external/`;
    - Nova função `origin_info(path)` classifica `/api/v1/*` como `INTERNA` e `/external/*` como `EXTERNA_*` + `entidade_externa` (mapeando `/external/caixa/` → `EXTERNA_CAIXA` / `"Caixa"`, futuros `/external/open-finance/` e `/external/scr/` → `"Bacen"`, e derivando automaticamente outros provedores sob `/external/*`);
    - `response()` inclui `origem_api` (e `entidade_externa` quando externa) em `meta`, e `Trace.begin` inclui `origem_api` e `entidade_externa` no evento `HTTP_CALL_V1`.
- **Frontend (`app/static/js/app.js`, `app/static/css/style.css`):**
  - `app/static/js/app.js`: renderizar a tag `<span class="flow-external-tag">` (ex.: `↗ EXTERNO · Caixa`) e aplicar a classe `is-external` quando `call.origem_api?.startsWith('EXTERNA') || call.endpoint?.startsWith('/external/')`; adicionar rótulo amigável para `externa_caixa` (`Caixa · FGTS`) em `serviceLabels` e na `aria-label` do card.
  - `app/static/css/style.css`: estilizar `.flow-block.is-external` com borda diferenciada (ex.: borda tracejada teal `#007d65` + filete lateral `#007d65` e fundo suave `#eefaf7`) e `.flow-external-tag` (pill compacta em alto contraste `#006850`/`#d7f6ec`).
- **Testes e docs:** atualizar contagem OpenAPI (`17` → `18`), `README.md`, `app/README.md` e adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`.

## 4. Critérios de aceite (BDD)

1. **CA99-01 — Encadeamento HTTP real interno → Caixa (FGTS).** Dado Carlos Devedor (`X-Cliente-ID: 1`); Quando chamar `GET /api/v1/clientes/1/fgts` com `X-Interacao-ID`; Então a resposta retorna `HTTP 200` com `possui_fgts: true` e `"4500.00"`, e o trace da interação registra 2 chamadas HTTP reais: pai `GET /api/v1/clientes/1/fgts` (`origem_api: "INTERNA"`) e filho `GET /external/caixa/v1/fgts/1` (`origem_api: "EXTERNA_CAIXA"`, `entidade_externa: "Caixa"`, `parent_call_id == call_id` do pai).
2. **CA99-02 — Ausência de FGTS e isolamento de titular no endpoint externo.** Dado Pedro Poupador (`X-Cliente-ID: 3`); Quando consultar `GET /api/v1/clientes/3/fgts`; Então o encadeamento até `/external/caixa/v1/fgts/3` retorna `HTTP 200` com `possui_fgts: false` e `fgts: null`; e tentativa de Carlos acessar `/external/caixa/v1/fgts/2` retorna `HTTP 403`.
3. **CA100-01 — Borda diferenciada e tag da entidade externa no Fluxo em tempo real.** Dado o smartphone aberto no navegador; Quando o cliente abrir **Menu → Meu perfil**; Então o Fluxo exibe 3 cards: `Clientes` (`dados-profissionais`), `Clientes` (`fgts`) e o card filho `Clientes → Caixa · FGTS` (`GET /external/caixa/v1/fgts/{id}`) com a classe `.is-external`, borda estilizada distinta dos cards internos e tag visível **`↗ EXTERNO · Caixa`**, conectado por seta causal ao card `fgts`.
4. **CA100-02 — Raio-X e Histórico destacam a chamada externa.** Dada a interação de **Menu → Meu perfil** concluída; Quando clicar no card externo da Caixa no Fluxo; Então o badge do Raio-X muda para `API EXTERNA · CAIXA` (classe `.external`), exibindo o JSON retornado com `meta.origem_api = "EXTERNA_CAIXA"`, e o popup de Histórico marca o item com `↗ EXTERNA`.
5. **CA100-03 — Padrão reutilizável para futuras APIs externas (Bacen, etc.).** Dada a função de classificação em `app/http.py`; Quando avaliar caminhos futuros sob `/external/open-finance/...` ou `/external/scr/...`; Então ambos são classificados como `EXTERNA_*` com `entidade_externa = "Bacen"` (tag **`↗ EXTERNO · Bacen`**), sem precisar alterar CSS nem lógica de renderização do Fluxo.

## 5. Tarefas ordenadas

- [x] **T-306** — Inspecionar `http.py`, `main.py`, `app.js` e `style.css`; criar `CHG-37` e sincronizar documentos-base SDD.
- [x] **T-307** — Obter aprovação explícita do usuário para `CHG-37`.
- [x] **T-308** — Implementar `GET /external/caixa/v1/fgts/{id_cliente}`, encadeamento loopback em `/fgts` e classificação `origem_api`/`entidade_externa` em `app/http.py` e `app/main.py`.
- [x] **T-309** — Aplicar borda diferenciada e tag `↗ EXTERNO · Caixa` nos cards do Fluxo (`app/static/js/app.js` e `app/static/css/style.css`) e atualizar `README.md`/`app/README.md`.
- [x] **T-310** — Adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (35 aprovados), registrar `validation/chg37.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-37](../../validation/chg37.md).
