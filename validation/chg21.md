# CHG-21 — interface sem funções ilustrativas

Autorização explícita **“Sim”** registrada antes do código, incluindo BToken/Menu de acesso e o alcance da remoção de Notificações. RF-64 / CA-64; T-177…T-182 concluídas localmente. **85 testes distintos aprovados no consolidado**, incluindo cinco BDD novos; não é uma execução integral de toda a suíte.

## Resultado

Home sem Transferir, Pagar, Recarga de celular, Transações favoritas ou sino/contador de Notificações. Menu sem Conta Global Banestes, Pagamentos, Extratos, Cartões, Investimentos, Seguros e Praticidade e vantagens; permanecem as duas Novidades funcionais e Empréstimos com Todas as opções/sete modalidades. Login sem BToken/Menu de acesso, mantendo Entrar/Trocar, Alterar conta e Pix.

Removidos handler illustrative, tela/ação/título de Notificações, estado local notices e estilos exclusivos de favoritos. Ícones decorativos dos dois controles do rodapé do login ficam fora do nome acessível: os botões são anunciados como Alterar conta e Pix.

Pix e Menu circular compartilham uma faixa acima do Painel de Dívidas. Essa distribuição corrige a sobreposição do antigo botão flutuante no celular de menor altura. Nas áreas desktop de até 800px de altura, somente espaços verticais da Home foram reduzidos para manter o Painel acima da barra Android; fontes, ícones e controles ativos preservados. Não há placeholders dos controles retirados.

As ofertas continuam avaliadas pelo motor e persistidas no backend, com mensagem transitória para oferta autorizada. A UI não mantém caixa/contador nem consulta/marca notificações; os contratos GET/PATCH, registros e campos de resposta continuam disponíveis tecnicamente. Pix com saldo e crédito autorizado, dívidas, preferências, simulação/contratação/parcelas, Sicoob, Fluxo/Raio-X e Ferramentas permanecem.

## BDD e regressão

| Execução | Aprovados | Tempo |
| --- | --- | --- |
| Cinco BDD CHG-21, versão final | 5 | 29.55s |
| Regressão afetada | 80 | 186.67s |
| Rechecagens após redistribuir Menu/Pix | 15 | 46.27s |
| Verificações finais de assets/fontes | 3 | 5.74s |

As rechecagens são casos já presentes nos 80; contagem única total: **85**, sem falhas/erros/pulos nos relatórios finais. A regressão precedeu o último ajuste de espaços da Home; os cinco BDD, a rechecagem das jornadas afetadas e os checks finais cobrem os ajustes posteriores. Relatórios brutos: `artifacts/chg21-bdd.xml`, `chg21-regression.xml`, `chg21-recheck.xml`, `chg21-final.xml`. [Consolidado e medições](chg21-results.json).

CA64-01/02: ausência dos controles retirados, saldo/olho/Pix/Sair/Menu/Painel operantes, pesquisa, preferências, sete modalidades e acesso real à simulação após consentimento. CA64-03: troca de contas, Pix do login, Home/Voltar/alternância Sicoob sem chamadas de negócio ou nova evidência pela navegação local; polling técnico já em andamento é distinguido dessa navegação. CA64-04: oferta autorizada persistida e não lida com mensagem no celular, revogação seguida de 403 sem nova oferta permitida, Pix com saldo concluído e forma de crédito autorizado disponível, sem consultas de notificações pela UI. CA64-05: tipografia, espaço dos controles, ausência de sobreposição e responsividade.

Na preparação dos BDD, os seletores de Voltar foram delimitados entre retorno da tela e botão Android; a mensagem de oferta passou a ser aguardada após o retorno HTTP, pois sua atualização ocorre depois da leitura final do trace. As asserções de state.notices nos testes anteriores foram substituídas por verificações de ofertas persistidas, mantendo a validação regulatória.

A regressão contém 11 jornadas do smartphone, cinco verificações de redesign, três de contratos/DDL/assets, três de legibilidade/Fluxo, oito de histórico, oito de layout responsivo, dez BDD CHG-19, oito de isolamento do Fluxo, duas de proxy/cadeia HTTP, vinte aceitações HTTP e duas de governança. Inclui contratos de notificações preservados, ofertas, Pix, empréstimos e impacto Sicoob. Nenhum teste financeiro foi removido.

## Evidência visual

Login, Home e Menu verificados em **nove viewports**, totalizando **27 combinações de tela/viewport**: 1920×1080/950/900, 1366×740, 1280×720, 1024×768, 768×1024, 390×844 e 360×800. Sem rolagem horizontal; desktop ≥1366×740 sem rolagem externa vertical. Fallback permite rolagem vertical para acesso. Retângulos confirmam Pix e Menu separados e Painel acima dos controles Android.

Família, tamanho, peso, altura de linha e espaçamento de letras dos controles ativos comparados à referência independente `style-pre-chg19.css`, cujo hash corresponde ao CSS CHG-18. As verificações de tipografia anteriores também passaram. Medições: `artifacts/chg21-viewports.json`.

Capturas inspecionadas em `artifacts/browser/`: `chg21-home-1366x740.png`, `chg21-home-1920x950.png`, `chg21-menu-1920x950.png`, `chg21-menu-390x844.png` e `chg21-login-390x844.png`. Demais capturas login/Home/Menu estão no mesmo diretório. Nenhuma imagem privada foi copiada/incorporada.

## Integridade e limites

Baseline de 211 arquivos em `artifacts/chg21-before/manifest.json`, com JS/CSS anteriores preservados. Somente `app/static/js/app.js` e `app/static/css/style.css` mudaram na aplicação. Backend, HTML, schemas/DDL/seeds, imagens/fontes/vendor, ferramentas, dependências e notebook permanecem idênticos à baseline. OpenAPI3.0.3/43 paths e DDL integral revalidados, assim como inline/no-store sob proxy local. `assets-chg21.json` substitui apenas hashes JS/CSS; fixtures históricas preservadas. `node --check` aprovado.

Constituição intacta: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. AGENTS.md e material-apoio permanecem ignorados. Testes exclusivamente com SQLite temporário/dados fictícios. Sem migração, instalação, commit/push ou publicação nesta rodada. Google Colab real, zoom nativo e monitores físicos não foram testados.

Com o servidor local em execução, recarregue com **Ctrl+F5**. Não é necessário reinstalar dependências ou reiniciar o banco.
