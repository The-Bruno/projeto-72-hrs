# CHG-25 — Histórico no menu Opções

Implementado após aprovação explícita “sim” em 26/12/2026. O histórico e o contador passam ao primeiro item do menu **Opções**; removidos seu bloco/separador abaixo do Response. Popup e snapshot local de até 200 chamadas preservados. Selecionar uma chamada não a reexecuta nem modifica o Fluxo. Fechar por ×/Escape/seleção devolve o foco ao item visível; outros modais e fechamentos tardios são protegidos.

## Validação executada

244 testes distintos aprovados no consolidado integral/rechecagem, incluindo os cinco BDD novos; sem pendências de falha, erro ou pulo. [Consolidado por teste](chg25-results.json). Comando reproduzível: `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -t . -v`. Execução Windows local com Chromium, Uvicorn/TCP e bancos SQLite temporários; nenhum teste ignorado. O ensaio preliminar detectou uma expectativa antiga que lia texto de um contador agora oculto; a consulta foi adaptada ao DOM. A execução integral de 244 testes levou 763.319 segundos e aprovou 242, com dois erros de navegação de testes antigos. Após adicionar esperas pelo fechamento nativo do popup/retorno do foco, a rechecagem dos oito testes CHG-16, um browser CHG-17 e cinco BDD CHG-25 passou 14/14 em 52,179s. Nenhuma mudança adicional da aplicação foi necessária. [Execução integral original](chg25-initial-results.json) e [rechecagem](chg25-recheck-results.json) preservadas separadamente; o consolidado não é uma segunda execução integral.

| BDD | Evidência automatizada em `tests/test_chg25.py` |
| --- | --- |
| CA71-01 | Acionador único no menu, contador vazio/preenchido, popup, correlação e ausência do bloco antigo. |
| CA71-02 | Snapshot estável durante nova resposta, seleção/JSON completo sem replay, auditoria ou alteração dos cards/arestas. |
| CA71-03 | ×/Escape, reabertura rápida, concorrência de modais, cancelamento/falha/sucesso do reset e resposta da sessão antiga. |
| CA72-01 | Nome visível/acessível, sete ações ordenadas, teclado, divisor, ferramentas e link seguro para docs. |
| CA72-02 | Cinco viewports, espaço liberado, comparação independente das fontes, popup e proxy inline/no-store; OpenAPI 3.0.3/60 caminhos. |

Regressão integral inclui jornadas bancárias/consentimentos/Pix/contratos, auditoria, dados, arquitetura HTTP e os conectores causais do CHG-24. Testes antigos passam a navegar por Opções antes de abrir histórico e fecham o menu antes de acionar controles cobertos. Fixtures históricas não foram substituídas; o manifesto CHG-25 é incremental.

## Layout e integridade

Inspeção visual concluída nas capturas `artifacts/browser/chg25-menu-1920.png`, `chg25-menu-390.png` e `chg25-history-mobile.png`. Testados viewports 1920×1080, 1366×768, 1024×768, 768×1024 e 390×844. Título/contador sem sobreposição, menu e popup acessíveis, sem scroll horizontal da página. Fontes gerais idênticas ao CSS independente anterior; o novo item herda a fonte do menu. Response ganha mais de 30px de altura no ensaio 1920×1080.

[Integridade comparada à baseline](chg25-integrity.json): somente HTML, CSS, app.js e proteção de foco de cenarios.js alterados na aplicação, além de documentação. Backend/Python, DDL, notebook, dependências, imagens/fontes e 30 fixtures históricas intactos. Constituição SHA256 `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. AGENTS.md, material-apoio/ e bancos runtime continuam ignorados.

[Verificação do servidor local](chg25-live.json): GET / em http://127.0.0.1:8000 retornou 200/no-store, com Opções e histórico único dentro da navegação. Atualize com Ctrl+F5. A auditoria persistida não é o histórico local: reset não apaga evidências anteriores do SQLite.

## Limites

Entrega local; sem commit, push ou publicação nesta rodada. Colab real, Google Drive e monitores físicos não foram executados novamente. O proxy prefixado foi validado localmente. As capturas e o log bruto `artifacts/chg25-suite.log` ficam no diretório ignorado; resultados por teste e verificações estão neste diretório. Governança com áreas continua dependendo das evidências humanas previstas no projeto.
