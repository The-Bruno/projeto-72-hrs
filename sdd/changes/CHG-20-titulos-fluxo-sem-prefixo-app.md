# CHG-20 — Títulos do Fluxo sem o prefixo repetido App

Data: 26/12/2026 · Estado: **implementado e validado localmente**.

Aprovação explícita **“Aprovado.”** recebida antes do código; retomada solicitada por “Continue” após a interrupção.

Solicitação: omitir “App →” nas chamadas do Banestes, pois a origem é implícita; identificar “App Sicoob → …” nas chamadas iniciadas pelo segundo aplicativo.

## Objetivo e diagnóstico

Atualmente projectHTTPFlow monta todos os títulos como origem → destino. O identificador técnico `app` vira o rótulo “App”, inclusive na contratação externa do Sicoob. A mudança é de apresentação: simplificar títulos do Banestes e explicitar o segundo aplicativo, preservando a identificação de chamadas entre serviços.

## RF-63 / CA-63 — Origem implícita do Banestes e explícita do Sicoob

- Quando servico_origem for `app`, mostrar somente o destino nas chamadas do Banestes: **App → Consentimentos** passa a **Consentimentos**; **App → Entrada** passa a **Entrada**.
- Na chamada do aplicativo Sicoob ao endpoint `/external/banco-externo/v1/emprestimos/contratar`, usar **App Sicoob → Fontes Externas · Simuladas**, mantendo o nome de destino existente. A regra vale para sucesso, pendência e erro da mesma chamada.
- Chamadas entre serviços mantêm origem → destino, por exemplo **Entrada → Consentimentos** e **Empréstimos → Motor de Crédito**. O pedido não remove a informação de quem chamou quem nessas relações.
- Determinar o título a partir do evento capturado: origem e endpoint, desconsiderando query para identificar a operação Sicoob. Não usar a tela atualmente aberta para renomear eventos antigos ou respostas atrasadas.
- Abrir o aplicativo Sicoob por navegação local continua sem produzir card HTTP artificial. “App Sicoob → …” aparece quando houver uma chamada real iniciada por esse aplicativo.
- Aplicar o mesmo título ao texto visível e ao nome acessível do card. Preservar método, endpoint, status, duração, decisão financeira, pais/IDs, ordem e cadência de 120ms, inspeção sem replay, fontes e responsividade.

## BDD — Dado / Quando / Então

1. **CA63-01 — Banestes.** Dado uma chamada real com origem `app` no Banestes, quando o card for exibido, então mostrar somente seu destino, sem “App →”, mantendo os demais campos e a inspeção.
2. **CA63-02 — Serviços.** Dado uma chamada real entre serviços, quando exibida, então manter origem → destino e seus identificadores/pais reais.
3. **CA63-03 — Sicoob.** Dado a navegação para o Sicoob, quando apenas abrir sua tela, então não fabricar card; quando iniciar a contratação externa, então a chamada real mostrar “App Sicoob → Fontes Externas · Simuladas”, com status/duração reais e nome acessível correspondente.
4. **CA63-04 — Estabilidade.** Dado uma chamada Sicoob e a troca de tela para Banestes, quando a resposta atrasada ou a seleção de um card ocorrer, então o título continuar baseado no evento original, sem nova chamada de inspeção, alteração de fluxo ou uso da tela atual para inferir origem.

## Plano técnico e impacto

Centralizar a composição do título na apresentação JS a partir dos dados já disponíveis. Usar a operação Sicoob conhecida, evitando classificar toda API externa como chamada do App Sicoob. Preservar os identificadores técnicos de origem/destino no trace e no JSON; o rótulo visual não é alteração da arquitetura.

Revalidar as jornadas de login/consentimentos, chamadas entre serviços e contratação externa/retorno ao Banestes, além da identidade/foco dos cards existentes. Atualizar somente expectativas de título superadas e o manifesto incremental do JS; conservar fixtures anteriores. Não ampliar a suíte com testes que apenas repitam a implementação.

Sem mudança em REST/OpenAPI, envelope, tabelas/DDL, auditoria, regras financeiras, CSS, imagens, notebook, dependências ou Constituição. Sem dados pessoais e sem copiar material-apoio. Execução local, sem commit/push nesta rodada. Não alterar PDFs de cenários neste CHG.

## Tarefas

- [x] **T-171** — Inspecionar composição dos títulos e registrar CHG-20, sincronizando README/Spec/Plan/Contracts/Tasks antes do código.
- [x] **T-172** — Aprovação explícita “Aprovado.” registrada antes do código.
- [x] **T-173** — Simplificar os títulos do Banestes e distinguir App Sicoob pelo evento capturado, preservando chamadas entre serviços e acessibilidade.
- [x] **T-174** — Validar os quatro BDD nas jornadas reais e rechecagens afetadas, incluindo troca de tela e ausência de replay.
- [x] **T-175** — Registrar manifesto incremental JS e conferir que contratos, DDL, fontes, assets históricos e Constituição permanecem preservados.
- [x] **T-176** — Sincronizar resultados SDD e entregar a alteração local com evidências e limites.

Dependências: T-171 → T-172 → T-173 → T-174 → T-175 → T-176. Proposta e documentos-base preparados antes do código; implementação local concluída, com 24 testes distintos aprovados e ensaio complementar de resposta atrasada. [Evidências e limites](../../validation/chg20.md).
