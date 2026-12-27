# CHG-35 — Simplificação do versionamento (`BASICO_1`) e schema extensível

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Remover o rótulo interno artificial `BASICO_1` e a trava rígida de "exatamente 10 tabelas" na inicialização do SQLite, tornando a base naturalmente extensível para os próximos incrementos (como a Resolução BCB nº 601 e módulos em paralelo) e adotando caminhos limpos no Google Colab e Google Drive — sem abrir mão da proteção contra abertura/sobrescrita de bancos incompatíveis.

| Alterado neste incremento | Preservado intacto |
| --- | --- |
| `app/schema.sql`: usar `CREATE TABLE IF NOT EXISTS` e `CREATE INDEX IF NOT EXISTS` (idempotente). | As 10 tabelas-base, seus 83 atributos, constraints, FKs e conciliação em centavos. |
| `app/database.py`: trocar `check_schema(db)` de `tables == TABLES and user_version == 1` para `TABLES.issubset(tables)` (permite tabelas adicionais de futuros módulos, mantendo recusa segura de bancos incompatíveis sem apagá-los) e aplicar `schema.sql` de forma idempotente em bancos compatíveis. | Dados existentes em bancos compatíveis (`runtime/simulador.db` e backups), `seed` dos 3 perfis com as 3 chaves Pix e proteção contra destruição de arquivos estranhos/legados. |
| `GET /api/v1/saude` (`app/main.py`): retornar `{"status": "ok", "versao": "1.0"}` em vez de `{"status": "ok", "modelo": "BASICO_1"}`. | As 15 rotas REST, OpenAPI 3.0.3, envelope JSON padrão e a Constituição (`sdd/01-constitution.md`). |
| Caminhos e textos do Colab/Drive (`tools/build_notebook.py`, `tools/colab_runtime.py`, `colab/simulador_banestes.ipynb`, `README.md`): usar `/content/simulador.db` e `MyDrive/SimuladorBanestes/simulador.db`, removendo o rótulo `BASICO_1`. | Execução em 4 células principais no Colab, `serve_kernel_port_as_window(8000)`, assets inline/no-store e backup opcional seguro no Drive. |

## 2. Requisitos

- **RF-95** · Tornar a validação de schema do SQLite extensível (`TABLES.issubset(tables)`) com DDL idempotente (`IF NOT EXISTS`), permitindo adicionar tabelas de novos módulos sem invalidar bancos existentes, ao mesmo tempo em que bancos sem as tabelas essenciais continuam sendo recusados sem exclusão ou migração automática.
- **RNF-43** · Simplificar a identificação de saúde e caminhos do runtime removendo o rótulo `BASICO_1`: `GET /api/v1/saude` retorna `{"status": "ok", "versao": "1.0"}`; o notebook Colab usa `/content/simulador.db` e o backup opcional usa `MyDrive/SimuladorBanestes/simulador.db`, preservando geração determinística, privacidade e compatibilidade com `runtime/simulador.db` existente.

## 3. Impacto técnico

- **Banco (`app/schema.sql`, `app/database.py`):** `CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`; `check_schema` passa a verificar `TABLES.issubset(tables)`; na abertura de um banco já compatível, `Database.__init__` reaplica `schema.sql` de forma segura para criar eventuais tabelas novas sem perder registros.
- **API (`app/main.py`):** `GET /api/v1/saude` retorna `{'status': 'ok', 'versao': '1.0'}`; docstring atualizada sem `BASICO_1`.
- **Colab e docs (`tools/build_notebook.py`, `tools/colab_runtime.py`, `colab/simulador_banestes.ipynb`, `README.md`):** caminhos `/content/simulador.db` e `MyDrive/SimuladorBanestes/simulador.db`, textos limpos sem `BASICO_1`.
- **Testes (`tests/test_acceptance_sdd.py`, `tests/test_colab.py`):** atualizar expectativas de `/api/v1/saude`, caminhos do Colab/Drive e adicionar teste comprovando que uma tabela adicional no SQLite é aceita por `check_schema`/`Database`, enquanto um banco sem as tabelas essenciais continua sendo recusado sem alteração.

## 4. Critérios de aceite (BDD)

1. **CA95-01 — Schema extensível aceita tabelas adicionais.** Dado um banco válido com as 10 tabelas do núcleo bancário; Quando existir uma tabela adicional (simulando um módulo futuro como Res. 601) e a aplicação abrir esse banco; Então `check_schema` retorna verdadeiro, os dados existentes e a tabela adicional são preservados sem erro.
2. **CA95-02 — Banco incompatível continua protegido.** Dado um banco SQLite sem as tabelas essenciais (ex.: tabela única `legacy`); Quando `Database` ou `configurar_banco` tentar abri-lo ou restaurá-lo; Então lança `RuntimeError` indicando incompatibilidade sem apagar nem modificar os bytes do arquivo.
3. **CA95-03 — Saúde simplificada sem `BASICO_1`.** Dado o servidor FastAPI ativo; Quando chamar `GET /api/v1/saude`; Então retorna `HTTP 200` com `dados = {"status": "ok", "versao": "1.0"}` no envelope padrão, mantendo exatamente 15 rotas no OpenAPI 3.0.3.
4. **CA95-04 — Notebook Colab e Drive com caminhos limpos.** Dado o gerador `tools/build_notebook.py`; Quando gerar `colab/simulador_banestes.ipynb` e configurar Drive; Então o notebook tem 4 células principais reproduzíveis usando `/content/simulador.db`, o Drive usa `MyDrive/SimuladorBanestes/simulador.db` e não há referência a `BASICO_1` no runtime nem nos textos do notebook.

## 5. Tarefas ordenadas

- [x] **T-296** — Inspecionar todas as ocorrências de `BASICO_1` e `check_schema`; criar `CHG-35` e sincronizar documentos-base SDD.
- [x] **T-297** — Obter aprovação explícita do usuário para `CHG-35`.
- [x] **T-298** — Atualizar `app/schema.sql`, `app/database.py` e `app/main.py` (DDL idempotente, `check_schema` extensível e `/api/v1/saude` simplificado).
- [x] **T-299** — Atualizar `tools/colab_runtime.py`, `tools/build_notebook.py`, `colab/simulador_banestes.ipynb` e `README.md`.
- [x] **T-300** — Atualizar/adicionar testes em `tests/test_acceptance_sdd.py` e `tests/test_colab.py`, executar `pytest` completo (32 aprovados), registrar `validation/chg35.md`, commitar localmente e reiniciar o servidor na porta 8000.

[Relatório de validação do CHG-35](../../validation/chg35.md).
