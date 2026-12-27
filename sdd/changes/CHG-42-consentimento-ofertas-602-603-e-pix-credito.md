# CHG-42 — Consentimento seletivo de ofertas (Res. BCB nº 602 e 603) e crédito condicional no Pix

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (39 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Implementar o fluxo completo de **consentimento seletivo e individual de ofertas de crédito (Resoluções BCB nº 602 e nº 603)** com trilha de auditoria imutável (*append-only*, guarda de 5 anos) e seu reflexo real na jornada do **Pix**:

1. **Data de vigência discreta na barra superior do smartphone:** exibir discretamente `01/07/2027` ao lado do horário na barra superior do Android (`.android-status`), contextualizando a vigência das Resoluções BCB nº 601, 602 e 603.
2. **Tabela imutável `consentimentos_ofertas` (*append-only*):** registrar cada manifestação individual por oferta (7 modalidades de crédito da Res. 602 + `CREDITO_NO_PIX` da Res. 603), com `evidencia_id`, `correlation_id`, `norma_referencia`, `acao` (`AUTORIZADA`, `RECUSADA`, `REVOGADA`), `carencia_ate` (`+24h` quando `CREDITO_NO_PIX` for `AUTORIZADA`), prova de autoria (`versao_termo`, `finalidade`, `canal`, `metodo_autenticacao`, `ip_origem`, `user_agent`), `ocorrido_em`, `retencao_ate` (+5 anos), `hash_sha256` e triggers bloqueando `UPDATE` e `DELETE`.
3. **Popup inicial seletivo (sem aceite em lote — Res. 603 art. 5º, § 1º, I):** ao entrar na Home pela primeira vez (quando o cliente ainda não possui registro em `consentimentos_ofertas`), abrir modal dentro do smartphone com:
   - todas as 8 opções iniciando **desmarcadas** (*opt-in* estrito);
   - **sem** botão "Marcar todas" / "Aceitar todas";
   - seção 1 (**Res. BCB nº 602**): checkboxes individuais para as 7 modalidades de crédito;
   - seção 2 (**Res. BCB nº 603**): checkbox separado e específico para **Ofertas de crédito na iniciação do Pix (Cartão de crédito)**, com nota sobre a carência de 24h em produção;
   - ações **Salvar preferências** (funciona inclusive com 0 marcadas), **Não quero receber ofertas** (grava recusa individual das 8) e fechar (`×` / **Decidir depois**, sem gravar aceite e mantendo tudo bloqueado);
   - após salvar, aviso claro orientando o caminho para alterar ou revogar a qualquer momento: **Menu → Preferências de Ofertas**.
4. **Tela `Menu → Preferências de Ofertas`:** permite consultar o status vigente de cada uma das 8 ofertas, alterar ou revogar individualmente (gravando evento `AUTORIZADA` ou `REVOGADA` apenas para os itens alterados) e inspecionar o histórico auditável de 5 anos.
5. **Reflexo real no Pix (Res. BCB nº 603):**
   - Na confirmação do Pix, **Saldo da conta** aparece sempre; **Cartão de crédito (limite no Pix)** aparece **somente** quando `CREDITO_NO_PIX` estiver `AUTORIZADA` e o cliente possuir cartão ativo.
   - No backend (`POST /api/v1/pix/transferencias`), aceitar `forma_pagamento` (`SALDO_CONTA` padrão ou `CARTAO_CREDITO`), bloqueando `CARTAO_CREDITO` com `HTTP 403` (`CREDITO_NO_PIX_NAO_AUTORIZADO`) sem consentimento ativo e, quando autorizado e com limite suficiente, debitando o `limite_disponivel` do cartão e creditando integralmente a conta do destinatário de forma atômica.
   - Incluir cartão de crédito ativo para **Mariana Boa Pagadora** (`final 2002`, limite `R$ 4.000,00`) no seed de `cartoes_credito`, permitindo demonstrar Pix com cartão nos três perfis fictícios.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Tabela `consentimentos_ofertas` (*append-only* com triggers), seed vazio e inclusão de cartão ativo para Mariana (`2002`, `R$ 4.000,00`). | Botões externos de disparo de ofertas fake (etapa dedicada posterior). |
| Rotas `GET /api/v1/clientes/{id}/preferencias-ofertas` e `POST /api/v1/clientes/{id}/preferencias-ofertas` (**25 caminhos / 27 operações** OpenAPI 3.0.3). | Trava real de bloqueio por 24 horas durante a demonstração (em modo demo registra `carencia_ate = +24h` na trilha e permite testar imediatamente). |
| Enriquecimento retrocompatível de `POST /api/v1/sessao/entrar`, `POST /api/v1/pix/consultas` e `POST /api/v1/pix/transferencias` (`forma_pagamento`). | Endpoints de Open Finance, SCR e Painel de Dívidas (Res. 601 — próximo incremento). |
| Data discreta `01/07/2027` na barra superior, popup inicial seletivo, aviso pós-salvamento, **Menu → Preferências de Ofertas** e seleção de forma de pagamento no Pix. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Modelo de dados (`app/schema.sql`)

```sql
CREATE TABLE IF NOT EXISTS consentimentos_ofertas (
  id_consentimento INTEGER PRIMARY KEY CHECK (id_consentimento > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  tipo_oferta TEXT NOT NULL CHECK (tipo_oferta IN (
    'CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO',
    'CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS','CREDITO_NO_PIX'
  )),
  norma_referencia TEXT NOT NULL CHECK (norma_referencia IN ('BCB_602','BCB_603')),
  acao TEXT NOT NULL CHECK (acao IN ('AUTORIZADA','RECUSADA','REVOGADA')),
  carencia_ate TEXT,
  versao_termo TEXT NOT NULL,
  finalidade TEXT NOT NULL,
  canal TEXT NOT NULL,
  metodo_autenticacao TEXT NOT NULL,
  ip_origem TEXT NOT NULL,
  user_agent TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
CREATE INDEX IF NOT EXISTS idx_consentimentos_ofertas_cliente_tipo
  ON consentimentos_ofertas(id_cliente, tipo_oferta, id_consentimento DESC);
CREATE TRIGGER IF NOT EXISTS trg_consentimentos_ofertas_no_update
  BEFORE UPDATE ON consentimentos_ofertas
  BEGIN SELECT RAISE(ABORT, 'Registro de consentimento de oferta e imutavel (append-only).'); END;
CREATE TRIGGER IF NOT EXISTS trg_consentimentos_ofertas_no_delete
  BEFORE DELETE ON consentimentos_ofertas
  BEGIN SELECT RAISE(ABORT, 'Registro de consentimento de oferta e imutavel (append-only).'); END;
```

- O seed inicializa `consentimentos_ofertas` vazia para os 3 clientes (`pendente_configuracao_inicial = true`), garantindo que o popup seletivo apareça no primeiro acesso de cada perfil.
- Cada item salvo gera sua própria linha individual com `evidencia_id` e `hash_sha256` próprios — comprovando manifestação individualizada e não em lote.

## 3. Contratos REST

| Método e rota | Finalidade | Retorno / Regras |
| --- | --- | --- |
| `GET /api/v1/clientes/{id_cliente}/preferencias-ofertas` | Consulta status vigente das 8 ofertas e histórico *append-only* | `200` com `pendente_configuracao_inicial`, `credito_no_pix_autorizado`, `itens` (8) e `historico` (`403` para outro `X-Cliente-ID`). |
| `POST /api/v1/clientes/{id_cliente}/preferencias-ofertas` | Registra manifestação individual (`{escolhas: [{tipo_oferta, autorizada}]}`) | `200` gravando eventos individuais (`AUTORIZADA` / `RECUSADA` na 1ª vez; `AUTORIZADA` / `REVOGADA` nas alterações posteriores), com `carencia_ate = +24h` quando `CREDITO_NO_PIX` é `AUTORIZADA`, retornando `eventos_registrados`, `caminho_alteracao` e estado atualizado. |
| `POST /api/v1/sessao/entrar` *(enriquecido)* | Além de `cliente`, `contas`, `id_conta_selecionada`, retorna flags de preferências | Acrescenta `preferencias_ofertas_pendentes` e `credito_no_pix_autorizado` (sem adicionar chamadas HTTP extras). |
| `POST /api/v1/pix/consultas` *(enriquecido)* | Identifica destinatário e informa elegibilidade de crédito no Pix (Res. 603) | Acrescenta `credito_no_pix_autorizado` e `cartao_credito_disponivel` (`null` se não autorizado ou sem cartão ativo). |
| `POST /api/v1/pix/transferencias` *(enriquecido)* | Efetiva Pix por `SALDO_CONTA` (padrão) ou `CARTAO_CREDITO` | `403` (`CREDITO_NO_PIX_NAO_AUTORIZADO`) se `CARTAO_CREDITO` sem consentimento ativo; `422` (`LIMITE_CARTAO_INSUFICIENTE`) se limite insuficiente; `201` debitando limite do cartão e creditando integralmente o destinatário atomicamente. |

## 4. Requisitos

- **RF-111** · Persistir consentimentos individuais de ofertas (7 modalidades Res. 602 + `CREDITO_NO_PIX` Res. 603) em `consentimentos_ofertas` (*append-only* imutável, retenção de 5 anos, `hash_sha256`, `carencia_ate` +24h para `CREDITO_NO_PIX`), expondo `GET` e `POST /api/v1/clientes/{id_cliente}/preferencias-ofertas` com isolamento por `X-Cliente-ID`.
- **RF-112** · Exibir data discreta `01/07/2027` na barra superior do smartphone e abrir popup seletivo no primeiro acesso de cada cliente à Home (todas as 8 opções desmarcadas, sem botão "Marcar todas", seção segregada para Res. 603, opção de salvar com zero marcadas ou recusar todas, e aviso pós-salvamento orientando **Menu → Preferências de Ofertas**).
- **RF-113** · Disponibilizar **Menu → Preferências de Ofertas** permitindo consultar, habilitar ou revogar cada oferta individualmente (gravando evento `REVOGADA` ao desmarcar uma oferta previamente autorizada) e visualizar o histórico auditável de 5 anos.
- **RF-114** · Condicionar a opção **Cartão de crédito (limite no Pix)** na tela de confirmação do Pix e na API `POST /api/v1/pix/transferencias` à autorização ativa de `CREDITO_NO_PIX` (Res. BCB nº 603), garantindo bloqueio `HTTP 403` sem consentimento e liquidação atômica (débito do `limite_disponivel` do cartão + crédito integral ao recebedor) quando autorizado.
- **RNF-50** · Manter compatibilidade aditiva de bancos anteriores (`CREATE TABLE IF NOT EXISTS`, 16 tabelas), OpenAPI 3.0.3 válido (**25 caminhos / 27 operações**), retrocompatibilidade de `POST /api/v1/pix/transferencias` sem `forma_pagamento`, atomicidade em centavos/`Decimal` e preservação integral da Constituição.

## 5. Critérios de aceite (BDD)

1. **CA111-01 — Registro individual *append-only*, imutabilidade e carência de 24h na Res. 603.** Dado Carlos sem registros em `consentimentos_ofertas`; Quando consultar `GET /api/v1/clientes/1/preferencias-ofertas`; Então `pendente_configuracao_inicial` é `true` e todas as 8 ofertas vêm não autorizadas. Quando salvar via `POST` autorizando apenas `CONSIGNADO` e `CREDITO_NO_PIX` e recusando as demais 6; Então são gravadas 8 linhas individuais (`2 AUTORIZADA`, `6 RECUSADA`), cada uma com `evidencia_id` único, `retencao_ate` de +5 anos e `hash_sha256`, `CREDITO_NO_PIX` recebe `norma_referencia='BCB_603'` e `carencia_ate` de +24h, e `UPDATE`/`DELETE` diretos na tabela são recusados pelos triggers SQLite. Quando desmarcar `CREDITO_NO_PIX` em nova chamada; Então grava 1 novo evento `REVOGADA` preservando o histórico anterior.
2. **CA112-01 — Popup seletivo no primeiro acesso, data `01/07/2027` e orientação pós-salvamento no navegador.** Dado Carlos entrando pela primeira vez no navegador; Então a barra superior mostra discretamente `01/07/2027` e o popup `#offer-consent-modal` abre com as 7 modalidades (Res. 602) e a seção separada de Crédito no Pix (Res. 603), todas desmarcadas e sem botão "Marcar todas". Quando clicar em **Não quero receber ofertas** (ou salvar escolhas); Então exibe o aviso indicando **Menu → Preferências de Ofertas** e, ao sair e entrar novamente, o popup não reabre automaticamente.
3. **CA113-01 — Alteração e revogação individual em `Menu → Preferências de Ofertas`.** Dado Carlos com preferências já salvas; Quando abrir **Menu → Preferências de Ofertas**, marcar `CREDITO_NO_PIX` e salvar; Então grava `AUTORIZADA` no histórico; quando desmarcar `CREDITO_NO_PIX` e salvar; Então grava `REVOGADA` no histórico de 5 anos.
4. **CA114-01 — Bloqueio `403` na API e exibição/execução condicional do Pix com Cartão de Crédito (Res. 603).** Dado Carlos com `CREDITO_NO_PIX` não autorizado; Quando consultar destinatário no Pix (`POST /api/v1/pix/consultas`); Então `credito_no_pix_autorizado` é `false`, `cartao_credito_disponivel` é `null` e a tela de confirmação mostra apenas **Saldo da conta**; tentativa direta de `POST /api/v1/pix/transferencias` com `forma_pagamento='CARTAO_CREDITO'` retorna `HTTP 403` (`CREDITO_NO_PIX_NAO_AUTORIZADO`). Quando autorizar `CREDITO_NO_PIX`; Então a tela de confirmação do Pix passa a exibir **Cartão de crédito** ao lado de **Saldo da conta**, e ao confirmar `R$ 50,00` no cartão o limite disponível cai de `R$ 3.000,00` para `R$ 2.950,00`, o saldo da conta corrente de Carlos permanece `R$ 1.000,00` e o saldo de Mariana sobe `R$ 50,00`. Quando revogar `CREDITO_NO_PIX`; Então a opção de cartão some novamente da tela do Pix e volta a retornar `403` na API.

## 6. Tarefas ordenadas

- [x] **T-331** — Modelar `consentimentos_ofertas` (*append-only*), rotas de preferências e Pix com cartão condicional; criar `CHG-42` e sincronizar documentos-base SDD.
- [x] **T-332** — Obter aprovação explícita do usuário para `CHG-42`.
- [x] **T-333** — Adicionar `consentimentos_ofertas` e cartão ativo de Mariana em `app/schema.sql`/`app/database.py`, DTOs em `app/models.py` e regras/rotas em `app/operations.py`, `app/http.py` e `app/main.py`.
- [x] **T-334** — Adicionar data `01/07/2027` na barra superior (`app/templates/index.html`), popup seletivo inicial, aviso pós-salvamento, tela **Menu → Preferências de Ofertas** e opção condicional de cartão no Pix em `app/static/js/app.js`/`app/static/css/style.css`, mais `README.md`/`app/README.md`.
- [x] **T-335** — Atualizar/adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (39 aprovados), registrar `validation/chg42.md`, commitar localmente em `main` (separando `docs(sdd):` da implementação) e reiniciar servidor local.

[Relatório de validação do CHG-42](../../validation/chg42.md).
