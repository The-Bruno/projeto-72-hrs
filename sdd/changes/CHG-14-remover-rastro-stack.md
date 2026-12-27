# CHG-14 — Remover o Rastro da Stack do Raio-X

Data: 26/12/2026 · Estado: **aprovado, implementado e validado localmente**.

Após a proposta de retirar a seção redundante abaixo do Response e aproveitar o espaço para o JSON, o usuário autorizou expressamente: **“remova”**. Esta autorização se refere ao Rastro da Stack e aos seus três cards. A pergunta posterior sobre o resumo da interação no Fluxo não autoriza sua remoção neste CHG.

## Objetivo e requisitos

RF-54 / CA-54: remover o título Rastro da Stack e os cards SQLite Auditoria 5a, Motor / Data Lake e APIs Externas. O Response flexível ocupa o espaço liberado, preservando fontes, dimensões do smartphone e dos painéis, histórico, correlação, ampliação do JSON, documentação e Ferramentas.

Esta decisão substitui exclusivamente a apresentação dos três cards descrita no RF-22 e no layout original. Auditoria, motor, arquitetura de dados e chamadas externas continuam nos contratos e recursos existentes. A Constituição não é alterada.

## Aceite BDD

- **Dado** o simulador aberto, **quando** o Raio-X for exibido, **então** não existem o título, os três cards ou seus espaços reservados e o Response aproveita a área liberada.
- **Dado** uma chamada real ao Painel e uma simulação de empréstimo recusada, **quando** o Response for renderizado, **então** os JSONs completos e seus metadados continuam disponíveis, sem erros JavaScript por elementos removidos.
- **Dado** a inspeção de uma chamada, **quando** o apresentador ampliar o Response ou selecionar o histórico, **então** o conteúdo corresponde à chamada selecionada e o Fluxo permanece isolado dessas ações.
- **Dado** os tamanhos desktop e móvel já suportados e o HTML servido inline, **quando** a página for carregada, **então** os recursos continuam locais, as fontes mantêm suas medidas e a navegação permanece acessível.

## Impacto técnico, contratos e dados

Frontend: remover a seção em `app/templates/index.html`, as atualizações dos elementos `stack-audit`, `stack-data` e `stack-external` em `app/static/js/app.js` e apenas os seletores CSS exclusivos dessa seção. O flex existente do Response distribui a área disponível. `state.stack` é histórico de navegação do smartphone e permanece.

Não há alteração de endpoint, envelope, regra financeira, tabela, DDL, retenção ou notebook. O HTML inline/no-store existente incorpora automaticamente os assets atualizados. Atualizar somente a referência de teste que exigia o card retirado e os manifestos incrementais de assets.

## Tarefas e rastreabilidade

- [x] T-130 — Registrar escopo e aprovação “remova”; sincronizar os documentos-base antes do código. RF-54.
- [x] T-131 — Retirar HTML, atualizações JS e estilos exclusivos; aproveitar o espaço no Response. RF-54.
- [x] T-132 — Atualizar referências de aceitação e validar navegador, dimensões, histórico, JSON ampliado e recursos inline. CA-54.
- [x] T-133 — Registrar resultados e inspeção visual; preservar Constituição e entrega local.

Validação: 26 verificações aprovadas e captura inspecionada; Response ganhou125px no viewport1585×992 sem alterar fontes ou painéis. [Resultados e limites](../../validation/chg14.md). Nenhum commit ou push faz parte desta alteração.
