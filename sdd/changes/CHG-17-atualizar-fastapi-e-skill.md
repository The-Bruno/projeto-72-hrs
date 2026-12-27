# CHG-17 — Atualização do FastAPI e revisão pelo guia oficial da skill

Data: 26/12/2026 · Estado: **implementado e validado localmente**.

Solicitação: usar o guia de atualização da skill FastAPI para revisar o aplicativo e atualizar o necessário. Após a proposta deste CHG, o usuário aprovou explicitamente: **“Aprovo”**, em 26/12/2026, antes da alteração de dependências ou aplicação. Gate do AGENTS.md §1.4 cumprido.

## 1. Diagnóstico e fontes

O diagnóstico inicial foi somente leitura do aplicativo e metadados públicos, preservando o ambiente anterior. Versões anteriores verificadas: Python3.12.14, FastAPI0.115.6, Starlette0.41.3, Pydantic2.10.4, Uvicorn0.34.0, HTTPX0.28.1 e AnyIO4.16.0. O `requirements.txt` fixava as dependências principais. Não havia skill FastAPI dentro do pacote anteriormente instalado; a skill foi introduzida na versão0.133.1. O resultado da atualização aprovada consta na seção 8 e no relatório de validação.

A versão estável alvo é **FastAPI0.168.5**, publicada em25/12/2026, consultada em26/12/2026. Para não depender do gerenciador local inacessível, foram lidos o SKILL.md e as referências oficiais da própria tag alvo, obtidos diretamente do repositório público, sem instalar pacotes ou modificar `.agents/`:

- [Skill da tag0.168.5](https://github.com/fastapi/fastapi/blob/0.168.5/fastapi/.agents/skills/fastapi/SKILL.md).
- [Guia de atualização](https://github.com/fastapi/fastapi/blob/0.168.5/fastapi/.agents/skills/fastapi/references/upgrading.md).
- Referências da mesma tag: dependencies, responses, path-operations, pydantic, parameter-models e other-tools.
- [Notas de versão](https://fastapi.tiangolo.com/release-notes/), [instalação da skill](https://fastapi.tiangolo.com/ai-development/) e [migração HTTPX2](https://pydantic.dev/docs/httpx2/get-started/migration/).
- Metadados das versões em PyPI. Cópias consultadas em `artifacts/chg17-*-pypi.json`; guia/referências em `artifacts/chg17-fastapi-*.md`. Estes arquivos são evidências locais ignoradas pelo Git, não substituem instalação oficial.

## 2. Requisitos e versões aprovadas

| ID | Requisito | Aceite |
| --- | --- | --- |
| RF-58 | Atualizar a stack FastAPI com versões fixadas, documentar a skill da versão instalada e permitir sua descoberta/instalação pelo Library Skills quando o ambiente autorizar. | CA-58 |
| RF-59 | Aplicar os ajustes pertinentes do guia preservando contratos públicos, decisões financeiras, auditoria/idempotência, isolamento dos módulos e Fluxo de chamadas reais. | CA-59 |
| RNF-26 | Instalação reproduzível e reversível, comparação de contratos, testes de domínio/HTTP/navegador e manutenção da execução local/Colab com uma porta. | CA-58/59 |

| Componente | Atual | Versão aprovada e validada |
| --- | --- | --- |
| FastAPI | 0.115.6 | **0.168.5** |
| Starlette | 0.41.3, transitiva | **1.11.2**, fixada na atualização e compatível com o mínimo1.6.0 declarado pelo FastAPI alvo |
| Cliente HTTP do aplicativo/testes próprios | HTTPX0.28.1 | **HTTPX2 2.18.2**, conforme guia; HTTP/1.1/TCP real preservado |
| Pydantic | 2.10.4 | Manter2.10.4 inicialmente: satisfaz o mínimo2.9.0 declarado pelo alvo; trocar apenas se houver incompatibilidade comprovada e dentro do Pydantic v2, registrando versão/diferença antes de consolidar |
| Uvicorn | 0.34.0 | Manter0.34.0 inicialmente; validar startup/shutdown e factory |
| AnyIO | 4.16.0 instalado | Manter e fixar4.16.0 para reduzir variação do transporte/ciclo de vida |
| Python | 3.12.14 local | Alvo requer Python≥3.11; verificar o interpretador e os wheels no ambiente local/Colab antes da instalação |

Também fixar a resolução transitiva necessária, respeitando requisitos do alvo, sem congelar pacotes estranhos do ambiente de desenvolvimento: HTTPcore2, idna, truststore, typing-extensions, typing-inspection, annotated-doc, opentelemetry-api e dependências de Pydantic/Uvicorn. Não escolher versões de prerelease. Registrar plataforma, Python, hashes e `pip check`; testar instalação limpa antes de substituir a `.venv` usada para a apresentação.

Uma tentativa de `pip install --dry-run --ignore-installed --no-cache-dir --report ...` não conseguiu acessar PyPI por restrição de socket do ambiente (WinError10013). Essa limitação foi resolvida por downloads oficiais via curl autorizado, hashes conferidos e instalação offline limpa pelo pip. Resolução, instalação e pip check passaram antes da promoção para `.venv`; nenhuma liberação de ACL foi usada.

## 3. Achados concretos e ajustes

| Achado | Local | Ação proposta |
| --- | --- | --- |
| Inspeção presume que `app.routes` é uma lista plana de rotas com `path_regex/path/name`. O guia atual considera essa estrutura detalhe de implementação. | `app/infrastructure/http/runtime.py:caminho_publico`, `app/api/documentation.py:enrich_openapi`, `app/api/openapi.py` | Usar `fastapi.routing.iter_route_contexts` quando forem necessárias rotas reais e caminhos efetivos. Para inventário documental, preferir paths gerados pelo OpenAPI. Preservar rotas incluídas, aliases, documentação, IDs e mascaramento de identificadores inválidos no trace. |
| Marcadores Query permanecem em valores default. | Routers de auditoria, observabilidade, consentimentos e ofertas | Migrar para `Annotated` preservando nome, origem query, obrigatório/opcional, limites, defaults, aliases e ordem de chamadas Python. Não criar body para GET nem adicionar `extra='forbid'` a filtros anteriormente permissivos. |
| Cliente direto HTTPX e tipos de falhas/fixtures precisam migrar juntos. | `app/infrastructure/http/runtime.py`, `tests/http_server.py`, `tests/test_chg12.py`, `tests/test_chg13.py`, `tools/validate_runtime.py` | Migrar para `httpx2` explicitamente, incluindo Timeout, HTTPError, ConnectError, ReadError, transportes e verificações de tipo. Preservar loopback, trust_env=False, redirects=False, budgets, ciclo de vida, recibos e ausência de retry financeiro. Sem aliases globais em sys.modules. |
| A documentação pública precisa continuar OpenAPI3.0.3, apesar da geração moderna. | `app/api/openapi.py`, documentação de serviços e testes de contrato | Adaptar a conversão somente onde necessário e validar schema/referências/enums/nullability/valores monetários. Comparar todos os paths, métodos, parâmetros, exemplos, operationId e x-demo antes/depois; não regravar fixtures cegamente. |
| O alvo alterou tratamento de Content-Type, corpo omitido/null e validações desde a versão antiga. | Entrada FastAPI, exception handlers, schemas Pydantic e clientes | Exercitar os casos explicitamente. Clientes JSON devem enviar application/json. Preservar o envelope e a semântica de erros existente; documentar qualquer diferença observável inevitável antes de aceitar a implementação. Não relaxar validadores de risco/dinheiro para obter testes verdes. |
| Startup está em lifespan e middleware lê serviços/transporte em app.state. | `app/main.py`, `app/bootstrap.py`, middleware e servidor de testes | Verificar abertura/fechamento uma vez, isolamento entre factories, exceções e contexto. Manter a propriedade atual dos recursos; não mover para DI lifespan mecanicamente e deixar o middleware sem transporte. |

## 4. Aplicação criteriosa do guia

- **Manter factory `create_app` e Uvicorn.** Fazem parte da execução explicitamente adotada no Colab (thread/porta8000), da configuração de bancos/relógios/porta de teste e da ausência de inicialização ao importar. Não criar um app global com SQLite/rede no import. A recomendação genérica de CLI/app global não substitui essas restrições do projeto.
- **Manter SQLite sqlite3 nativo e os owners dos módulos.** Não introduzir SQLModel/ORM, novos bancos, serviços ou JOIN cruzado para seguir uma preferência genérica da skill.
- **Manter HTML/CSS/JS/imagens inline/no-store e fetch relativo.** A página não é um build SPA com catch-all. `app.frontend()`/montagem estática não deve substituir a renderização necessária ao proxy do Colab.
- **Instalação customizada do projeto:** conservar FastAPI base com dependências explícitas e Uvicorn programático, de acordo com a stack existente. Não instalar automaticamente os extras de Cloud/CLI/exportadores do pacote standard nem publicar/deployar o app. A presença transitiva de opentelemetry-api não autoriza enviar telemetria ou dados para um coletor.
- **Manter JSONResponse quando necessário aos contratos:** o executor usa status variáveis, headers, evidências e respostas idempotentes congeladas. Validar modelos e preservar representação/recibos; não trocar a serialização financeira por uma otimização genérica que altere respostas históricas.
- **Não trocar a exclusão financeira por um limite de concorrência de dependência.** O gate raiz e os filhos autorizados têm semântica transacional própria; um semáforo de recurso não é equivalente.
- Modelos já usam Pydantic v2/ConfigDict/model_dump/model_validate/pattern; não há migração v1/ORM/settings/JWT/passwords a executar. Não introduzir autenticação real, streaming, uploads, SSE ou observabilidade externa nesta atualização.
- SQL síncrono em trechos assíncronos merece medição separada, mas mover transações/locks para threads não é uma correção automática de versão. Validar latência/concorrência e registrar limitações sem alterar atomicidade neste CHG.

## 5. Critérios de aceite BDD

1. **Dado** um ambiente isolado suportado, **quando** instalar as versões fixadas, **então** FastAPI0.168.5, Starlette1.11.2 e HTTPX2 2.18.2 importam, `pip check` não acusa conflitos e o ambiente anterior continua disponível para retorno. CA-58.
2. **Dado** FastAPI atualizado, **quando** inspecionar o pacote e executar o fluxo autorizado de Library Skills, **então** SKILL.md e upgrading.md da versão instalada existem e podem ser consultados. Testar descoberta/instalação se houver acesso; se `.agents` continuar protegida, registrar esse limite e o caminho real do pacote, sem declarar instalação concluída nem alterar ACLs. CA-58.
3. **Dado** duas factories/bancos/portas temporários, **quando** iniciar, atender requisições e encerrar, inclusive após falha, **então** recursos ficam isolados, o transporte abre/fecha corretamente e não há rede/banco iniciado apenas por import. CA-59.
4. **Dado** routers incluídos com caminhos efetivos, **quando** gerar documentação e trace de chamada, **então** inventário/operationIds/x-demo e caminhos reais são preservados; identificadores inválidos continuam mascarados. CA-59.
5. **Dado** parâmetros Query válidos, omitidos e fora dos limites, **quando** consultar auditoria/trace/ofertas ou revogar consentimento, **então** nomes/defaults/required/aliases/erros e envelope mantêm a semântica anterior, sem body GET novo. CA-59.
6. **Dado** corpo válido, ausente, null, JSON inválido ou Content-Type incorreto, **quando** chamar endpoints representativos, **então** sucesso/validação/erros de domínio mantêm envelope e contexto; strings/bools em dinheiro continuam recusados e nenhuma entrada inválida efetiva operação financeira. CA-59.
7. **Dado** chamadas TCP entre serviços com falha, timeout ou resposta perdida após commit, **quando** usar HTTPX2, **então** exceções são corretamente traduzidas, recibo/idempotência recuperam a operação sem duplicar saldo/parcelas/evidências e não há retry financeiro automático. CA-59.
8. **Dado** os três perfis e sete modalidades, **quando** simular/contratar/revogar/Pix/Sicoob/consolidar dívidas, **então** permanecem decisões, pro-forma, deduplicação Medallion, auditoria5anos e isolamento das tabelas. CA-59.
9. **Dado** OpenAPI atualizado, **quando** validar/comparar com a referência, **então** continua3.0.3 com endpoints, modelos e exemplos corretos; nenhum path/operação é perdido por routers aninhados. Diferenças não cosméticas recebem justificativa e teste antes da aprovação técnica. CA-59.
10. **Dado** o simulador no browser, **quando** percorrer a cadeia real e abrir JSON/histórico/ferramentas/cenários/PDF, **então** permanecem Fluxo somente HTTP/120ms, inspeção sem replay, corpos vazios compactos, histórico em popup e teclado/foco, sem erros JavaScript. CA-59.
11. **Dado** instalação local e notebook gerado, **quando** iniciar pela factory e servir sob prefixo de proxy, **então** uma porta e recursos inline/no-store continuam operando. Verificar Python compatível e instalação limpa; distinguir testes locais de uma execução real do Colab. RNF-26.

## 6. Impactos em contratos, dados e artefatos

Sem mudança planejada de rota pública, envelope, regra regulatória/financeira, retenção, DDL, dados fictícios ou ownership. A migração do cliente HTTP é interna e exige atualizar fixtures de erro/transporte, não alterar a árvore de decisão. Manter HTTP200 para avaliação NEGADO e422 para efetivação recusada. Sem reescrita de evidências, contratos ou respostas idempotentes já persistidas.

Arquivos prováveis: requirements/constraints com versões resolvidas; runtime de transporte e adaptação de rotas; openapi/documentation; assinaturas Query dos routers indicados; testes/fixtures incrementais justificados; `tools/validate_runtime.py`; README/app README; gerador/notebook Colab se necessário para versão/check de ambiente. Frontend e assets permanecem como referência; alterar apenas se uma incompatibilidade observável exigir correção documentada. Constituição intocada.

## 7. Tarefas, validação e retorno

- [x] T-144 — Diagnosticar versão/skill ausente, ler skill/guia alvo e referências, levantar pontos de compatibilidade e sincronizar SDD antes do código.
- [x] T-145 — Aprovação explícita “Aprovo”, em26/12/2026, antes de T-146…T-154.
- [x] T-146 — Guardar referência de dependências/contratos/DDL/assets/dados fictícios e instruções de retorno; resolver pins em ambiente isolado, sem substituir a `.venv` de apresentação antes da validação. RF-58; RNF-26.
- [x] T-147 — Atualizar dependências fixadas e verificar skill/guia do pacote instalado; instalar/linkar pelo canal autorizado e registrar limitações reais. RF-58.
- [x] T-148 — Migrar inspeção de rotas/documentação/caminhos mascarados e preservar OpenAPI3.0.3. RF-59.
- [x] T-149 — Modernizar os parâmetros Query com Annotated e preservar contratos/validação. RF-59.
- [x] T-150 — Migrar transporte/testes/tools para HTTPX2, incluindo tipos de erro/fixtures/ciclo de vida. RF-59.
- [x] T-151 — Ajustar incompatibilidades efetivamente comprovadas de startup/contexto/serialização/erros, sem mudar semântica financeira. RF-59.
- [x] T-152 — Sincronizar documentação/notebook/checks de Python/dependências e retorno local. RNF-26.
- [x] T-153 — Validar11 BDD, suíte completa de domínio/contratos/arquitetura/TCP/navegador/PDF e instalação limpa; registrar casos/versões/plataformas, não só contagem consolidada. CA-58/59.
- [x] T-154 — Inspecionar UI e evidências, confirmar banco/Constituição/privacidade e entregar atualização local com limitações explícitas.

Dependências: T-144 → T-145 → T-146/T-147 → T-148/T-149/T-150 → T-151/T-152 → T-153 → T-154. Instalação/resolução, 11 BDD e suíte integral de 174 testes passaram. A mesma resolução foi promovida para `.venv`, com pip check e nova aprovação dos 11 BDD. [Evidências e limites](../../validation/chg17.md). Skill oficial disponível/descoberta no pacote; link em `.agents` não criado por proteção do ambiente. Nenhum Colab real ou push executado.

**Retorno:** encerrar o servidor atualizado; restaurar o conjunto anterior de requisitos/código a partir do snapshot local e recriar um ambiente a partir das versões anteriores; usar backup do banco fictício somente se um teste acidentalmente o tiver alterado. Não usar reset destrutivo do repositório nem apagar evidências. A atualização não requer migração de dados. Sem commit/push ou publicação nesta proposta.

## 8. Resultado da implementação

Rotas efetivas/mascaramento e documentação usam iter_route_contexts; Query usa Annotated; transporte/testes/tools usam HTTPX2 e seus tipos de erro. OpenAPI3.0.3 mantém 43 paths; apenas ctx/input opcionais foram adicionados ao schema genérico ValidationError. Content-Type application/json é exigido para corpo JSON (422 quando ausente); clientes existentes já enviam o header. DDL, factory, assets, seeds e Constituição idênticos ao snapshot. [Relatório completo e retorno](../../validation/chg17.md).

## 9. Revisão complementar solicitada em 26/12/2026

Guia upgrading.md relido diretamente da skill FastAPI instalada. Os ajustes de aplicação do CHG-17 permanecem presentes; não foram encontrados novos padrões de migração obrigatória entre os itens aplicáveis. As decisões sobre factory/lifespan, gate financeiro, SQLite, JSONResponse e renderização inline continuam fundamentadas na seção 4.

Antes da correção complementar, fica registrado o achado: `tests/test_chg02.py` usa o atalho obsoleto `openapi_spec_validator.validate_spec`. Substituir por `validate`, já usado no restante da suíte, preservando o documento validado e todas as asserções. Revalidar esse teste e os 11 BDD do CHG-17, tratando o aviso de depreciação como erro. Rastreabilidade: T-153, CA-59/BDD 9. Manutenção da validação do escopo já aprovado, sem nova funcionalidade, rota, dependência ou alteração de banco.

**Resultado:** correção aplicada; 12 testes aprovados em 19,51s, sem avisos, falhas ou pulos, com `-W error::DeprecationWarning`. `pip check` sem conflitos. Nenhum ajuste adicional no código da aplicação foi necessário nesta revisão. Evidência bruta em `artifacts/chg17-review.xml`; a execução integral anterior de 174 testes permanece registrada separadamente no relatório, sem somar rechecagens à contagem de testes distintos.
