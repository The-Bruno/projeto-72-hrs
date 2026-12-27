# CHG-17 — atualização FastAPI validada localmente

26/12/2026. Aprovada explicitamente por “Aprovo” antes de alterar aplicação/dependências. RF-58/59, RNF-26, CA-58/59 e T-144…T-154. **174 testes aprovados em uma execução integral (649.55s), zero falhas, erros ou pulos.** Os 11 BDD novos estão incluídos nessa execução. Após promover as mesmas versões para `.venv`, os 11 BDD passaram novamente em 18.63s; essa rechecagem não aumenta a contagem de testes distintos.

Na execução integral original, o teste antigo `tests/test_chg02.py` emitiu um aviso de depreciação de `openapi_spec_validator.validate_spec`; a validação passou. Esse uso foi corrigido na revisão complementar abaixo.

## Stack e revisão aplicada

| Componente | Antes | Validado |
| --- | --- | --- |
| Python local | 3.12.14 | 3.12.14; mínimo do projeto 3.11 |
| FastAPI | 0.115.6 | 0.168.5 |
| Starlette | 0.41.3 | 1.11.2 |
| Cliente próprio | HTTPX 0.28.1 | HTTPX2 2.18.2 |
| Pydantic | 2.10.4 | 2.10.4 |
| Uvicorn | 0.34.0 | 0.34.0 |
| AnyIO | 4.16.0 | 4.16.0 |

Requisitos e resolução transitiva fixados em `requirements.txt`/`constraints.txt`. Instalação limpa em `artifacts/chg17-venv`, resolução offline pelo pip e `pip check` aprovados. Downloads oficiais via curl, com SHA-256 de 46 wheels conferidos contra os metadados PyPI. Manifesto local: `artifacts/chg17-resolution.json`. Os pacotes do gerenciador Library Skills foram resolvidos separadamente e não foram adicionados aos requisitos da aplicação.

Guia oficial lido antes da implementação e confirmado no pacote instalado: [skill FastAPI da versão](https://github.com/fastapi/fastapi/blob/0.168.5/fastapi/.agents/skills/fastapi/SKILL.md) e [upgrading.md](https://github.com/fastapi/fastapi/blob/0.168.5/fastapi/.agents/skills/fastapi/references/upgrading.md). Aplicados `Annotated` em Query, `iter_route_contexts` na inspeção de caminhos/documentação e HTTPX2 no transporte/testes/tools, incluindo tipos de falha. Mantidos factory/lifespan, Uvicorn programático, sqlite3, ownership, gate financeiro e JSONResponse de recibos congelados, conforme decisões aprovadas no CHG.

Library Skills 0.0.23: descoberta via `scan --json` encontrou FastAPI 0.168.5 sem avisos. Cache e diretório de ferramentas foram configurados em `artifacts/` porque o ambiente bloqueia o cache do usuário. A skill pode ser lida em `.venv/Lib/site-packages/fastapi/.agents/skills/fastapi/`. **Não foi criado link em `.agents/skills`, protegida como somente leitura pelo ambiente.** Nenhuma ACL foi alterada. O [guia local](../docs/atualizacao-fastapi.md) contém o comando oficial para registrar o link em um terminal autorizado.

## Contratos e diferenças observáveis

OpenAPI validado como **3.0.3, 43 paths**. Comparação integral com o snapshot anterior e fixtures históricas: somente dois campos opcionais, `ctx` e `input`, foram adicionados pelo framework ao componente genérico `ValidationError`. Overlay limitado em `tests/fixtures/openapi-chg17-overlay.json`; referências históricas não foram regravadas. Paths, métodos, parâmetros/defaults/limites, operationIds, x-demo, modelos de negócio e exemplos permanecem equivalentes.

O novo FastAPI exige `Content-Type: application/json` em corpos JSON. Ausência desse header agora resulta em 422 no envelope próprio de validação; os clientes do simulador/transporte já enviam o header. Testados corpo omitido, null, JSON inválido, Content-Type incorreto/ausente e dinheiro com string/bool/zero/negativo, sem efetivar operação financeira. Simulação negada continua HTTP 200 com resultado explícito; efetivação financeira recusada continua 422.

## Cobertura e evidências

| BDD CHG-17 | Verificação |
| --- | --- |
| 01–02 | Versões, instalação/pip check, skill e guia do pacote |
| 03–04 | Factories/cleanup, exceção no ciclo de vida, routers aninhados/prefixos e mascaramento |
| 05–06 | Query/defaults/limites, entradas ausentes/inválidas e envelope |
| 07 | Falha HTTPX2 traduzida em 503 e replay financeiro idempotente |
| 08 | Três perfis × sete modalidades; decisões tipadas e auditoria |
| 09 | Comparação integral de OpenAPI e validação 3.0.3 |
| 10 | Chromium sob prefixo, Fluxo preservado, JSON/histórico/docs/cenários/PDF/teclado |
| 11 | HTML inline/no-store, notebook compilável, checks de ambiente e DDL |

A regressão integral também cobre consentimentos/revogação, Pix, simulação/contratação/parcelas, Sicoob, deduplicação Medallion, auditoria 5 anos, fronteiras de módulos, TCP real, concorrência, timeouts, resposta perdida após commit e exportação PDF. Relatório bruto: `artifacts/chg17-full.xml`; BDD: `artifacts/chg17-bdd.xml`; ambiente promovido: `artifacts/chg17-promoted-bdd.xml`.

Ensaio de 30 simulações após uma de aquecimento: p95 frontend **1148.8ms**, backend **961ms**, sem erros JavaScript. Windows/localhost + Chromium, com a suíte de regressão em execução paralela; não representa latência do proxy Google ou SLA. Dados completos: `artifacts/runtime/report.json`.

Captura `artifacts/browser/chg17-updated.png` inspecionada visualmente. Recursos da interface permanecem idênticos aos anteriores. Notebook regenerado de forma determinística, verificando Python ≥3.11, `pip check` e versões. A factory, uma porta, recursos inline/no-store e chamadas relativas funcionaram no teste local de prefixo. **Não houve execução desta atualização em runtime real Colab/Drive nem túnel público.**

## Integridade, ambiente entregue e retorno

`.venv` local atualizada após a regressão isolada; versões dos 46 pacotes limitados conferidas contra a resolução limpa e `pip check` sem conflitos. Dependências antigas não conflitantes de outras ferramentas foram preservadas. Nenhuma migração ou reinicialização do banco de apresentação foi executada; os testes usam bancos temporários.

27 arquivos protegidos pela comparação local permanecem idênticos, incluindo factory/bootstrap, DDL, templates/assets e seeds fictícios. Constituição SHA-256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. `AGENTS.md`, `material-apoio/` e `artifacts/` continuam ignorados; os dois primeiros não constam em arquivos rastreados. Não foram copiados dados pessoais das referências.

Retorno preservado em `artifacts/chg17-before/`: código/requisitos, OpenAPI/DDL, inventário de versões e cópia anterior da `.venv` com 2.825 arquivos conferidos. Para retornar, encerrar o servidor e restaurar o conjunto coerente de código/requisitos/ambiente no caminho original; os executáveis copiados da venv podem referenciar esse caminho e não devem ser tratados como ambiente relocável. Não usar reset destrutivo nem apagar evidências/bancos.

Atualização **local**, sem commit/push/publicação; `.git` é somente leitura neste perfil. [Como executar e registrar a skill](../docs/atualizacao-fastapi.md). [Resultados estruturados](chg17-results.json).

## Revisão complementar — guia instalado relido em 26/12/2026

O usuário solicitou novamente a revisão pelo guia. Foram conferidos diretamente SKILL.md/upgrading.md da versão instalada, os padrões de parâmetros, Pydantic, transporte/exceções, inspeção de rotas, respostas, ciclo de vida e proxy. Os ajustes de aplicação já entregues permanecem adequados à migração. Não foram encontrados usos de marcadores FastAPI em defaults, Pydantic v1, regex legado, eventos startup/shutdown antigos ou importações próprias remanescentes de HTTPX. Nullable obrigatório e defaults continuam explícitos conforme os contratos.

Única correção complementar: `tests/test_chg02.py` passou de `openapi_spec_validator.validate_spec` para `validate`, removendo o uso obsoleto sem retirar asserções ou alterar o documento verificado. Factory/lifespan/middleware, representação dos recibos, SQLite/gate e HTML inline continuam conforme as decisões aprovadas; mover essas responsabilidades seria uma revisão arquitetural distinta, não uma exigência automática desta migração.

Validação desta revisão: **12 testes aprovados em 19,51s**, sem avisos, falhas ou pulos: teste de contrato CHG-02 + 11 BDD CHG-17, com `-W error::DeprecationWarning`. `pip check` sem conflitos. Evidência: `artifacts/chg17-review.xml`. A suíte integral anterior de 174 testes não foi repetida; essa rechecagem cobre a única alteração nova, os contratos e as jornadas de atualização, e não aumenta o total de testes distintos.

Nenhum código da aplicação, banco, asset, requisito de dependência ou Constituição mudou nesta revisão complementar. Limites de Colab real, link da skill e publicação descritos acima permanecem válidos.
