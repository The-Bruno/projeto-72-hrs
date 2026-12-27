# CHG-26 — Home 4×2, Menu FGTS e JSON adaptativo

Implementado após aprovação explícita “Aprovo” em 26/12/2026. A Home mostra Pix, seis modalidades sem FGTS e Preferências de Ofertas em duas linhas de quatro. O banner de dívidas fica separado. FAB azul ancorado na faixa inferior direita do smartphone, acima da barra Android, fora do conteúdo rolável. Menu somente com Saque FGTS; sete modalidades continuam no catálogo/contratos. Orientação pós-consentimento e campo `caminho_alteracao` usam Início → Preferências de Ofertas.

Request/Response dividem a altura útil igualmente quando extensos. Card curto usa a altura natural e libera a sobra ao outro; corpo ausente permanece oculto e vazio capturado ocupa uma linha. Resize/fontes/seleção/histórico atualizam a distribuição, preservando JSON e scroll. Inspeção não reexecuta operações nem troca o Fluxo.

## Validação

103 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os dez BDD novos; sem pendências de falha, erro ou pulo. [Consolidado por ID](chg26-results.json). A execução inicial selecionou 103 testes em 12 módulos, aprovou 101, com 1 falha(s)/1 erro(s), em 353.525s. Foram corrigidos um overflow transitório durante resize e o seletor de um teste antigo que esperava somente Pix. Rechecagem após os refinamentos de espaçamento/scroll: **45/45 aprovados** em 164.775s. [Execução inicial](chg26-initial-results.json) e [rechecagem final](chg26-recheck-results.json) preservadas separadamente; não foi repetida a descoberta histórica integral. Logs brutos: `artifacts/chg26-suite.log` e `artifacts/chg26-recheck.log`. O ensaio intermediário de 11 testes também ficou registrado em `chg26-final-ui-results.json` e encontrou o seletor antigo, antes do ajuste.

Windows local, Chromium/Playwright, Uvicorn/TCP e SQLite temporário. Comando dos BDD: `.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_chg26 -v`. A seleção da regressão está no campo `modulos` dos resultados. Jornadas bancárias, consentimentos, Pix/cartão/empréstimo, contratos, auditoria, arquitetura, JSON, histórico, recursos inline, fontes e conectores causais incluídos.

| BDD | Cobertura em `tests/test_chg26.py` |
| --- | --- |
| CA73-01 | Oito atalhos 4×2 nas três contas; banner de dívidas separado e funcional. |
| CA73-02 | Pix, preferências e seis produtos reutilizam jornadas/autorização de fontes; retorno à Home. |
| CA73-03 | Orientação na confirmação e resposta da API coerentes com o novo acesso. |
| CA74-01 | FAB estável na rolagem, dentro do smartphone, sem invadir a barra Android ou a área de conteúdo. |
| CA74-02 | Única opção FGTS; autorização/produto corretos; catálogo de sete modalidades preservado. |
| CA75-01 | Dois JSONs longos com alturas iguais, scroll independente e ampliação integral. |
| CA75-02 | Curto/longo, longo/curto e ambos curtos; sem reserva excessiva para conteúdo curto. |
| CA75-03 | Card único, ausência, GET sem Request, vazio de uma linha e limpeza da seleção. |
| CA75-04 | Seleção no histórico recalcula layout sem replay/alteração do Fluxo ou payload. |
| CA73/74/75-05 | Fontes comparadas a CSS independente, teclado, seis áreas de viewport e proxy inline/no-store. |

## Evidência visual e integridade

Capturas inspecionadas em `artifacts/browser/`: `chg26-home-1920x1080.png`, `chg26-menu-fgts.png`, `chg26-json-equal-1920.png` e `chg26-json-short-0.png`. Viewports de teste: 1920×1080, 1366×768, 1024×768, 768×1024, 390×844 e 390×550; ensaios complementares do FAB incluem 390×650. Fontes preservadas por comparação com `style-pre-chg26.css`. No viewport de referência os oito atalhos e banner ficam visíveis; alturas menores têm rolagem interna para manter a leitura. Menu/atalhos não são duplicados no menu Opções do apresentador.

[Integridade](chg26-integrity.json): baseline de 238 arquivos; 33 fixtures históricas preservadas, manifesto CHG-26 incremental e Constituição intacta. A única mudança Python é o texto de caminho_alteracao; banco, schemas/status/regras, imagens, fontes, dependências e notebook preservados. Arquivos privados e bancos locais permanecem ignorados.

[Servidor local](chg26-live.json): GET / em http://127.0.0.1:8000 com 200/no-store e HTML atualizado. Use Ctrl+F5; se o servidor estiver sem reload, reinicie-o para carregar a orientação Python atualizada.

## Limites

Entrega local, sem commit/push/publicação. Colab/Drive reais e monitores físicos não foram reexecutados; proxy prefixado validado localmente. Os testes de layout usam chamadas capturadas ou payloads sintéticos de inspeção; esses exemplos de teste não adicionam endpoints de negócio. Evidências humanas com as áreas seguem a governança já documentada.
