# CHG-45 — Capacidade reutilizável do Painel de Dívidas (Res. BCB nº 601): Open Finance, SCR, Medallion e Auditoria 5 anos

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (40 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Implementar a camada de dados, integrações externas simuladas e APIs REST da **capacidade corporativa reutilizável do Painel de Dívidas Consolidadas (Resolução BCB nº 601)** — projetada no modelo *self-service* sob demanda para ser consumida tanto pela tela do App (próximo incremento `CHG-46`) quanto pelo simulador/motor de crédito e CRM de ofertas:

1. **Fontes externas simuladas (Art. 3º, § 2º, II e § 5º):**
   - `GET /external/open-finance/v1/obrigacoes/{id_cliente}` (`↗ EXTERNO · Open Finance · Bacen`) — obrigações externas (operações de crédito, cartão pós-pago, cheque especial e outros créditos — Art. 4º, I–IV) na **data da apresentação** (Art. 4º, § 2º, III, "b").
   - `GET /external/scr/v1/carteira/{id_cliente}` (`↗ EXTERNO · SCR · Bacen`) — carteira consolidada do SFN no **último dia do mês anterior** (Art. 4º, § 2º, III, "a"), com contrato intencionalmente sobreposto ao Open Finance (para demonstrar deduplicação na camada Silver) e operações complementares/atrasos (Art. 3º, § 4º).
   - Ambos respeitam consentimento prévio auditável em `autorizacoes_servicos_externos` (`OPEN_FINANCE` e `SCR`, agora incluídos no catálogo de **Menu → Autorizações externas** para revogação).
2. **Pipeline Medallion em tempo real no SQLite (Bronze → Silver → Gold):**
   - **Bronze (`datalake_bronze_raw`):** grava o JSON bruto exato recebido de cada fonte (`CORE_BANESTES`, `OPEN_FINANCE`, `SCR_BACEN`).
   - **Silver (`datalake_silver_dividas`):** normaliza os contratos, elimina duplicatas entre Open Finance e SCR pela `chave_contrato_canonica` priorizando a posição atual do Open Finance, e preserva critério de apuração e valores vincendos/vencidos.
   - **Gold / Camada Semântica (`semantic_painel_dividas`):** calcula em centavos/`Decimal` (sem `float`) os indicadores oficiais únicos: dívida total consolidada, vincendos, vencidos, parcela mensal consolidada, `% de comprometimento da renda`, capacidade mensal residual, `alerta_40_pct` (Art. 7º, IV), `possui_atraso` e `flag_vulnerabilidade` (`BAIXA` / `MODERADA` / `ALTA`).
3. **Capacidade reutilizável + evolução sob demanda + auditoria 5 anos (Art. 8º):**
   - `GET /api/v1/capacidades/painel-dividas/{id_cliente}?consumidor=...&modalidade=...&instituicao=...`: consolida sempre **Core Banestes** e aciona via HTTP loopback apenas as fontes externas (`OPEN_FINANCE` / `SCR`) já autorizadas pelo cliente, devolvendo resumo Gold, alertas de risco (Art. 7º), lista detalhada individualizada (filtrável por modalidade e instituição — Art. 4º, § 1º, I), bloco `arquitetura_dados` (Bronze/Silver/Gold) e bloco `auditoria` (guarda de 5 anos em `evidencias_painel_dividas`, *append-only* com triggers).
   - `GET /api/v1/capacidades/painel-dividas/{id_cliente}/evolucao`: endpoint sob demanda para os dois gráficos do Art. 4º, § 1º, III (evolução da dívida consolidada + evolução do comprometimento mensal com referência de 40%).

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| 6 tabelas aditivas (`obrigacoes_open_finance`, `carteira_scr`, `datalake_bronze_raw`, `datalake_silver_dividas`, `semantic_painel_dividas`, `evidencias_painel_dividas` *append-only* com triggers) — total de **22 tabelas**. | Tela interativa e gráficos Chart.js do Painel de Dívidas no smartphone (`CHG-46`). |
| Seed fictício coerente nos 3 perfis (Carlos: 50% comprometido + atraso SCR > 30d + duplicata deduplicada; Mariana: 10% saudável; Pedro: 4% saudável). | Simulador de custos/comprometimento futuro (`POST .../simular` — `CHG-47`) e contratação das 7 modalidades. |
| 4 novas rotas REST (**29 caminhos / 31 operações** OpenAPI 3.0.3) + inclusão de `OPEN_FINANCE` e `SCR` no catálogo de `/autorizacoes-externas`. | Segundo app bancário externo (Sicoob) e gatilhos de ofertas fake. |
| Distinção explícita no classificador de origem (`Open Finance · Bacen` e `SCR · Bacen`) para o Fluxo em tempo real. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Modelo de dados (`app/schema.sql`)

```sql
CREATE TABLE IF NOT EXISTS obrigacoes_open_finance (
  id_obrigacao_of INTEGER PRIMARY KEY CHECK (id_obrigacao_of > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL CHECK (tipo_obrigacao IN ('OPERACAO_CREDITO','CARTAO_POS_PAGO','CHEQUE_ESPECIAL','OUTROS_CREDITOS')),
  codigo_modalidade TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL CHECK (typeof(saldo_devedor_nominal)='integer' AND saldo_devedor_nominal >= 0),
  valor_vincendo INTEGER NOT NULL CHECK (typeof(valor_vincendo)='integer' AND valor_vincendo >= 0),
  valor_vencido INTEGER NOT NULL CHECK (typeof(valor_vencido)='integer' AND valor_vencido >= 0),
  parcela_mensal INTEGER NOT NULL CHECK (typeof(parcela_mensal)='integer' AND parcela_mensal >= 0),
  parcelas_vincendas INTEGER NOT NULL CHECK (parcelas_vincendas >= 0),
  data_posicao TEXT NOT NULL,
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1))
);

CREATE TABLE IF NOT EXISTS carteira_scr (
  id_registro_scr INTEGER PRIMARY KEY CHECK (id_registro_scr > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL CHECK (tipo_obrigacao IN ('OPERACAO_CREDITO','CARTAO_POS_PAGO','CHEQUE_ESPECIAL','OUTROS_CREDITOS')),
  codigo_modalidade TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL CHECK (typeof(saldo_devedor_nominal)='integer' AND saldo_devedor_nominal >= 0),
  valor_vincendo INTEGER NOT NULL CHECK (typeof(valor_vincendo)='integer' AND valor_vincendo >= 0),
  valor_vencido INTEGER NOT NULL CHECK (typeof(valor_vencido)='integer' AND valor_vencido >= 0),
  dias_atraso INTEGER NOT NULL DEFAULT 0 CHECK (dias_atraso >= 0),
  parcela_mensal INTEGER NOT NULL CHECK (typeof(parcela_mensal)='integer' AND parcela_mensal >= 0),
  parcelas_vincendas INTEGER NOT NULL CHECK (parcelas_vincendas >= 0),
  data_base TEXT NOT NULL,
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1))
);

CREATE TABLE IF NOT EXISTS datalake_bronze_raw (
  id_bronze INTEGER PRIMARY KEY CHECK (id_bronze > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  fonte TEXT NOT NULL CHECK (fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  payload_json TEXT NOT NULL,
  quantidade_registros INTEGER NOT NULL CHECK (quantidade_registros >= 0),
  ingerido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS datalake_silver_dividas (
  id_silver INTEGER PRIMARY KEY CHECK (id_silver > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL,
  codigo_modalidade TEXT NOT NULL,
  origem_principal TEXT NOT NULL CHECK (origem_principal IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  fontes_encontradas TEXT NOT NULL,
  duplicata_removida INTEGER NOT NULL DEFAULT 0 CHECK (duplicata_removida IN (0,1)),
  criterio_apuracao TEXT NOT NULL CHECK (criterio_apuracao IN ('ULTIMO_DIA_MES_ANTERIOR','OPEN_FINANCE_DATA_APRESENTACAO')),
  data_base TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL,
  valor_vincendo INTEGER NOT NULL,
  valor_vencido INTEGER NOT NULL,
  dias_atraso INTEGER NOT NULL DEFAULT 0,
  parcela_mensal INTEGER NOT NULL,
  parcelas_vincendas INTEGER NOT NULL,
  processado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS semantic_painel_dividas (
  id_semantic INTEGER PRIMARY KEY CHECK (id_semantic > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  consumidor TEXT NOT NULL,
  fontes_consultadas TEXT NOT NULL,
  salario_mensal INTEGER NOT NULL,
  divida_total_consolidada INTEGER NOT NULL,
  total_vincendo INTEGER NOT NULL,
  total_vencido INTEGER NOT NULL,
  parcela_mensal_consolidada INTEGER NOT NULL,
  comprometimento_renda_bps INTEGER NOT NULL,
  capacidade_mensal_residual INTEGER NOT NULL,
  alerta_40_pct INTEGER NOT NULL CHECK (alerta_40_pct IN (0,1)),
  possui_atraso INTEGER NOT NULL CHECK (possui_atraso IN (0,1)),
  maior_atraso_dias INTEGER NOT NULL DEFAULT 0,
  flag_vulnerabilidade TEXT NOT NULL CHECK (flag_vulnerabilidade IN ('BAIXA','MODERADA','ALTA')),
  duplicatas_removidas INTEGER NOT NULL DEFAULT 0,
  calculado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS evidencias_painel_dividas (
  id_evidencia INTEGER PRIMARY KEY CHECK (id_evidencia > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  consumidor TEXT NOT NULL,
  acao TEXT NOT NULL CHECK (acao IN ('CONSULTA_PAINEL','EVOLUCAO_PAINEL','SIMULACAO_CREDITO')),
  resumo_json TEXT NOT NULL,
  alertas_json TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
CREATE TRIGGER IF NOT EXISTS trg_evidencias_painel_no_update BEFORE UPDATE ON evidencias_painel_dividas BEGIN SELECT RAISE(ABORT,'Evidencia do Painel de Dividas e imutavel (append-only).'); END;
CREATE TRIGGER IF NOT EXISTS trg_evidencias_painel_no_delete BEFORE DELETE ON evidencias_painel_dividas BEGIN SELECT RAISE(ABORT,'Evidencia do Painel de Dividas e imutavel (append-only).'); END;
```

## 3. Resumo esperado dos 3 perfis (com Open Finance + SCR autorizados)

| Perfil | Salário | Fontes / Deduplicação Silver | Parcela mensal consolidada | Comprometimento | Alerta 40% / Vulnerabilidade |
| --- | :---: | --- | :---: | :---: | :---: |
| **Carlos Devedor** | R$ 4.000,00 | Banestes (empréstimo em atraso) + Open Finance Sicoob (veículo, cartão pós-pago, cheque especial) + SCR (veículo duplicado removido + empréstimo Financeira com 45d atraso) | R$ 2.000,00 | **50,00%** | **`alerta_40_pct = true` · `ALTA`** |
| **Mariana Boa Pagadora** | R$ 6.000,00 | Banestes quitado + Open Finance Sicoob (cartão pós-pago) + SCR (cartão duplicado removido + outro crédito em dia) | R$ 600,00 | **10,00%** | `alerta_40_pct = false` · **`BAIXA`** |
| **Pedro Poupador** | R$ 8.000,00 | Banestes sem dívidas + Open Finance/SCR Sicoob (cartão pós-pago deduplicado, em dia) | R$ 320,00 | **4,00%** | `alerta_40_pct = false` · **`BAIXA`** |

## 4. Requisitos

- **RF-122** · Expor endpoints externos simulados `GET /external/open-finance/v1/obrigacoes/{id_cliente}` (`↗ EXTERNO · Open Finance · Bacen`) e `GET /external/scr/v1/carteira/{id_cliente}` (`↗ EXTERNO · SCR · Bacen`), protegidos por `X-Cliente-ID` e acionados exclusivamente quando houver autorização ativa correspondente (`OPEN_FINANCE` / `SCR`) em `autorizacoes_servicos_externos`.
- **RF-123** · Expor a capacidade corporativa reutilizável `GET /api/v1/capacidades/painel-dividas/{id_cliente}` aceitando `consumidor`, `modalidade` e `instituicao`, executando o pipeline Medallion em tempo real (**Bronze → Silver com deduplicação por `chave_contrato_canonica` → Gold**) e emitindo alertas automáticos do Art. 7º (incluindo gatilho de **40%** e atrasos).
- **RF-124** · Expor `GET /api/v1/capacidades/painel-dividas/{id_cliente}/evolucao` retornando série histórica de 6 meses de dívida consolidada e comprometimento mensal (%) com referência `40.00%` (Art. 4º, § 1º, III).
- **RF-125** · Gravar trilha *append-only* imutável de 5 anos em `evidencias_painel_dividas` (triggers `BEFORE UPDATE`/`BEFORE DELETE`, `evidencia_id`, `retencao_ate` +5 anos e `hash_sha256`) em toda execução do Painel e de Evolução (Art. 8º), expondo também `OPEN_FINANCE` e `SCR` no catálogo de `GET /api/v1/clientes/{id}/autorizacoes-externas`.
- **RNF-53** · Manter compatibilidade aditiva (`CREATE TABLE IF NOT EXISTS`, 22 tabelas), OpenAPI 3.0.3 válido (**29 caminhos / 31 operações**), precisão exata em centavos/basis points (`Decimal`, zero `float`) e preservação integral da Constituição.

## 5. Critérios de aceite (BDD)

1. **CA122-01 — Execução somente interna sem consentimento e encadeamento externo após consentimento.** Dado Carlos sem autorizações `OPEN_FINANCE`/`SCR`; Quando chamar `GET /api/v1/capacidades/painel-dividas/1?consumidor=APP_PF_BANESTES`; Então retorna `HTTP 200` apenas com `CORE_BANESTES` (`fontes.open_finance_autorizado = false`, `fontes.scr_autorizado = false`) e o trace contém **apenas 1 chamada** (sem chamar `/external/*`). Quando conceder `OPEN_FINANCE` e `SCR` via `POST /api/v1/clientes/1/autorizacoes-externas` e consultar novamente; Então o trace contém 3 chamadas causais (`/capacidades/painel-dividas/1`, `/external/open-finance/v1/obrigacoes/1`, `/external/scr/v1/carteira/1`), com `origem_api` externa e `entidade_externa` distinta (`Open Finance · Bacen` e `SCR · Bacen`).
2. **CA123-01 — Pipeline Bronze → Silver (deduplicação) → Gold e alerta de 40%.** Dado Carlos com `OPEN_FINANCE` e `SCR` autorizados; Quando consultar `GET /api/v1/capacidades/painel-dividas/1?consumidor=MOTOR_CREDITO`; Então grava linhas em `datalake_bronze_raw`, `datalake_silver_dividas` e `semantic_painel_dividas`, remove exatamente `1` duplicata (`SICOOB-FIN-001`, priorizando `12000.00` do Open Finance), consolida `parcela_mensal_consolidada = "2000.00"`, `comprometimento_renda_pct = "50.00"`, `alerta_40_pct = true`, `flag_vulnerabilidade = "ALTA"`, inclui `CHEQUE_ESPECIAL` e `CARTAO_POS_PAGO`, e suporta filtragem por `?instituicao=SICOOB` e `?modalidade=CHEQUE_ESPECIAL`.
3. **CA123-02 — Perfis saudáveis (Mariana 10% e Pedro 4%).** Dadas Mariana e Pedro com `OPEN_FINANCE` e `SCR` autorizados; Quando consultarem o Painel; Então Mariana resulta em `comprometimento_renda_pct = "10.00"` (`BAIXA`, `alerta_40_pct = false`, 1 duplicata removida) e Pedro em `"4.00"` (`BAIXA`, `alerta_40_pct = false`, 1 duplicata removida).
4. **CA124-01 e CA125-01 — Evolução histórica sob demanda e auditoria imutável de 5 anos.** Dado Carlos consultando `/api/v1/capacidades/painel-dividas/1/evolucao`; Então retorna 6 competências mensais com `divida_total`, `parcela_mensal`, `comprometimento_pct` e `limite_alerta_pct = "40.00"`; tanto a consulta do Painel quanto a de Evolução gravam evidências em `evidencias_painel_dividas` com `retencao_ate` +5 anos e `hash_sha256`, e `UPDATE`/`DELETE` diretos na tabela são bloqueados pelos triggers SQLite.

## 6. Tarefas ordenadas

- [x] **T-345** — Modelar fontes externas Open Finance/SCR, pipeline Bronze/Silver/Gold, auditoria de 5 anos e capacidade reutilizável em `CHG-45`, sincronizando documentos-base SDD.
- [x] **T-346** — Obter aprovação explícita do usuário para `CHG-45`.
- [x] **T-347** — Adicionar as 6 novas tabelas, triggers e seed fictício em `app/schema.sql` e `app/database.py`.
- [x] **T-348** — Implementar pipeline Medallion (`Bronze → Silver → Gold`), filtros, evolução, auditoria 5 anos e as 4 novas rotas em `app/operations.py`, `app/http.py` e `app/main.py` (incluindo `OPEN_FINANCE`/`SCR` em `list_external_authorizations` e `serviceLabels` em `app.js`).
- [x] **T-349** — Atualizar/adicionar testes BDD em `tests/test_acceptance_sdd.py`, rodar `pytest` completo (40 aprovados), registrar `validation/chg45.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-45](../../validation/chg45.md).
