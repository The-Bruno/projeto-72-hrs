# CHG-12 — validação e entrega local

25/12/2026. Aprovação explícita do usuário registrada antes da implementação. T-106…T-119 concluídas. **143 testes distintos aprovados no consolidado**, incluindo os20 BDD novos do CHG-12; nenhum teste ignorado, erro ou falha no resultado mais recente de cada caso. Constituição preservada; sem commit/push nesta entrega.

## Resultado entregue

Um FastAPI, um Uvicorn/worker/porta e um SQLite. Serviços em `app/modules/`, com contratos/clientes/repositories próprios; remoção do Core transversal. Comunicação de negócio por `httpx.AsyncClient`/TCP real em loopback, sem ASGITransport ou chamada direta ao serviço/repository vizinho. As27 tabelas têm proprietário declarado; teste estático de imports/SQL com fixtures negativas. Bootstrap administrativo usa lista fechada e entradas de seed dos proprietários.

Operações Bancárias confirma efeitos financeiros, auditoria raiz e recibo idempotente numa transação. Raízes recebem exclusão; filhos herdam contexto efêmero validado, sem readquirir lock. Não há transação esperando HTTP. Contextos/recibos são restritos à execução e não publicados. Prazos, profundidade/ciclos, falha de conexão, leitura lenta e resposta perdida são tratados sem presumir concessão/rollback. Recuperação utiliza também recibo durável, após perda da cópia em memória.

O Fluxo mostra somente tentativas HTTP reais da interação, com serviço chamador/destinatário, método/path, início, estado, status/duração, call_id e pai. Chamadas repetidas e várias raízes permanecem distintas. Sem cards de App/ação local/regras/Medallion/auditoria. Ação local fica neutra; Ferramentas, histórico e inspeção preservam o contexto. Cadência120ms, movimento reduzido e cancelamento de gerações não atrasam operações. Polling tardio não regride card concluído. Selecionar card inspeciona seu Request/Response. Histórico deduplicado por chamada.

## Evidências executadas

| Verificação | Resultado |
| --- | --- |
| Execução integral `artifacts/chg12-final.xml` |143/143 aprovados,493,45s. Uma advertência de depreciação da função de validação usada no teste legado, sem erro da aplicação. |
| Rechecagem final `artifacts/chg12-closeout.xml` |29/29 aprovados,46,75s:20 BDD novos,3 testes de inicialização técnica e6 testes de arquitetura/contratos/DDL/assets. |
| Consolidado `artifacts/chg12-consolidated.xml` |143 casos distintos;0 falhas/erros/ignorados, considerando o resultado mais recente por caso. |
| Backend/domínio/financeiro | Três perfis, sete produtos, consentimentos/carência, dedupe/cache/linhagem, fit/pro-forma, simular/contratar/parcelas, ofertas, Pix e bloqueio dinâmico por Sicoob. |
| Concorrência e falhas | Duas contratações concorrentes reavaliam margem; nested HTTP não bloqueia; falhas de auditoria no comando final de crédito/Pix revertem efeitos; retry da mesma chave não duplica. |
| Pix e correlação repetida | Simulação permanece vinculada à consulta original mesmo quando outro pedido reutiliza correlation_id; evidência é localizada por sessão/conta/correlação/ação/simulacao_id. |
| Transporte/segurança de contexto | Destino fixo loopback; ticket público forjado recusado; ciclos recusados; timeout/conexão sem status HTTP inventado; contexto UUID saneado e recibos ausentes do trace. |
| Trace/compatibilidade | Cursor incremental sem inventar chamadas; término da correlação independente da página consultada; replay mantém JSON original e produz somente nova tentativa raiz. |
| Contratos | OpenAPI3.0.3 validado; contratos anteriores preservados além dos metadados declarados. Novas rotas/comandos/security/headers e Meta em `openapi-chg12-overlay.json`. |
| Banco/histórico | DDL físico byte a byte igual à referência pré-CHG12; fixtureDDL preservada; reabertura/cache/evidências/hashes/replays anteriores mantidos. |
| Navegador/legibilidade | Jornadas completas, modais/teclado/Ferramentas/histórico, hierarquia/cadência e proxy com prefixo. CSS/dimensões CHG-10 preservados, sem diminuir fontes. |
| Recursos/Colab | HTML inline/base64 e no-store; URLs relativas; notebook continua com quatro células principais e loopback explícito na porta8000. Cliente HTTP fecha no shutdown. |
| Verificações estáticas | `node --check app/static/js/app.js` e compilação Python sem erros; imports sem banco/servidor/rede implícitos. |

Após a execução integral, os últimos ajustes de contexto/observabilidade/vínculo Pix e importação dos contratos por módulo foram revalidados nos29 testes finais. O consolidado **não representa uma segunda execução integral única** nem soma rechecagens como testes novos. Relatórios brutos/logs/capturas permanecem em `artifacts/`, ignorado pelo Git.

### Desempenho observado

`tools/validate_runtime.py`: Windows11/Python3.12.14, Uvicorn TCP em porta livre, Chromium, SQLite temporário,30 simulações medidas após um aquecimento. P95 navegador **389,1ms**, backend **342ms**, zero erros JavaScript. Dados e capturas fictícios; resultado local, sem proxy Google. Relatório `artifacts/runtime/report.json` e log `artifacts/chg12-performance.log`. É uma medição do ambiente, não uma garantia de SLA.

### Mapa dos vinte BDD

| BDD | Evidência principal |
| --- | --- |
| CHG12-CA-01 | TCP/Uvicorn real e transporte AsyncHTTPTransport, com cadeia de APIs. |
| CHG12-CA-02 | Propriedade das27 tabelas e exemplos negativos de imports/SQL/inserção cruzados. |
| CHG12-CA-03 | Core removido; serviços recebem infraestrutura, sem objeto de negócio vizinho. |
| CHG12-CA-04 | Observação pendente durante atraso controlado; pai/filho e ordem de início. |
| CHG12-CA-05 | Devedor200/NEGADO, trilha no JSON e somente chamadas na projeção. |
| CHG12-CA-06 | Cache reutiliza Gold; nenhuma chamada fictícia às fontes; dependência técnica real visível. |
| CHG12-CA-07 | Autorização recusada interrompe cadeia antes de dados/motor. |
| CHG12-CA-08 | Sete produtos × três perfis e cronograma/decisões preservados. |
| CHG12-CA-09 | Contratação/retry/rollback após tentativa de escrita financeira e falha da evidência final. |
| CHG12-CA-10 | Pix sem efeitos parciais, idempotência e vínculo da consulta mesmo com correlação repetida. |
| CHG12-CA-11 | Concorrência de concessões e coordenação sem deadlock. |
| CHG12-CA-12 | Sicoob atualiza risco e origem não pode ser escolhida pelo pedido Banestes. |
| CHG12-CA-13 | ConnectError/read timeout, status nullable quando não recebido e raiz503. |
| CHG12-CA-14 | Resposta/cópia em memória perdidas após commit: recuperar recibo SQLite e replay201 sem duplicação. |
| CHG12-CA-15 | Mesma rota em raízes distintas preserva IDs individuais e interação comum. |
| CHG12-CA-16 | Neutralidade, inspeção/Ferramentas, múltiplas raízes, cancelamento e movimento reduzido; cadência também revalidada em CHG-04. |
| CHG12-CA-17 | Destinos restritos, credencial forjada e ciclo recusados. |
| CHG12-CA-18 | DTOs/OpenAPI e ausência de credenciais no trace; UUID inválido/normalização/cursor/término e classificação de todas as APIs externas, incluindo snapshots. |
| CHG12-CA-19 | Banco existente/DDL/hash/replay e cache após reabertura. |
| CHG12-CA-20 | Prefixo proxy, recursos inline, uma porta e encerramento do cliente. |

## Limites e publicação

- Validação local Windows e proxy simulado. Google Colab/Drive e túnel público reais **não foram executados nesta sessão**; notebook/configuração foram atualizados e verificados localmente.
- Mudanças locais não foram publicadas no GitHub: o notebook remoto continua usando a versão de main disponível lá até uma publicação autorizada.
- Fontes bancárias, login e políticas permanecem demonstrativos. Propriedade dos dados é lógica/testada, não isolamento físico SQLite; implantação/falhas são compartilhadas.
- Evidências de conversa com as áreas permanecem pendentes; não foram tratadas como aprovação regulatória/produção.
- `.gitignore` protege AGENTS.md, material-apoio/, runtime e bancos; `git ls-files` não mostrou esses conteúdos protegidos. Nenhum commit/push foi realizado.
- Constituição SHA256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. DDL SHA256: `25fc1b6158754f06177c5bf85731254b0453280dfe0c74bfc5337669cd9750e8`.

## Próxima proposta

[CHG-13 — Fluxogramas por cenário e PDF paisagem](../sdd/changes/CHG-13-fluxogramas-cenarios-pdf-paisagem.md), somente SDD:13 cenários fictícios, ferramenta independente e PDF A3 paisagem vetorial/legível. Cinco documentos-base sincronizados. **Nenhum código/dependência/rota/exportação PDF do CHG-13 implementado; aguarda aprovação explícita.**
