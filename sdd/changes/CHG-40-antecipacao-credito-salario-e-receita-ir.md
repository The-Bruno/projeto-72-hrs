# CHG-40 — Base de Antecipação de Crédito (13º Salário e Restituição IR via Receita Federal)

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Estruturar os dados e critérios reais de elegibilidade da modalidade **4. Antecipação de Crédito** (**13º Salário** e **Restituição do IRPF**), adicionando:
- O campo **`banco_recebimento_salario`** em `dados_profissionais` (para avaliar o domicílio bancário do salário/13º junto com `tipo_vinculo` e `data_admissao`);
- A tabela **`restituicoes_ir`** (com `banco_destino_restituicao`, `valor_restituicao` e `status_lote`);
- O endpoint externo simulado da **Receita Federal** (`GET /external/receita/v1/irpf/{id_cliente}`), exibido no **Fluxo em tempo real** com borda diferenciada e tag **`↗ EXTERNO · Receita Federal`**.

**Escopo delimitado:** apenas persistência, consultas HTTP encadeadas, regras de elegibilidade (13º e IR) e visualização em **Meu perfil** e **Empréstimos** — **sem antecipar simulação ou contratação** nesta etapa.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Coluna `banco_recebimento_salario` em `dados_profissionais` (com migração aditiva segura para bancos já existentes). | Simulação de juros/parcelas ou contratação efetiva de Antecipação de Crédito (próximo passo quando autorizado). |
| Tabela `restituicoes_ir` (`CREATE TABLE IF NOT EXISTS`) com seed fictício dos 3 perfis. | Consulta real à Receita Federal ou envio de recibo PDF real. |
| Rotas `GET /api/v1/clientes/{id_cliente}/restituicao-ir` (interna) → `GET /external/receita/v1/irpf/{id_cliente}` (externa simulada `↗ EXTERNO · Receita Federal`). | Alterações na Constituição (`sdd/01-constitution.md`) ou nas demais modalidades pendentes. |
| Regras reais de elegibilidade de `ANTECIPACAO_CREDITO` em `/modalidades-emprestimo` (13º Salário por vínculo + tempo de admissão + `banco_recebimento_salario == 'BANESTES'`, e IR por `banco_destino_restituicao == 'BANESTES'` + `status_lote == 'A_RECEBER'`). | Motor de risco/alerta de 40% da Res. 601 (será tratado em CHG próprio). |
| Exibição de `banco_recebimento_salario` e **Restituição IR (Receita Federal)** em **Meu perfil**, e detalhamento visual da disponibilidade (13º / IR) na linha **Antecipação de Crédito** em **Empréstimos**. | Ações de clique/contratação na linha de modalidade. |

## 2. Modelo de dados e seed fictício

```sql
-- Coluna adicionada em dados_profissionais (com ALTER TABLE condicional seguro em bancos existentes):
-- banco_recebimento_salario TEXT NOT NULL DEFAULT 'BANESTES'

CREATE TABLE IF NOT EXISTS restituicoes_ir (
  id_restituicao INTEGER PRIMARY KEY CHECK (id_restituicao > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  ano_exercicio INTEGER NOT NULL CHECK (ano_exercicio >= 2020),
  valor_restituicao INTEGER NOT NULL CHECK (typeof(valor_restituicao)='integer' AND valor_restituicao BETWEEN 0 AND 999999999999999),
  banco_destino_restituicao TEXT NOT NULL,
  status_lote TEXT NOT NULL CHECK (status_lote IN ('A_RECEBER','PAGA','MALHA_FINA')),
  previsao_credito TEXT,
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
```

### Cenários dos 3 perfis no seed

| Cliente | `banco_recebimento_salario` / admissão | Elegível 13º no Banestes? | `restituicoes_ir` (`valor` / `banco_destino_restituicao` / `status_lote`) | Elegível IR no Banestes? |
| --- | --- | :---: | --- | :---: |
| **1 · Carlos Devedor** (`CLT_PRIVADO`) | `BANESTES` / `2022-03-10` (`12/12` avos) | **Sim** | R$ 1.200,00 / `SICOOB` / `A_RECEBER` | **Não** *(destino Sicoob)* |
| **2 · Mariana Boa Pagadora** (`CLT_PUBLICO`) | `BANESTES` / `2019-08-01` (`12/12` avos) | **Sim** | R$ 2.500,00 / `BANESTES` / `A_RECEBER` | **Sim** |
| **3 · Pedro Poupador** (`SERVIDOR_ESTATUTARIO`) | `OUTRO_BANCO` / `2016-05-15` | **Não** *(salário em outro banco)* | R$ 3.800,00 / `BANESTES` / `A_RECEBER` | **Sim** |

## 3. Critérios de elegibilidade implementados

- **Antecipação do 13º Salário:**
  1. `tipo_vinculo` com direito a 13º (`CLT_PRIVADO`, `CLT_PUBLICO`, `SERVIDOR_ESTATUTARIO`, `APOSENTADO_INSS`; `AUTONOMO` é inelegível);
  2. `banco_recebimento_salario == 'BANESTES'`;
  3. Tempo mínimo de admissão ≥ 90 dias (período de experiência cumprido); cálculo de **`avos_13`**: `12` se admitido em ano anterior ao atual, ou proporcional `(12 - mes_admissao + 1)` se admitido no ano corrente (respeitando dia ≤ 15 para contar o mês de entrada);
  4. Teto informativo calculado no retorno: `70%` do 13º proporcional/integral estimado (`salario_mensal * avos_13 / 12 * 0.70`, em `Decimal`/centavos).
- **Antecipação da Restituição do IR:**
  1. Existir registro ativo com `valor_restituicao > 0`;
  2. `status_lote == 'A_RECEBER'` (recusando `PAGA` e `MALHA_FINA`);
  3. `banco_destino_restituicao == 'BANESTES'`;
  4. Teto informativo calculado no retorno: `70%` de `valor_restituicao` (em `Decimal`/centavos).
- **Modalidade `ANTECIPACAO_CREDITO`:** fica `elegivel: true` se pelo menos uma das duas opções (13º ou IR) for elegível; caso contrário, `elegivel: false` (desabilitada na tela Empréstimos com motivo claro).

## 4. Requisitos

- **RF-104** · Adicionar `banco_recebimento_salario` em `dados_profissionais` e a tabela `restituicoes_ir` no SQLite, expondo `GET /api/v1/clientes/{id_cliente}/restituicao-ir` encadeada via HTTP loopback para `GET /external/receita/v1/irpf/{id_cliente}` (`origem_api: "EXTERNA_RECEITA_FEDERAL"`, `entidade_externa: "Receita Federal"`).
- **RF-105** · Em `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo`, consultar também `GET /api/v1/clientes/{id_cliente}/restituicao-ir` (→ Receita Federal) via HTTP loopback, avaliando os critérios reais de **13º Salário** (vínculo, `banco_recebimento_salario`, tempo de admissão/avos `X/12`) e **Restituição IR** (`banco_destino_restituicao`, `status_lote`, valor), retornando o detalhamento na modalidade `ANTECIPACAO_CREDITO`.
- **RF-106** · Exibir `banco_recebimento_salario` e a seção **Restituição IR (Receita Federal)** em **Menu → Meu perfil** (disparando o card `↗ EXTERNO · Receita Federal` no Fluxo) e mostrar o resumo de disponibilidade (13º / IR) na linha **Antecipação de Crédito** em **Empréstimos** (mantendo modo somente visualização).
- **RNF-48** · Garantir migração aditiva segura de bancos existentes (`ALTER TABLE` condicional em `dados_profissionais` + `CREATE TABLE IF NOT EXISTS restituicoes_ir`), precisão monetária em centavos/`Decimal`, OpenAPI 3.0.3 válido (**21 rotas**) e preservação integral da Constituição.

## 5. Critérios de aceite (BDD)

1. **CA104-01 — Encadeamento HTTP real para Receita Federal com tag externa.** Dado Mariana (`X-Cliente-ID: 2`); Quando consultar `GET /api/v1/clientes/2/restituicao-ir` com `X-Interacao-ID`; Então retorna `HTTP 200` com `possui_restituicao: true`, `"2500.00"`, `banco_destino_restituicao: "BANESTES"` e `status_lote: "A_RECEBER"`, e o trace registra pai `/api/v1/clientes/2/restituicao-ir` (`INTERNA`) e filho `/external/receita/v1/irpf/2` (`EXTERNA_RECEITA_FEDERAL`, `entidade_externa: "Receita Federal"`); acesso de outro titular retorna `403`.
2. **CA105-01 — Critérios reais de 13º Salário e Restituição IR nos três perfis e em casos de borda.** Dados os 3 perfis no seed; Quando consultar `GET /api/v1/clientes/{id}/modalidades-emprestimo`; Então:
   - Carlos (`CLT_PRIVADO`, salário no Banestes, IR no Sicoob): `decimo_terceiro.elegivel = true` (`avos_13 = 12`), `restituicao_ir.elegivel = false`;
   - Mariana (`CLT_PUBLICO`, salário e IR no Banestes): `decimo_terceiro.elegivel = true` e `restituicao_ir.elegivel = true`;
   - Pedro (`SERVIDOR_ESTATUTARIO`, salário em outro banco, IR no Banestes): `decimo_terceiro.elegivel = false` e `restituicao_ir.elegivel = true`;
   - Caso de borda (cliente `AUTONOMO` ou salário em outro banco + IR em `MALHA_FINA`): `ANTECIPACAO_CREDITO` retorna `elegivel = false` com motivo;
   - O trace HTTP inclui tanto `↗ EXTERNO · Caixa` quanto `↗ EXTERNO · Receita Federal`.
3. **CA106-01 — Meu perfil e Empréstimos exibem Receita Federal no Fluxo.** Dado o navegador em **Menu → Meu perfil** e em **Empréstimos**; Quando inspecionar os 3 perfis; Então **Meu perfil** mostra o banco de recebimento do salário e a Restituição IR, o Fluxo exibe o card externo com borda diferenciada e tag **`↗ EXTERNO · Receita Federal`**, e **Empréstimos** exibe na linha **Antecipação de Crédito** o resumo coerente de 13º e IR sem disparar contratação.
4. **CA106-02 — Compatibilidade de banco anterior sem `banco_recebimento_salario` e sem `restituicoes_ir`.** Dado um banco SQLite criado na versão anterior (13 tabelas, sem `banco_recebimento_salario` nem `restituicoes_ir`); Quando `Database` abrir esse banco; Então adiciona a coluna e a tabela sem apagar os dados existentes.

## 6. Tarefas ordenadas

- [x] **T-320** — Definir `banco_recebimento_salario`, `restituicoes_ir`, regras de 13º/IR e rota externa da Receita Federal; criar `CHG-40` e sincronizar documentos-base SDD.
- [x] **T-321** — Obter aprovação explícita do usuário para `CHG-40`.
- [x] **T-322** — Atualizar `app/schema.sql`, `app/database.py` (migração aditiva segura + seed) e `app/http.py` (classificador `receita` → `Receita Federal`).
- [x] **T-323** — Implementar `/restituicao-ir`, `/external/receita/v1/irpf/{id_cliente}` e avaliação real de 13º/IR em `app/operations.py` e `app/main.py`.
- [x] **T-324** — Atualizar **Meu perfil** e **Empréstimos** em `app/static/js/app.js`, mais `README.md`/`app/README.md`.
- [x] **T-325** — Adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (38 aprovados), registrar `validation/chg40.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-40](../../validation/chg40.md).
