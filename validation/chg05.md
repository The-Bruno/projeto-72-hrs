# CHG-05 — validação local

Execução em 24/12/2026 após aprovação explícita. Suíte integral: **84 aprovados, zero falhas/erros/pulos em 255,99s**; dois avisos de depreciação de dependências. Relatório JUnit: `artifacts/chg05-acceptance.xml`. Os seis testes incrementais passaram também isoladamente em 20,52s.

| Critério | Evidência executada |
| --- | --- |
| CHG05-CA-01 | Abertura e duas recargas com contagem SQLite zero, observação de ausência de card transitório, histórico vazio e controles aguardando ação. |
| CHG05-CA-02 | Contas/regras/saúde/estado/eventos/documentação sem evidências; envelopes e correlação verificados. |
| CHG05-CA-03 | Versão inexistente, validação Pydantic, UUID/conta/sessão inválidos, erro interno e falha de SQLite/IO, incluindo DB indisponível antes de resolver sessão. |
| CHG05-CA-04 | Entrada, consentimentos, painel/fontes, simulação, contratação e negativa continuam auditados; tentativa de opt-out por cliente não funciona; hashes e registros anteriores preservados. Rollback/idempotência cobertos pela regressão HTTP. |
| CHG05-CA-05 | Regras acionadas por Ferramentas, docs, JSON e histórico sem auditoria; OpenAPI/x-demo técnicos e versão3.0.3 validados. |
| CHG05-CA-06 | Boot atrasado não substitui Home; regressão de cadência/cancelamento/movimento reduzido e proxy executada. |

Renderização `artifacts/browser/chg05-opening-no-audit.png` inspecionada: apenas origem/abertura/interface no fluxo, JSON vazio e nenhuma evidência atribuída ao boot. Sintaxe JavaScript e diff sem erros; Constituição preservada. Nenhum DDL, evidência histórica ou banco de trabalho alterado; testes usam bancos sintéticos isolados. Sem commit/push.

Limites: execução deste incremento no Colab/Drive reais não repetida; a verificação de prefixo é local. Persistência SQLite não equivale a WORM; EV-01…EV-06 e guarda física continuam dependentes dos gates documentados. Este resultado é a referência anterior ao CHG-06, que possui gate e validação próprios.
