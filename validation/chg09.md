# CHG-09 — Fluxo exclusivo do simulador e sempre visível

Aprovação explícita “aprovo” registrada em 24/12/2026 antes do código. RF-40/41, RNF-17, CA-40/41 e T-87…T-92. Entrega local sem commit/push.

## Resultado

**110 testes aprovados, zero falhas, erros ou pulos em 385,06s (JUnit).** Os oito testes específicos também passaram isoladamente em 51,60s. Dois avisos de depreciação de dependências já existentes (alias AnyIO do TestClient e atalho do validador OpenAPI), sem impedir a execução. Evidência específica em `artifacts/chg09-targeted.xml`; resultado integral em `artifacts/chg09-acceptance.xml`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q -o cache_dir=artifacts/pytest-cache-chg09-full --junitxml=artifacts/chg09-acceptance.xml
```

## Comportamento implementado

Somente ações do smartphone Banestes/Sicoob, botões Android e disparadores de ofertas iniciam/substituem o Fluxo. Ferramentas, documentação, JSON ampliado e histórico preservam a geração, correlação, eventos, cards e contexto atuais. Uma cadeia em andamento pode concluir suas etapas enquanto o usuário inspeciona uma ferramenta, sem atribuir essa continuidade à inspeção.

As consultas de Ferramentas passam por `inspectAPI`, com seleção do Raio-X independente do contexto do Fluxo. Não alteram a classificação de auditoria nem enviam uma dispensa de evidência ao servidor. O histórico apresenta o snapshot já recebido, sem reexecutar a operação e sem projetar a chamada antiga no Fluxo atual. Respostas de inspeção antigas não sobrescrevem uma seleção mais recente; ferramentas fechadas não recebem atualização de conteúdo atrasada.

Mostrar/Ocultar Fluxograma, botão ×, ícone exclusivo, bindings, estado booleano e ramificações de ocultação foram removidos. O painel permanece visível, preservando ordem/layout responsivo; o menu mantém cinco opções e o estilo aprovado. Reset confirmado cancela timers/polls da sessão anterior e limpa seu contexto para “Aguardando interação”; abrir/cancelar a confirmação preserva a cadeia. A próxima ação do simulador inicia a cadeia da nova sessão.

## BDD e evidências

| Critério | Verificação executada |
| --- | --- |
| CHG09-CA-01 | Comparação integral do contexto/geração/correlação/eventos/modelo/HTML e identidade de nó antes/depois de seletor, JSON por clique/Escape, documentação e expansão/rolagem de histórico. |
| CHG09-CA-02 | Catálogo, regras, auditoria e paginação mantêm o Fluxo; comparação das evidências gravadas com a política vigente, regras técnicas sem evidência e simulação de erro HTTP503 sem contaminar o contexto. |
| CHG09-CA-03 | Navegação Android, alternância Sicoob, preenchimento e contratação externa reais, disparador negado por governança e movimento reduzido; nova interação substitui a cadeia e só participantes reais aparecem. |
| CHG09-CA-04 | Resposta de ferramenta retida enquanto o simulador muda e outra inspeção é selecionada; resposta do simulador retida enquanto catálogo é consultado. Liberação em ordens diferentes preserva origem do Fluxo e seleção mais recente do Raio-X. |
| CHG09-CA-05 | Histórico seleciona response anterior com igualdade de JSON; documentação/modal operantes; nenhuma requisição bancária reexecutada, evidência adicional ou alteração do Fluxo. |
| CHG09-CA-06 | Cinco opções na ordem, ausência real dos seletores/binding/estado de ocultação, painel visível em desktop/mobile e capturas do menu. |
| CHG09-CA-07 | Abrir/cancelar reset mantém snapshot; confirmar cria nova sessão e estado neutro, preserva evidências anteriores e ignora polling antigo retido; Home inicia nova cadeia associada à sessão nova. |
| CHG09-CA-08 | Prefixo de proxy local, no-store/recursos inline/link docs relativo e oito viewports desktop com painel visível e sem excedentes externos. |

Matriz desktop: 1280×640, 1280×720, 1366×657, 1440×900, 1536×730, 1585×992, 1920×900 e 1920×1080 pixels CSS. Mobile em 390×844; o refluxo acessível e a rolagem vertical continuam permitidos abaixo dos limites desktop do CHG-07.

## Revisão visual e referências

Inspecionadas `artifacts/browser/chg09-menu-1280x640.png`, `chg09-menu-1536x730.png` e `chg09-prefix-desktop.png`: cinco opções com divisor e ícones restantes preservados, painel sem × e fluxo local mantido mesmo com resposta de ferramenta no Raio-X. As capturas pertencem à implementação atual e contêm somente dados fictícios.

As expectativas anteriores de ocultação, seis opções e projeção de histórico foram substituídas somente nos pontos superados por RF-40/41. Os testes de participantes, cadência120ms, cancelamento, resposta/poll tardios, teclado, modais e jornadas foram preservados. `tests/fixtures/assets-chg09.json` complementa os hashes históricos de HTML/CSS/JS; imagens, fonte, biblioteca, licenças e referências de OpenAPI/DDL continuam protegidas pelas verificações anteriores.

A suíte integral confirmou comparação completa de OpenAPI e DDL, integridade dos demais recursos, jornadas financeiras/consentimentos/Pix/Sicoob e classificação de auditoria preservadas. Sintaxe JavaScript, compilação Python e diff sem erros de whitespace conferidos. Constituição SHA-256: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. T-87…T-92 concluídas; nada foi staged.

## Uso e limites

Atualizar o simulador local com Ctrl+F5. Recursos são relidos ao servir GET `/`; não há nova dependência, migração de banco ou mudança no notebook. Nenhum commit/push foi solicitado nesta rodada.

A Constituição segue intacta. AGENTS.md, material-apoio e banco operacional continuam ignorados e fora dos arquivos rastreados. Colab/Drive reais não foram reexecutados; o teste de prefixo é local. As pendências históricas de evidências de áreas e retenção física de produção permanecem fora deste ajuste da interface.
