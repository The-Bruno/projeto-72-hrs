# CHG-43 — Título "Preferência de Ofertas" e chamada HTTP causal de preferências na entrada

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (39 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Tornar explícita no **Fluxo em tempo real** e no **Raio-X da API** a justificativa técnica e regulatória para a abertura automática do popup de ofertas na entrada do app, além de ajustar o título exibido no modal:

1. **Ajuste de título do popup:** alterar o cabeçalho de `#offer-consent-modal` de `"Preferências de ofertas (Res. 602 e 603)"` para **`"Preferência de Ofertas"`**.
2. **Chamada HTTP real na entrada (`POST /api/v1/sessao/entrar`):** substituir a leitura direta ao SQLite (`offer_preferences_flags`) por uma chamada HTTP loopback real a `GET /api/v1/clientes/{id_cliente}/preferencias-ofertas`. Com isso, o **Fluxo em tempo real** exibe os **4 blocos causais** da entrada:
   - `Entrada` (`POST /api/v1/sessao/entrar`)
   - `Entrada → Clientes` (`GET /api/v1/clientes/{id}`)
   - `Entrada → Contas` (`GET /api/v1/clientes/{id}/contas`)
   - **`Entrada → Preferências de Ofertas`** (`GET /api/v1/clientes/{id}/preferencias-ofertas`)
3. **Data de referência e vigência no contrato JSON:** incluir em `GET/POST /api/v1/clientes/{id_cliente}/preferencias-ofertas` os campos `"data_referencia": "2027-07-01"` (alinhada à data `01/07/2027` exibida na barra superior do celular) e `"vigencia_resolucoes": {"bcb_602": "2027-03-31", "bcb_603": "2027-07-01", "em_vigor": true}`, comprovando no Raio-X por que o popup foi exibido nessa data quando `pendente_configuracao_inicial` é `true`.
4. **Barra de rolagem fina e suave no popup (`.offer-notice > section`):** estilizar o scroll interno do modal em `app/static/css/style.css` (`scroll-behavior: smooth`, `scrollbar-width: thin`, `::-webkit-scrollbar` de `5px`, trilha transparente e polegar discreto arredondado), eliminando a barra nativa grosseira do navegador.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Alteração do título do `#offer-consent-modal` para **`Preferência de Ofertas`** em `app/static/js/app.js` e scroll fino/suave (5px) em `.offer-notice > section` (`app/static/css/style.css`). | Alterações de estrutura do popup (mantém os checkboxes individuais das 7 modalidades + seção Pix Res. 603 do CHG-42). |
| Encadeamento HTTP real `POST /api/v1/sessao/entrar` → `GET /api/v1/clientes/{id}/preferencias-ofertas` em `app/main.py`. | Alterações de schema SQLite (16 tabelas preservadas) ou adição/remoção de rotas (25 caminhos / 27 operações preservados). |
| Campos `data_referencia` e `vigencia_resolucoes` no retorno de `get_offer_preferences` (`app/operations.py`). | Alterações na Constituição (`sdd/01-constitution.md`). |
| Atualização dos testes BDD e Playwright para os 4 blocos do login, título e metadados de vigência. | Open Finance, SCR e regras das 7 modalidades de crédito. |

## 2. Requisitos

- **RF-115** · Exibir o título **`Preferência de Ofertas`** no modal `#offer-consent-modal`.
- **RF-116** · Fazer `POST /api/v1/sessao/entrar` consultar `GET /api/v1/clientes/{id_cliente}/preferencias-ofertas` via HTTP loopback real (com o mesmo `correlation_id` e `parent_call_id` da entrada), expondo `Entrada → Preferências de Ofertas` no Fluxo em tempo real e usando `pendente_configuracao_inicial` e `credito_no_pix_autorizado` dessa resposta.
- **RF-117** · Retornar `data_referencia` (`"2027-07-01"`) e `vigencia_resolucoes` (`{"bcb_602": "2027-03-31", "bcb_603": "2027-07-01", "em_vigor": true}`) no payload de `/api/v1/clientes/{id_cliente}/preferencias-ofertas`.
- **RNF-51** · Preservar 16 tabelas SQLite, **25 caminhos / 27 operações** OpenAPI 3.0.3, trilha *append-only* de 5 anos, bloqueio `403` no Pix sem consentimento Res. 603 e Constituição; aplicar rolagem suave e discreta (`5px`, `scrollbar-width: thin`, `scroll-behavior: smooth`) no container `.offer-notice > section`.

## 3. Critérios de aceite (BDD)

1. **CA115-01 — Título do popup.** Dado Carlos entrando pela primeira vez no navegador; Então `#offer-consent-title` exibe exatamente **`Preferência de Ofertas`**.
2. **CA116-01 — Encadeamento HTTP causal na entrada.** Dado um cliente ativo entrando via `POST /api/v1/sessao/entrar`; Quando consultar o trace da interação; Então existem 4 chamadas com o mesmo `correlation_id` e `parent_call_id` apontando para a raiz: `/api/v1/sessao/entrar`, `/api/v1/clientes/{id}`, `/api/v1/clientes/{id}/contas` e `/api/v1/clientes/{id}/preferencias-ofertas` (`servico_destino = 'preferencias'`). Se o cliente estiver bloqueado (`409`), nem `/contas` nem `/preferencias-ofertas` são chamadas.
3. **CA117-01 — Data de referência e vigência no Raio-X e Fluxo.** Dado Carlos no navegador clicando em **Entrar**; Então o Fluxo exibe os 4 blocos (`Entrada`, `Entrada → Clientes`, `Entrada → Contas`, `Entrada → Preferências de Ofertas`), e ao inspecionar o 4º bloco o Raio-X mostra `"data_referencia": "2027-07-01"`, `"vigencia_resolucoes"` (`bcb_602`, `bcb_603`, `em_vigor: true`) e `"pendente_configuracao_inicial": true`.

## 4. Tarefas ordenadas

- [x] **T-336** — Especificar título **`Preferência de Ofertas`**, encadeamento HTTP `Entrada → Preferências de Ofertas` e `data_referencia`/`vigencia_resolucoes` em `CHG-43`, sincronizando documentos-base SDD.
- [x] **T-337** — Obter aprovação explícita do usuário para `CHG-43`.
- [x] **T-338** — Atualizar `app/main.py`, `app/operations.py`, `app/static/js/app.js` e `app/static/css/style.css` (scroll fino/suave no popup).
- [x] **T-339** — Atualizar testes em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (39 aprovados), registrar `validation/chg43.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-43](../../validation/chg43.md).
