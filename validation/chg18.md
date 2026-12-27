# CHG-18 — colunas adaptativas com fontes preservadas

Autorização: “Continue”, após apresentação do CHG-18 e confirmação de 1920×1080, escala do Windows 100% e zoom 100%. Implementação local concluída. RF-60 / CA-60, RNF-27, T-155…T-161. **99 testes distintos aprovados**, sem falhas, erros ou pulos, em três execuções complementares; não se trata de uma execução integral de toda a suíte.

## Resultado visual

Somente `app/static/css/style.css` mudou na aplicação. Altura dos painéis entre 656px e 866px, calculada pela altura útil menos cabeçalho/respiros; padding externo vertical de 12px. Smartphone mantém largura de 300px no desktop e adapta apenas altura entre 480px e 624px. Margens verticais menores e distribuição flexível de Fluxo/JSON. Nenhuma regra de redução de fontes, line-height ou escala foi acrescentada.

| Viewport CSS | Altura da página antes → depois | Altura dos painéis | Altura do smartphone |
| --- | --- | --- | --- |
| 2560×1320 | 1320 → 1320 | 866 | 624 |
| 1920×1080 | 1080 → 1080 | 866 | 624 |
| 1920×950 | 992 → 950 | 866 | 624 |
| 1920×900 | 992 → 900 | 816 | 624 |
| 1585×992 | 992 → 992 | 866 | 624 |
| 1536×740 | 992 → 740 | 656 | 480 |
| 1440×800 | 992 → 800 | 716 | 540 |
| 1366×740 | 992 → 740 | 656 | 480 |

Em todos os oito desktops, largura e altura de rolagem externas ficaram dentro do viewport, com tolerância de 1px. A área útil de um navegador com barras não equivale aos 1080px físicos; as medidas 1920×950 e 1920×900 cobrem essa diferença sem presumir a área exata do navegador do usuário.

Responsividade: três colunas a partir de 1366px; duas entre 851–1365px, com Raio-X na linha seguinte; uma até 850px. Verificados 1280×720, 1024×768, 768×1024, 390×844, 360×800, 1366×650 e os limites 850/851 e 1365/1366px. Nessas áreas de fallback, rolagem vertical é permitida para manter leitura e acesso, sem rolagem horizontal. Área CSS de 960×480 também verificada como cenário equivalente a viewport reduzido por ampliação; **não é um ensaio de zoom nativo do navegador**.

Tipografia comparada em **11 viewports**, com o CSS anterior independente em `tests/fixtures/style-pre-chg18.css`, cujo hash corresponde ao manifesto CHG-16. Família, font-size, peso, line-height e letter-spacing iguais para títulos, endpoint, Fluxo, JSON, disparadores, histórico e textos/controles do smartphone. Nenhuma escala para comprimir a interface. Medições: `artifacts/chg18-typography.json`.

## BDD e regressão

| Execução | Casos | Tempo |
| --- | --- | --- |
| Oito BDD CHG-18 | 8 | 55.94s |
| Regressão afetada de layout/contratos/HTTP/browser | 83 | 455.98s |
| Abertura, decisões, cadeia HTTP e cenários/PDF | 8 | 56.12s |

BDD 1–3: encaixe, tipografia, login completo, áreas de ação e cinco disparadores operantes no desktop mais baixo. BDD 4: cadeia HTTP real extensa, todos os participantes preservados, acesso ao último card, Request com pelo menos três linhas e Response com seis; JSON de 400 itens acessível integralmente em rolagem interna e popups. BDD 5–6: corpos vazios independentes de uma linha, histórico sem replay, foco/Escape, estado da sessão e Ferramentas preservando o Fluxo. BDD 7–8: reorganização/breakpoints, fallback acessível, inline/no-store, prefixo local, OpenAPI3.0.3/43 paths e DDL.

A regressão inclui jornadas financeiras já existentes, Pix, decisões de crédito, consentimento, auditoria, isolamento de módulos, efeitos do Sicoob e cenários gráficos/PDF. Contrato OpenAPI completo e referências de DDL permanecem comparados. Os relatórios JUnit estão em `artifacts/chg18-bdd.xml`, `artifacts/chg18-regression.xml` e `artifacts/chg18-journeys.xml`; nenhum caso aparece em mais de uma contagem.

Expectativas antigas de altura, rolagem e proporção fixa foram substituídas somente quando superadas pelo CHG aprovado. As verificações de tipografia/leitura permanecem e ganharam comparação independente mais abrangente. `assets-chg18.json` altera somente o hash CSS; manifests e fixtures históricos preservados.

## Inspeção visual e integridade

Capturas inspecionadas: `artifacts/chg18/after-1920x950.png`, `after-1536x740.png`, `after-1024x768.png`, `after-360x800.png` e `artifacts/browser/chg18-content-1366x740.png`. Outras capturas e retângulos dos controles estão em `artifacts/browser/chg18-*.png` e `artifacts/chg18-desktop.json`. Diagnóstico comparativo de 16 viewports em `artifacts/chg18/before.json`/`after.json`; imagens de referência anterior foram renderizadas com o CSS preservado, sem restaurar a aplicação.

Comparação SHA-256 com `artifacts/chg18-before/manifest.json`: somente CSS alterado em app/. Backend, HTML, JS, DDL, seeds, imagens/fontes, dependências, gerador/notebook e Constituição preservados. Constituição: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. Testes usam SQLite temporário e dados fictícios; nenhum dado pessoal de material-apoio foi usado. AGENTS.md/material-apoio/artifacts continuam ignorados.

## Como conferir e limites

Com o servidor local em execução, atualizar a página; o renderer relê o CSS e o embute com no-store. Testar com janela maximizada, zoom 100%, e depois redimensionar. Não é necessário reinstalar dependências ou reinicializar o banco.

Teste físico nos monitores de 24 e 20 polegadas continua a cargo do usuário; não foi executado nesta sessão. Resolução/escala do monitor de 20 polegadas não foram presumidas. Google Colab/Drive/túnel e zoom nativo não foram executados; proxy local foi validado. Alteração local, sem commit/push/publicação. Backup anterior em `artifacts/chg18-before/`; sem migração de banco.
