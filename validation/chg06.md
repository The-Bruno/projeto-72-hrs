# CHG-06 — refatoração modular validada localmente

Autorização explícita “refatore” registrada em 24/12/2026 antes da extração. A referência CHG-05 já tinha **84 testes aprovados**; fontes, contrato, DDL e hashes foram inventariados antes da reorganização. Entrega somente local, sem commit/push.

## Resultado

**90 aprovados, zero falhas/erros/pulos em 253,19s.** Dois avisos de depreciação de dependências, sem falhas: alias AnyIO do TestClient e atalho do validador OpenAPI. JUnit em `artifacts/chg06-acceptance.xml`. Os seis testes incrementais de arquitetura/equivalência passaram isoladamente; os 43 de domínio/modelos/API também foram executados durante a extração. A execução integral acima é a verificação final da aplicação refatorada.

`app/main.py` contém somente factory/configuração/composição. Foram separados routers por assunto, schemas, serviços, repositórios, integrações ASGI, erros/OpenAPI, utilitários e renderizador. SQL operacional reside nos repositórios; infraestrutura de conexão/DDL/seeds/backup permanece em storage. Serviços não importam FastAPI/Starlette/httpx. O domínio é composto sem uma segunda cópia dos algoritmos.

HTML foi movido para templates e os recursos para static/css, js, img, fonts/nunito e vendor/chartjs. Renderizador e ferramentas acompanham os novos caminhos. A factory/variáveis de ambiente e o comando Uvicorn foram preservados. O notebook e seu gerador não precisaram mudar: continuam chamando a mesma factory e o mesmo instalador, que agora prepara Chart.js no novo destino.

## Rastreabilidade BDD

| Critério | Evidência executada |
| --- | --- |
| CHG06-CA-01 | Importação de todos os módulos sem rede/thread/DB; inspeção das fronteiras SQL/HTTP; factories com Store/core/lock/serviços e sessões independentes. |
| CHG06-CA-02 | Documento OpenAPI inteiro igual à referência capturada antes da refatoração, incluindo as 29 operações documentadas e schemas/operationIds; validador3.0.3 e suíte HTTP aprovados. |
| CHG06-CA-03 | Regressão de idempotência, concorrência, falha de evidência/rollback, erros e correlação; seis BDD CHG-05 preservados; fontes ASGI executadas sem deadlock. |
| CHG06-CA-04 | DDL real igual ao anterior; reabertura de DB sintético com igualdade de todas as tabelas antes de novas ações, reutilização da execução Gold e preservação integral das evidências antigas. Regressão de dedupe/limites/pro-forma/perfis e consumidores aprovada. |
| CHG06-CA-05 | SHA-256 de HTML/CSS/JS, biblioteca, fonte, licença e cinco imagens comparado à captura prévia; arquivos nas novas pastas e sem cópias antigas. VENDOR.md atualiza somente a documentação de caminhos/proveniência. HTML inline/no-store e placeholders resolvidos. |
| CHG06-CA-06 | Testes de navegador anteriores aprovados: cinco resoluções, geometria, jornadas completas, docs/JSON, histórico, cadência120ms, cancelamento/poll tardio, movimento reduzido e teclado. Capturas da execução final inspecionadas. |
| CHG06-CA-07 | FastAPI/Uvicorn real em testes e proxy de prefixo local; instalador Chart.js com destino novo e download fixo/idempotente testado sem rede; ferramentas compiladas e geração de fixture estática executada. Factory/notebook preservados. |
| CHG06-CA-08 | Suíte integral/JUnit, revisão de imports/caminhos/diff, Constituição preservada e ignores conferidos. Nenhum commit/push. |

## Inspeção visual e integridade

Inspecionadas as cinco capturas da execução final: `artifacts/browser/chg04-layout-1920.png`, `-1585.png`, `-1440.png`, `-1280.png` e `-390.png`. A composição/adaptação aprovadas permanecem: Simulador → Fluxo → Raio-X, sem overflow da página; em1280px o Raio-X segue abaixo, conforme o breakpoint existente. Abertura mostra origem/ação/interface e Raio-X aguardando interação. Sem mudança visual no CHG-06.

Referências versionáveis em `tests/fixtures/`: OpenAPI, DDL e hashes, sem dados pessoais. `node --check app/static/js/app.js`, sintaxe da ferramenta CJS, compilação Python e `git diff --check` aprovados. Constituição SHA-256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. AGENTS.md, material-apoio e runtime/simulador.db continuam ignorados; nada foi staged.

## Uso e limites

Reiniciar uma vez o processo antigo do servidor após a movimentação de módulos e iniciar pelo comando habitual `python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload`, usando o Python da .venv. Detalhes em [app/README.md](../app/README.md) e no README da raiz.

Não houve remodelagem/migração de dados ou nova dependência de execução. Colab/Drive reais não foram reexecutados neste incremento: o teste de prefixo é local, e a atualização remota dependerá de publicação futura autorizada. Retenção SQLite continua lógica e não representa WORM; evidências EV-01…EV-06/aceite de áreas permanecem pendentes. Resultados antigos de performance/Colab são históricos, não novas medições desta refatoração.
