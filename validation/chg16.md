# CHG-16 — JSON vazio e histórico em popup

Implementação e validação local concluídas em 26/12/2026 após aprovação explícita “aprovo”. Constituição preservada; nenhum commit/push nesta entrega.

## Resultado

Request e Response usam um estado visual independente de corpo vazio: uma linha com padding vertical de6px e fonte12px preservada. A classe remove a altura mínima/expansão do Response apenas quando vazio. Payloads ausentes, `{}`, `[]` e strings vazias ficam compactos; `false`, `0` e envelopes com `dados` vazio continuam completos. O payload original permanece disponível, inclusive `null`/`undefined`, sem substituir esses valores por `{}`.

O acionador com aparência de link abre um diálogo acessível com snapshot das últimas200 chamadas. Não expande a página e não faz HTTP. A seleção fecha o diálogo e mostra os JSONs daquela chamada, sem replay ou alteração do Fluxo. Novas chamadas atualizam o contador e aparecem na próxima abertura, sem deslocar os itens já capturados. Escape/Fechar restauram foco; reset e outras inspeções fecham o histórico.

## Testes e correções encontradas

- BDD inicial: **8 aprovados em44,10s**, `artifacts/chg16-bdd.xml`.
- Regressão direcionada:47 aprovados e uma falha de foco na passagem JSON ampliado → documentação, em304,66s, `artifacts/chg16-regression.xml`. A rechecagem isolada dos nove testes de documentação passou, mas o fechamento foi tornado determinístico para evitar eventos atrasados.
- Protegido o novo snapshot contra eventos `close` do inspetor anterior e tratado Escape com limpeza/restauração de foco síncronas. O teste adicional de abertura imediata de documentação exercita esse caso.
- Rechecagem de29 casos:28 aprovados e uma falha no novo teste de limpeza do snapshot do histórico após Escape, em165,51s, `artifacts/chg16-final-recheck.xml`. Corrigido o mesmo intervalo entre restauração nativa de foco e entrega de `close`, tratando `cancel` do histórico diretamente.
- **Fechamento com a versão final:11 aprovados em62,17s**, `artifacts/chg16-closeout.xml`: os oito BDD completos, o teste de foco que falhou na regressão e duas verificações de assets/inline/menu/Fluxo.
- **Consolidado:56 testes distintos com resultado aprovado na execução correspondente à sua última rechecagem**. Não representa uma segunda execução integral em uma única versão. Detalhes por caso/execução e hashes finais em `validation/chg16-results.json`.
- `node --check app/static/js/app.js`: aprovado.

Cobertura: corpo vazio/preenchido e alternância independente, preservação de JSON e erros, Request GET sem corpo, JSON extenso ampliado, documentação/OpenAPI, teclado/Escape/foco, histórico vazio/com200 itens, concorrência de chegada/seleção, ausência de replay/evidência adicional, reset, Fluxo isolado, dimensões/fontes em cinco viewports e HTML inline/no-store com prefixo de proxy.

## Inspeção visual e limites

Capturas inspecionadas em `artifacts/browser/`: `chg16-initial.png`, `chg16-history-1585.png` e `chg16-history-390.png`. O corpo vazio ocupa uma linha, mantendo o cabeçalho. O popup cabe no viewport desktop/móvel, mantém o fechamento visível e rola sua lista internamente. O caso1280×640 também foi medido e capturado no teste.

Constituição SHA256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. Hashes incrementais em `tests/fixtures/assets-chg16.json`; manifestos históricos preservados. Sem mudança de dependência, API, banco, dados, política financeira ou notebook. Não foi executado um runtime Google Colab nem repetida a suíte integral do backend; a renderização com proxy foi testada localmente.
