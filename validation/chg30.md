# CHG-30 — Entrega local da base bancária simples

O pacote, a exclusão delimitada e os seis ajustes constitucionais foram aprovados explicitamente pelo usuário antes do código. A referência Git `baseline/chg30-antes` conserva a versão anterior. O banco fictício antigo foi excluído somente em `runtime/simulador.db`/sidecars e recriado do zero; nenhum backup externo ou Drive foi apagado/importado.

## Resultado implementado

- Dez tabelas e 83 atributos do novo modelo, dinheiro em centavos/Decimal e taxa escalada. Cliente é titular dos produtos, com zero/várias contas; destino do empréstimo é nullable.
- Inventário fechado de 17 rotas, com 14 operações de negócio e três técnicas; OpenAPI 3.0.3 validado, incluindo envelope de erro.
- Entrada chama GET cliente e GET contas por HTTP/TCP na mesma porta. Pix reconsulta destinatário por HTTP e grava débito/crédito em uma transação SQLite local.
- Saldo/extrato, depósito, saque, Pix com saldo, consulta de chaves, cartões/limites e empréstimos/parcelas ligados à interface. Sem concessão nova ou funções regulatórias antecipadas.
- Removidos routers, casos de uso, DDL/migrações e consumidores antigos da execução. Não há Core, proprietários técnicos, motor, consentimentos, auditoria regulatória, Medallion, fontes externas ou saga nesta fase.
- Layout/CSS, fonte Nunito e cinco imagens limpas comparados por hash com a referência anterior e preservados. Mudaram os controles e acessos funcionais, conforme o escopo aprovado.
- Colab/gerador continuam com quatro células principais; diretório BASICO_1 e pasta Drive próprios. Schema legado é recusado antes de restaurar. Não houve execução/publicação no Colab real nesta rodada.

## Verificação executada

```text
python -m pytest -q --tb=short --junitxml=artifacts/chg30/acceptance.xml
23 passed in 8.65s
```

São 13 verificações de aceite HTTP/SQLite, seis de interface Chromium e quatro de configuração/backup/notebook. Zero falhas, erros ou pulos. O servidor de testes usa TCP real e bancos temporários, sem ASGITransport e sem tocar o banco local da demo.

Cobertura: isolamento por cliente, conta opcional/múltipla, valores inválidos/centavos, saldo insuficiente e conta bloqueada, concorrência de saques, rollback forçado da segunda ponta Pix, confirmação/troca de destino, cartão/empréstimo sem conta, parentesco de chamadas, histórico/reset, JSON inerte, fontes e quatro viewports (1920×1080, 1440×900, 1280×720, 390×844). Backup novo foi restaurado em disco temporário; backup/local legado foi recusado sem modificação.

`node --check` e compilação Python passaram. O verificador de dependências conferiu 39 pacotes sem incompatibilidades. Banco local: `integrity_check=ok`, nenhuma falha de FK e todos os saldos conciliados com os lançamentos. C-04/C-08/C-09/C-10 comparados com a referência anterior e preservados; apenas os seis princípios aprovados foram substituídos.

## Servidor e print local

O servidor antigo com reload foi identificado/parado; a aplicação BASICO_1 foi iniciada em segundo plano em `http://127.0.0.1:8000/`, com saúde HTTP 200. A aba local existente do Chrome foi recarregada e mostrou a Home de Carlos Demo com R$1.000 e três chamadas reais: Entrada, Entrada → Clientes e Entrada → Contas. Nenhuma movimentação de teste foi feita no banco da demo para produzir o print.

Print solicitado: `artifacts/chg30/tela-final.png`; login adicional em `artifacts/chg30/login.png`. Capturados pelo Chromium contra o servidor local real, apenas com dados fictícios. Imagens, XML, logs e banco permanecem ignorados pelo Git.

## Limites e próxima etapa

Entrega para teste do usuário. Cartões e empréstimos são consultas a registros iniciais; não há contratação/pagamento de parcelas. Sem cheque especial em uso, Pix externo, rendimento, estorno ou idempotência financeira durável. O contexto de cliente é seleção demonstrativa e não autenticação de produção. Uma nova confirmação é uma nova operação; não há retry automático de mutações. Telemetria/histórico são temporários, não guarda regulatória.

Somente commits locais; nenhuma publicação remota desta nova base. Funções das Resoluções 601/602/603 serão acrescentadas individualmente após novos pedidos/aceites. Teste/aceite do usuário e evidências de negócio não foram inventados.
