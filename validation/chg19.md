# CHG-19 — JSON condicional e chamadas HTTP destacadas

Autorização: **“Aprovado.”**, registrada antes do código, após a definição explícita de ocultar Request de GET sem corpo. RF-61/62, RNF-28, CA-61/62, T-162…T-170 concluídas localmente. **109 testes distintos aprovados no consolidado**, incluindo dez BDD novos. A regressão foi direcionada às áreas afetadas; não representa uma execução integral de toda a suíte.

## Resultado

Request e Response começam ocultos e aparecem independentemente, conforme a presença do respectivo corpo na chamada selecionada. GET sem corpo oculta Request; POST sem corpo e resposta HTTP sem corpo também não criam placeholders. JSON vazio efetivamente capturado (`{}`, `[]`, `null`, string vazia/whitespace) permanece em uma linha, preservando o payload e a ampliação. `false` e `0` continuam presentes.

Os snapshots do histórico e do Fluxo conservam essa política, sem repetir chamadas. Controles ocultos ficam desabilitados e fora da navegação por teclado; mudança de seleção devolve foco a um controle visível quando necessário. Reset concluído limpa a seleção e invalida respostas atrasadas. Cancelamento ou falha preserva a inspeção anterior e as evidências persistidas.

O Fluxo tem um card alinhado por chamada HTTP real, com origem → destino, método em badge azul, endpoint completo e badges separados de status e duração com relógio. Sucesso usa card verde claro, check externo e conector vertical; pendência e erro têm textos/ícones próprios. HTTP200 com decisão financeira NEGADO mostra ambos separadamente. Identidades, pais, ordem, atualização do mesmo elemento focado e revelação visual de 120ms foram preservados.

## Presença capturada e limites dos dados existentes

No cliente, presença de Request vem do corpo enviado e presença de Response dos bytes recebidos, antes do parse JSON. Os indicadores auxiliares ficam no frontend. O executor existente normaliza Request ausente para `{}` nos eventos; todos os GET do contrato atual não possuem requestBody. Para snapshots internos de GET/HEAD, essa normalização não é tratada como corpo enviado. Não foi criado novo campo REST/DDL, nem alterado o transporte dos serviços. Corpos JSON `null` explícitos são distinguíveis da ausência quando há sinalização de captura; os testes verificam ambas as situações.

## BDD e regressão

| Execução | Resultado | Tempo |
| --- | --- | --- |
| Dez BDD CHG-19, versão final | 10 aprovados | 25.95s |
| Regressão afetada | 97 aprovados; 2 verificações ajustadas abaixo | 257.89s |
| Rechecagem das duas verificações | 2 aprovados | 5.75s |

Os dois casos rechecados são os mesmos da regressão, contados uma única vez nos **109 testes distintos**. O primeiro ainda tentava ampliar Request de GET sem corpo; passou a usar POST real com ambos os corpos para verificar isolamento dos popups. O segundo esperava somente a seleção da resposta antes de comparar o Fluxo, embora a leitura final dos eventos HTTP ainda estivesse em andamento; agora aguarda o término da ação, sem sleep fixo. Nenhuma alteração adicional na aplicação foi necessária após os dez BDD.

BDD CA61-01…06: abertura sem auditoria, GET com query, POST e erro JSON completos, ausência versus JSON vazio/false/zero, reset cancelado/recusado/concluído com resposta atrasada, histórico sem replay e foco. CA62-01…04: campos reais/alinhamento/pais, pendência e 200/201/403/422/falha de transporte, decisão NEGADO separada, identidade/foco, cadência/cancelamento/movimento reduzido, tipografia, endpoint longo e texto malicioso inerte.

A regressão inclui jornadas do smartphone, consentimentos, Pix, empréstimos, Sicoob, ofertas, auditoria, isolamento entre módulos, documentação, inspeção, Ferramentas, histórico, cenários/PDF, contratos OpenAPI e DDL. Relatórios brutos: `artifacts/chg19-bdd.xml`, `artifacts/chg19-regression.xml`, `artifacts/chg19-recheck.xml`. Consolidado reproduzível em [chg19-results.json](chg19-results.json).

## Inspeção visual e responsividade

Referência privada inspecionada: `material-apoio/fluxo-separado.png`; nenhuma cópia foi incorporada ao app ou à documentação. Capturas inspecionadas em `artifacts/browser/`: `chg19-initial.png`, `chg19-flow-1920x950.png`, `chg19-chain-1366x740.png`, `chg19-chain-390x844.png` e `chg19-responsive-1366x740.png`/`390x844.png`. Hierarquia, cards verdes, badges e conectores correspondem à composição aprovada, mantendo fontes existentes.

Família, tamanho de fonte e altura de linha comparados em **14 viewports** com a referência independente `tests/fixtures/style-pre-chg19.css`, cujo SHA-256 corresponde ao CSS CHG-18. Matriz: 1920×1080/950/900, 1536×740, 1366×740, 1280×720, 1024×768, 768×1024, 390×844, 360×800, 850/851×900 e 1365/1366×900. Medidas em `artifacts/chg19-viewports.json`.

Nenhuma rolagem horizontal; nos desktops ≥1366×740, nenhuma rolagem externa vertical. Fallback mantém rolagem vertical para acesso integral. Campos/badges permanecem dentro dos cards, inclusive nomes longos de status em 1366×740. Endpoint extenso pode aumentar a altura do card, com último badge alcançável na rolagem interna. Contratos de todos os GET atuais confirmados sem requestBody; OpenAPI3.0.3 com 43 paths, DDL e renderização inline/no-store sob prefixo local revalidados.

## Integridade e como conferir

Comparação SHA-256 com `artifacts/chg19-before/manifest.json`: somente `app/templates/index.html`, `app/static/css/style.css` e `app/static/js/app.js` alterados na aplicação. Backend, banco/seeds, imagens/fontes/vendor, ferramentas e notebook permanecem idênticos à baseline. `assets-chg19.json` registra os três recursos; fixtures históricas preservadas, com acréscimo de documentação no README das fixtures. `node --check` aprovado. `git diff --check` do workspace ainda aponta uma linha vazia preexistente no fim de tests/test_domain.py, cujo hash não mudou neste CHG; nenhum erro de whitespace foi acrescentado nos arquivos desta alteração.

Constituição intacta: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. AGENTS.md, material-apoio e artifacts permanecem ignorados. Testes usam SQLite temporário e dados fictícios; nenhum banco local do usuário foi migrado/resetado. Sem nova dependência, commit, push ou publicação nesta rodada.

Com o servidor local em execução, recarregue a página com **Ctrl+F5**. Não é necessário reinstalar dependências ou reinicializar SQLite. Testes físicos nos monitores de 24/20 polegadas, zoom nativo e Google Colab/Drive/túnel reais não foram executados; foi validado o prefixo/proxy local.
