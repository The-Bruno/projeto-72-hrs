# CHG-21 — Remover funções ilustrativas da interface

Data: 26/12/2026 · Estado: **implementado e validado localmente**.

Aprovação explícita **“Sim”** recebida após apresentação do CHG-21, incluindo BToken/Menu de acesso e a retirada de Notificações da interface. Registrada antes do código.

Solicitação: remover Transferir, Pagar, Recarga de celular, Transações favoritas e Notificações; no menu, remover Conta Global Banestes de Novidades, Pagamentos, Extratos, Cartões, Investimentos, Seguros e Praticidade e vantagens.

## Objetivo e diagnóstico

Os atalhos Transferir/Pagar/Recarga e as categorias citadas usam o handler illustrative, que apenas informa “Função ilustrativa nesta demonstração”. Favoritos são uma lista sintética estática. O mesmo handler é usado por **BToken** e **Menu de acesso** no login: a proposta inclui esses dois controles para atender à remoção de todas as funções ilustrativas.

Notificações tem implementação real: o sino abre uma lista, consulta GET /api/v1/notificacoes/{conta_id} e marca ofertas lidas via PATCH. Portanto, retirar Notificações da interface não será descrito como excluir uma função sem integração. Esta proposta remove sino/tela/ação frontend, preservando os contratos e registros usados pelas ofertas regulatórias.

## RF-64 / CA-64 — Interface somente com jornadas demonstráveis

1. **Home:** remover os atalhos Transferir, Pagar e Recarga de celular, a seção inteira Transações favoritas e o botão/sino Notificações, incluindo contador de não lidas. Manter identidade/conta, topo azul, saldo/olho, Sair, Pix, Painel de Dívidas e FAB Menu.
2. **Novidades:** manter apenas Painel de Dívidas (Res. 601) e Preferências de Ofertas (602/603), com os selos Novo e os destinos funcionais. Excluir Conta Global Banestes.
3. **Categorias do menu:** excluir Pagamentos, Extratos, Cartões, Investimentos, Seguros e Praticidade e vantagens. Manter Empréstimos, Todas as opções e as sete modalidades, pesquisa e retorno.
4. **Login:** excluir Menu de acesso e BToken, pois são os demais controles ilustrativos identificados. Manter logo/fundo, Entrar/Trocar, Alterar conta e Pix; não substituir controles removidos por botões desabilitados ou novos placeholders.
5. **Limpeza:** remover handler illustrative, tela/ação notifications, título e estado local exclusivos da lista de notificações, fixtures de conteúdo favorito e estilos que ficarem sem uso. Remover referências de navegação aos destinos eliminados. Manter ícones/classes compartilhados com funções ativas.
6. **Ofertas:** manter os cinco disparadores do apresentador, consentimentos, elegibilidade/403, emissão dos eventos/registro de oferta, resposta JSON e mensagem transitória no celular para oferta autorizada. Deixar de manter no frontend uma caixa de notificações e contador. Contratos GET/PATCH de notificações e seus dados persistidos permanecem disponíveis no backend, sem remover campos de respostas ou histórico/auditoria. Não gerar novas chamadas para compensar a remoção da tela.
7. **Pix:** retirar a categoria ilustrativa Cartões/Pagamentos não elimina saldo ou cartão/limite no Pix quando autorizado. Preservar a jornada funcional das Resoluções 602/603 e as opções reais das telas de pagamento Pix.
8. **Layout e acessibilidade:** redistribuir somente os controles restantes, sem espaços reservados dos itens removidos. Manter fonte/tamanho/altura de linha, tema Banestes, smartphone e responsividade dos CHG-18/19; não aumentar conteúdo para preencher artificialmente o espaço livre. Pix continua com acesso claro; Empréstimos continua acessível. Teclado/leitores de tela não encontram ações retiradas.
9. **Fluxo/Raio-X:** preservar apresentação das chamadas HTTP reais, títulos CHG-20, cadência de 120ms, Request/Response condicionais, popups/histórico e isolamento de Ferramentas. Navegação local continua sem fabricar chamadas.

Supera a composição do login no plano visual e os trechos de RF-05/RF-06 que exigiam sino, quatro atalhos, favoritos e categorias ilustrativas. RF-02 e RF-03 (troca de contas e consentimentos) permanecem; a referência anterior a RF-03 como requisito de BToken foi corrigida. RF-09 mantém ofertas autorizadas e mensagem transitória; a caixa de notificações da interface deixa de ser uma jornada demonstrada.

## BDD — Dado / Quando / Então

1. **CA64-01 — Home limpa.** Dado login concluído, quando abrir a Home, então os três atalhos ilustrativos, favoritos e Notificações não aparecem visualmente nem como controles acessíveis; Pix, saldo/olho, Painel, Menu e Sair continuam operantes.
2. **CA64-02 — Menu funcional.** Dado o Menu aberto, quando navegar/pesquisar/expandir Empréstimos, então só permanecem as duas Novidades funcionais e Empréstimos com Todas as opções/sete modalidades; nenhuma categoria excluída permanece focável e as jornadas de preferências/dívidas/crédito continuam acessíveis.
3. **CA64-03 — Login e navegação.** Dado a abertura, quando usar teclado, Entrar/Trocar, Alterar conta, Pix, Home/Voltar e alternância Sicoob, então a navegação funciona sem BToken/Menu de acesso, destinos órfãos ou erro JS; abrir apenas uma tela não fabrica HTTP.
4. **CA64-04 — Ofertas e Pix preservados.** Dado consentimento permitido ou recusado, quando disparar uma oferta e executar Pix, então as regras e respostas reais continuam, oferta permitida mostra mensagem transitória e negada mantém 403; nenhum sino/lista reaparece e a UI não consulta/marca notificações como efeito da remoção. Persistência, contratos e auditoria são preservados.
5. **CA64-05 — Legibilidade e regressão.** Dado desktop 1920×1080, áreas úteis 1920×950/900 e 1366×740, mais tablet/celular, quando renderizar login/Home/Menu e operar funções restantes, então não há redução de fontes, espaço reservado ou controles sobrepostos; desktop mantém encaixe, telas menores acesso responsivo, recursos inline/no-store e Fluxo/JSON/histórico íntegros.

## Plano técnico e impacto

Após aprovação, preservar baseline local de JS/CSS e contratos/DDL. Ajustar screens.login/home/menu e retirar screens.notifications, ação, estado e títulos exclusivos; eliminar handler illustrative após confirmar ausência de consumidores. Remover estilos de favoritos e ajustar a distribuição de atalhos/rodapé do login sem mudar fontes. Não excluir genericamente ícones/estilos de cartões/contratos que são compartilhados por empréstimos/Pix.

Atualizar somente expectativas superadas e manifestos incrementais dos assets realmente alterados, conservando referências históricas. Validar os cinco BDD nas jornadas existentes, com ofertas autorizadas/vedadas e Pix, além de capturas e encaixe dos controles restantes. Não substituir teste de regra financeira por mera busca textual de rótulos ausentes.

Sem nova rota, remoção de endpoint, mudança de envelope/status, DDL/migração, retenção/auditoria ou decisão financeira. APIs de notificações permanecem acessíveis para consumo técnico, sem sino/tela no app. Sem nova dependência, imagem de apoio, notebook/PDF ou Constituição. Dados exclusivamente fictícios. Execução local, sem commit/push nesta rodada.

## Tarefas e rastreabilidade

- [x] **T-177** — Inventariar controles ilustrativos/Notificações e registrar CHG-21 com README/Spec/Plan/Contracts/Tasks antes do código.
- [x] **T-178** — Aprovação explícita “Sim” registrada antes do código, incluindo BToken/Menu de acesso e delimitação de Notificações.
- [x] **T-179** — Remover controles/telas/ações/estado sem uso e ajustar espaços de Home/Menu/login preservando funções ativas e fontes.
- [x] **T-180** — Validar cinco BDD, jornadas financeiras/ofertas/Pix, ausência de navegação órfã, Fluxo e responsividade; inspecionar capturas.
- [x] **T-181** — Registrar manifestos incrementais e comparar contratos/DDL/assets históricos/Constituição com a baseline.
- [x] **T-182** — Sincronizar SDD, evidências e limites e entregar alteração local.

Dependências: T-177 → T-178 → T-179 → T-180 → T-181 → T-182. Proposta e documentos-base preparados antes do código; implementação local concluída com 85 testes distintos aprovados, incluindo cinco BDD. [Evidências e limites](../../validation/chg21.md).
