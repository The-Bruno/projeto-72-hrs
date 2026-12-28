# Núcleo bancário básico

A versão anterior foi substituída pelo CHG-30 aprovado, recuperável na referência Git `baseline/chg30-antes`.

| Arquivo | Responsabilidade |
| --- | --- |
| main.py | Fábrica FastAPI e 35 operações aprovadas (incluindo Painel de Dívidas completo Res. 601 com Open Finance/SCR, Medallion e simulador, modalidade Saque FGTS completa com bloqueio Caixa, preferências Res. 602/603, Pix com cartão condicional, autorizações externas *append-only* e Receita Federal IRPF). |
| models.py | DTOs pequenos, dinheiro como string decimal em reais. |
| operations.py | Leituras e operações bancárias diretas. |
| database.py / schema.sql | Dez tabelas, seed, conexões e transações financeiras. |
| http.py | Cliente HTTP loopback, metadados e captura temporária de chamadas reais. |
| web/rendering.py / templates / static | Apresentação existente inline, sem fontes ou imagens externas. |

Entrada → GET cliente → GET contas do cliente. Transferência Pix → POST consulta da chave → transação local de débito/crédito. Nenhum await ocorre dentro da transação SQLite. Leituras comuns não geram chamadas por tabela.

Sem tabelas técnicas, motor, consentimentos, auditoria regulatória ou fontes externas nesta fase. Contexto `X-Cliente-ID` não é autenticação de produção. Não há retry automático nem idempotência durável de movimentações; uma nova confirmação é uma nova operação. O histórico HTTP é temporário e limitado a 200 interações.
