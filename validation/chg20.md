# CHG-20 — títulos sem prefixo App repetido

Autorização explícita “Aprovado.” registrada antes do código. RF-63 / CA-63; T-171…T-176 concluídas localmente.

Chamadas com origem app no Banestes mostram somente o destino: Entrada, Consentimentos, Motor de Crédito etc. A contratação externa do Sicoob mostra **App Sicoob → Fontes Externas · Simuladas**. Chamadas entre serviços continuam com origem → destino, como **Entrada → Consentimentos**. Títulos visíveis e nomes acessíveis usam a mesma composição.

A identificação usa origem e endpoint do evento, desconsiderando query na operação Sicoob. Não depende da tela atual e não renomeia chamadas internas a Open Finance/SCR como Sicoob. A abertura local do aplicativo continua sem criar cards. Origem/destino técnicos permanecem intactos no trace e no JSON.

## Validação

- **24 testes distintos aprovados** na regressão afetada, em 59.41s. Inclui dez BDD CHG-19, oito casos CHG-09, preservação completa de OpenAPI/DDL/assets, Ferramentas e proxy inline. Relatório: `artifacts/chg20-regression.xml`.
- Rechecagem 1/1 aprovada em 2.78s após ampliar a asserção da consulta real de consentimentos: título Consentimentos e nome acessível correspondente. Esse caso já integra os 24 testes, sem dupla contagem. Durante a ampliação, a expectativa foi ajustada para selecionar o último card da interação, pois a consulta anterior à auditoria também pertence à mesma cadeia.
- CA63-01/02: consulta real de consentimentos sem prefixo; login real com títulos Entrada, Entrada → Operações Bancárias e Entrada → Consentimentos, mantendo método/status/tempo, pais e inspeção.
- CA63-03: navegação Sicoob sem card artificial; contratação real com título explícito e nome acessível correspondente.
- CA63-04: ensaio complementar Chromium/Uvicorn com resposta real do Sicoob retida no navegador. Voltar ao Banestes cancela a geração anterior; liberar a resposta não restaura o fluxo antigo. Selecionar o histórico não repete HTTP. O evento capturado mantém o título Sicoob mesmo com login Banestes ativo e com query no endpoint. Resultado: `artifacts/chg20-stability.json`; script local `artifacts/check_chg20_stability.py`.

Capturas: `artifacts/browser/chg19-flow-1920x950.png`, `chg19-chain-1366x740.png`, `chg19-chain-390x844.png` e `chg20-sicoob.png`. Nenhuma redução de fonte ou mudança CSS. A matriz de 14 viewports e os casos de foco/cadência do CHG-19 foram revalidados na regressão. Não é uma execução integral de toda a suíte.

## Integridade e limites

Baseline em `artifacts/chg20-before/manifest.json` e JS anterior preservado localmente. Somente `app/static/js/app.js` alterado na aplicação; CSS/HTML, backend, contratos, DDL/seeds, imagens/fontes/vendor, ferramentas e notebook intactos. Manifesto incremental `tests/fixtures/assets-chg20.json` somente para JS; manifestos históricos preservados. `node --check` aprovado. Constituição SHA-256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`.

Dados de teste exclusivamente fictícios em SQLite temporário. Sem instalação, migração, commit/push ou publicação. Colab real e testes físicos dos monitores não executados. Com o servidor local em execução, recarregue com **Ctrl+F5**.
