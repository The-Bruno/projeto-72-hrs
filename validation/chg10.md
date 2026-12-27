# CHG-10 — Dimensões anteriores restauradas

Reversão explicitamente solicitada em 24/12/2026 por “volte como estava antes”, registrada no SDD antes do código. RF-42/CA-42; T-93…T-96 concluídas. Entrega local, sem commit/push.

## Resultado e alcance da validação

**26 testes distintos afetados aprovados**, considerando o resultado mais recente de cada teste. A primeira execução teve 25 aprovados e uma falha no helper de teste que ainda verificava visibilidade no viewport após uma rolagem parcial. O helper foi ajustado para centralizar explicitamente cada alvo alcançável por rolagem; a reexecução dos oito testes desse módulo passou integralmente em 54,65s. Não houve alteração de aplicação entre essas duas execuções.

Evidências brutas preservadas: `artifacts/chg10-acceptance.xml` (execução inicial) e `artifacts/chg10-recheck.xml` (oito revalidações). `artifacts/chg10-affected-final.xml` consolida o último resultado por identificador de teste, com 26 aprovados e nenhuma falha/erro/pulo pendente; não representa uma nova execução integral. A suíte financeira de 110 testes aprovada antes desta reversão permanece histórica e não foi repetida: esta alteração de aplicação é restrita ao CSS.

Foram verificados os três BDD CHG-10, oito testes de acesso/inspeção adaptados à rolagem permitida, quatro de menu, oito de isolamento do Fluxo e verificações anteriores de geometria, ordem/responsividade e integridade de recursos.

## O que foi restaurado e preservado

O CSS anterior ao CHG-07 foi recuperado de referência com SHA-256 `4eb14c01407c8640433cb377068eaf1db04aebd1dda1e6efc8f25d509f94770b`. Fontes, margens, alturas, smartphone 300×624 e breakpoints voltaram ao estado anterior. Foram removidos o encaixe no viewport, redução proporcional do telefone e login compacto. A página pode voltar a rolar verticalmente; até1320px, o Raio-X volta à linha seguinte.

Mantido o bloco visual de Ferramentas CHG-08 e normalizados apenas os seletores necessários ao painel permanente CHG-09, sem estilos do ×. Menu com cinco opções, Fluxo sempre presente e exclusivo do simulador, inspeção de histórico e documentação/JSON preservados. **JavaScript e HTML têm exatamente os mesmos hashes CHG-09**; backend, APIs, DDL, dados, auditoria, dependências e notebook não foram alterados.

RF-38 e a parte de RNF-16/CA-38 de encaixe sem rolagem/compactação foram explicitamente revogados pelo pedido de reversão. Foram atualizadas somente essas expectativas; testes de acesso ao conteúdo, teclado, inspector, proxy e Fluxo permanecem ativos.

## Rastreabilidade e inspeção visual

| Critério | Evidência |
| --- | --- |
| CHG10-CA-01 | Comparação dos estilos computados e retângulos de 15 seletores com o CSS histórico independente em 1920×1080, 1585×992, 1440×900, 1280×720 e 390×844: fontes, linhas, padding, margens, dimensões e layout do login idênticos. |
| CHG10-CA-02 | Hashes JS/HTML iguais ao CHG-09; menu de cinco opções sem ocultação; interação do simulador atualiza o Fluxo e consulta de ferramenta o preserva. Oito BDD CHG-09 continuam aprovados, incluindo respostas tardias, histórico e reset neutro. |
| CHG10-CA-03 | Controles alcançáveis por rolagem, ausência de corte/zoom global e excedente horizontal, JSON integral/foco/Escape, menu responsivo e prefixo inline/no-store. |

Capturas inspecionadas: `artifacts/browser/chg10-restored-1585x992.png` e `chg10-restored-1440x900.png`; arquivos dos cinco viewports e medições em `artifacts/chg10-restored-measurements.json`. A comparação automática usa `tests/fixtures/style-pre-chg07.css` sem dados pessoais ou imagens incorporadas; `assets-chg10.json` altera somente a referência CSS. Referências históricas e hashes dos demais recursos permanecem intactos.

Constituição preservada, SHA-256 `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. Arquivos privados/banco continuam ignorados e fora dos arquivos rastreados; nada foi staged. Colab/Drive reais não foram reexecutados nesta rodada local.

## Como visualizar

Com o servidor local ativo, atualizar `http://127.0.0.1:8000/` com Ctrl+F5. O CSS é relido em GET `/`; não é necessário instalar dependência ou migrar banco. A rolagem vertical agora acompanha o comportamento anterior solicitado.
