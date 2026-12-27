# CHG-36 — Cadastro de dados profissionais e saldo FGTS por cliente

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4), com Pedro Poupador como `SERVIDOR_ESTATUTARIO`. Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Criar duas tabelas relacionais enxutas ligadas ao cliente — **`dados_profissionais`** (vínculo empregatício, empresa/órgão, cargo e salário mensal) e **`saldos_fgts`** (saldo total, saldo disponível e adesão ao saque-aniversário) — diferenciando explicitamente **CLT Privado** (`CLT_PRIVADO`), **Empregado Público CLT** (`CLT_PUBLICO`, caso Banestes), **Servidor Estatutário** (`SERVIDOR_ESTATUTARIO`), **Aposentado INSS** (`APOSENTADO_INSS`) e **Autônomo** (`AUTONOMO`).

**Escopo estritamente delimitado:** este incremento cria apenas a persistência, as consultas REST e a visualização de perfil no app. **Não** antecipa modalidades de empréstimo, motor de elegibilidade, taxas diferenciadas, simulação ou contratação — que serão analisados um por um em incrementos futuros.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Tabela `dados_profissionais` (`CREATE TABLE IF NOT EXISTS`) vinculada 1:1 a `clientes`. | Cadastro/edição/exclusão de vínculo pela interface. |
| Tabela `saldos_fgts` (`CREATE TABLE IF NOT EXISTS`) vinculada 1:1 opcional a `clientes`. | Integração externa real com Caixa, bloqueio/desconto de saldo ou contratação de Saque FGTS. |
| Seed fictício dos 3 perfis demonstrativos (com diferenciação `CLT_PRIVADO`, `CLT_PUBLICO` e `SERVIDOR_ESTATUTARIO`). | Modalidades de empréstimo, regras de concessão, taxas por vínculo ou Painel de Dívidas 601. |
| Consultas `GET /api/v1/clientes/{id_cliente}/dados-profissionais` e `GET /api/v1/clientes/{id_cliente}/fgts`, além de enriquecimento de `GET /api/v1/clientes/{id_cliente}`. | Novas operações de movimentação financeira. |
| Item **Meu perfil** no Menu exibindo vínculo profissional, salário fictício e situação do FGTS (somente leitura). | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Modelo de dados (SQLite — `CREATE TABLE IF NOT EXISTS`)

```sql
CREATE TABLE IF NOT EXISTS dados_profissionais (
  id_dado_profissional INTEGER PRIMARY KEY CHECK (id_dado_profissional > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  tipo_vinculo TEXT NOT NULL CHECK (tipo_vinculo IN ('CLT_PRIVADO','CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS','AUTONOMO')),
  empresa_orgao TEXT NOT NULL,
  cargo_ocupacao TEXT NOT NULL,
  salario_mensal INTEGER NOT NULL CHECK (typeof(salario_mensal)='integer' AND salario_mensal BETWEEN 1 AND 999999999999999),
  data_admissao TEXT,
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS saldos_fgts (
  id_saldo_fgts INTEGER PRIMARY KEY CHECK (id_saldo_fgts > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  saldo_total INTEGER NOT NULL CHECK (typeof(saldo_total)='integer' AND saldo_total BETWEEN 0 AND 999999999999999),
  saldo_disponivel INTEGER NOT NULL CHECK (typeof(saldo_disponivel)='integer' AND saldo_disponivel BETWEEN 0 AND saldo_total),
  saque_aniversario_ativo INTEGER NOT NULL DEFAULT 0 CHECK (saque_aniversario_ativo IN (0,1)),
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
```

### Seed inicial fictício dos 3 perfis

| Cliente (`id_cliente`) | `tipo_vinculo` | `empresa_orgao` / `cargo_ocupacao` | `salario_mensal` | `saldos_fgts` |
| --- | --- | --- | ---: | --- |
| 1 · Carlos Devedor | `CLT_PRIVADO` | Transportadora Horizonte Demo Ltda / Analista de Logística | R$ 4.000,00 | Total R$ 4.500,00 · Disponível R$ 4.500,00 · Saque-Aniversário ativo (`1`) |
| 2 · Mariana Boa Pagadora | `CLT_PUBLICO` | Banestes Demo S.A. / Analista Bancária | R$ 6.000,00 | Total R$ 18.000,00 · Disponível R$ 18.000,00 · Saque-Aniversário ativo (`1`) |
| 3 · Pedro Poupador | `SERVIDOR_ESTATUTARIO` *(ajustável para `AUTONOMO` na revisão)* | Secretaria Estadual Demo / Auditor Fiscal Demo | R$ 8.000,00 | Sem registro (`possui_fgts: false`) |

## 3. Requisitos

- **RF-96** · Persistir e consultar os dados profissionais de cada cliente (`tipo_vinculo` entre os 5 tipos aprovados, `empresa_orgao`, `cargo_ocupacao`, `salario_mensal` em centavos e `data_admissao`), diferenciando `CLT_PRIVADO` de `CLT_PUBLICO`, com exposição em `GET /api/v1/clientes/{id_cliente}` e `GET /api/v1/clientes/{id_cliente}/dados-profissionais`.
- **RF-97** · Persistir e consultar o saldo FGTS opcional por cliente (`saldo_total`, `saldo_disponivel <= saldo_total` e `saque_aniversario_ativo`), com exposição em `GET /api/v1/clientes/{id_cliente}` e `GET /api/v1/clientes/{id_cliente}/fgts` (retornando `possui_fgts: false` e `fgts: null` quando o cliente não possuir conta FGTS vinculada).
- **RF-98** · Exibir no smartphone a tela somente leitura **Meu perfil** (acessível pelo Menu) apresentando os dados profissionais e a situação do FGTS do cliente logado, usando chamadas HTTP reais visíveis no Fluxo e no Raio-X da API.
- **RNF-44** · Manter compatibilidade com bancos existentes de 10 tabelas (criando as 2 novas tabelas via `IF NOT EXISTS` na abertura, sem destruir dados existentes), garantir integridade referencial/checks (`saldo_disponivel <= saldo_total`, valores em centavos/`Decimal` em reais com duas casas no JSON) e isolamento por titular (`HTTP 403` ao consultar dados de outro cliente).

## 4. Impacto em contratos e arquivos

- **Banco (`app/schema.sql`, `app/database.py`):** adicionar DDL idempotente de `dados_profissionais` e `saldos_fgts` (total de 12 tabelas no banco novo; `TABLES` permanece com as 10 tabelas essenciais para compatibilidade de abertura); incluir seed nas duas tabelas e limpeza em `reset()` respeitando ordem de FKs.
- **API (`app/main.py`, `app/operations.py`):**
  - Inventário REST passa de **15** para **17** operações (14 de negócio + 3 técnicas), com duas novas rotas somente leitura:
    - `GET /api/v1/clientes/{id_cliente}/dados-profissionais` (`200` / `403` / `404`);
    - `GET /api/v1/clientes/{id_cliente}/fgts` (`200` / `403` / `404`).
  - `GET /api/v1/clientes/{id_cliente}` passa a retornar também `dados_profissionais` e `saldo_fgts` (ambos `nullable`).
  - `dto()` formata `salario_mensal`, `saldo_total` e `saldo_disponivel` como strings decimais em reais (`"4000.00"`, `"4500.00"`).
- **Frontend (`app/static/js/app.js`):** adicionar item **Meu perfil** no Menu e tela `screens.profile()` somente leitura consultando os dois novos endpoints.
- **Testes e docs:** atualizar contagem OpenAPI (`15` → `17`), `README.md`, `app/README.md` e adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`.

## 5. Critérios de aceite (BDD)

1. **CA96-01 — Vínculos profissionais e diferenciação CLT Privado × CLT Público.** Dados os três clientes no seed; Quando consultar `GET /api/v1/clientes/{id}/dados-profissionais` (e `GET /api/v1/clientes/{id}`) para cada titular; Então Carlos retorna `CLT_PRIVADO` (`"4000.00"`), Mariana retorna `CLT_PUBLICO` (`"6000.00"`) e Pedro retorna `SERVIDOR_ESTATUTARIO` (`"8000.00"`), todos no envelope padrão; tentativa de consultar outro titular retorna `HTTP 403`.
2. **CA96-02 — Restrições de integridade no SQLite.** Dado o banco inicializado; Quando tentar inserir `tipo_vinculo` inválido, `salario_mensal <= 0`, `id_cliente` duplicado ou `saldo_disponivel > saldo_total`; Então o SQLite recusa com `IntegrityError`.
3. **CA97-01 — Consulta de FGTS para celetistas e ausência para não celetista.** Dados os três clientes no seed; Quando consultar `GET /api/v1/clientes/{id}/fgts`; Então Carlos retorna `possui_fgts: true` com `"4500.00"`, Mariana retorna `possui_fgts: true` com `"18000.00"` (ambos com `saque_aniversario_ativo: true`), e Pedro retorna `HTTP 200` com `possui_fgts: false` e `fgts: null`; consulta de outro titular retorna `HTTP 403`.
4. **CA98-01 — Tela Meu perfil no navegador.** Dado cada um dos três clientes no smartphone; Quando abrir **Menu → Meu perfil**; Então a interface exibe vínculo profissional, empresa/órgão, salário mensal formatado e saldo FGTS (ou aviso de ausência para Pedro), registrando as chamadas HTTP reais no Fluxo e no Raio-X sem erros de console.
5. **CA98-02 — Compatibilidade com banco anterior de 10 tabelas e reset.** Dado um banco SQLite criado apenas com as 10 tabelas anteriores; Quando `Database` abrir esse banco; Então cria `dados_profissionais` e `saldos_fgts` sem apagar os dados existentes; e quando executar `POST /api/v1/demo/reset`, recria todas as 12 tabelas com seed íntegro e FKs válidas.

## 6. Tarefas ordenadas

- [x] **T-301** — Definir modelo relacional de `dados_profissionais` e `saldos_fgts`; criar `CHG-36` e sincronizar documentos-base SDD.
- [x] **T-302** — Obter aprovação explícita do usuário para `CHG-36` (incluindo confirmação do vínculo de Pedro como `SERVIDOR_ESTATUTARIO`).
- [x] **T-303** — Adicionar tabelas no `app/schema.sql`, seed/reset em `app/database.py` e consultas REST em `app/operations.py` e `app/main.py`.
- [x] **T-304** — Adicionar item e tela somente leitura **Meu perfil** em `app/static/js/app.js` e atualizar `README.md`/`app/README.md`.
- [x] **T-305** — Adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (34 aprovados), registrar `validation/chg36.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-36](../../validation/chg36.md).
