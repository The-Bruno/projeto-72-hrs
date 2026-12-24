# CHG-01 — Fluxo em tempo real em todas as interações

Status: **Aprovado explicitamente pelo usuário em 24/12/2026 — “Aprovar e implementar”**.

## Objetivo

Atender ao pedido de manter a coluna “Fluxo em tempo real” à direita e mostrar o caminho de todas as interações do simulador, ampliando o comportamento aprovado que a abria automaticamente nas chamadas externas.

## Requisitos

- CHG01-RF-01: exibir a coluna desde o carregamento inicial do login e mantê-la em todas as telas Banestes, desktop, Sicoob e ferramentas; em telas estreitas, usar a disposição responsiva já existente.
- CHG01-RF-02: cada chamada interna ou externa atualiza os blocos com seu trace real, correlação e estados; preservar nós de governança, vulnerabilidade, fit, pro-forma e auditoria quando aplicáveis.
- CHG01-RF-03: navegação, seleção de conta, escolhas de formulário e controles locais mostram o caminho local (ação → atualização da interface). APIs, fontes, Medallion, motor e auditoria são identificados como “Não aplicável nesta interação local”; não fabricar endpoint, evidência, duração de servidor ou chamada externa.
- CHG01-RF-04: permitir ocultação manual para apresentação; a próxima interação do usuário reabre e atualiza o fluxo. Fechar o painel não deve reabri-lo no mesmo clique. Polling técnico não substitui a interação exibida.
- CHG01-RF-05: selecionar histórico mostra o fluxo e a correlação daquela chamada. Escolhas locais não contaminam o histórico HTTP nem persistem dados de formulário no banco.
- CHG01-RNF-01: preservar privacidade, JSON inerte, acessibilidade, proporções e ausência de transbordamento nas quatro resoluções já previstas.

## BDD

**CHG01-CA-01:** Dado o primeiro carregamento; Quando o login estiver visível; Então a coluna também estará visível, com estado inicial local e nenhum passo remoto inventado.

**CHG01-CA-02:** Dado o telefone; Quando navegar por Home/Voltar/multitarefa, seletor, Menu e formulários; Então o fluxo mostrará a interação local atual e marcará etapas remotas não aplicáveis; o Raio-X conservará a última chamada real.

**CHG01-CA-03:** Dado qualquer endpoint interno ou externo; Quando consultar, salvar, simular, contratar, negar, pagar Pix, disparar oferta ou usar uma ferramenta com API; Então o fluxo acompanhará a correlação real, inclusive decisões negadas e ações sem fonte externa.

**CHG01-CA-04:** Dado o painel ocultado manualmente; Quando ocorrer a próxima interação do usuário; Então o painel será reaberto com o fluxo correspondente, sem ser reaberto pelo próprio clique de fechamento ou pelo polling técnico.

**CHG01-CA-05:** Dado o histórico HTTP; Quando selecionar uma chamada anterior; Então os blocos corresponderão à chamada selecionada, com sua correlação, origem e passos reais.

**CHG01-CA-06:** Dadas as quatro resoluções alvo; Quando interagir com telefone, ferramentas e fluxo; Então manter leitura/rolagem e controles acessíveis, sem transbordamento horizontal ou erros JavaScript.

## Impactos

Frontend: estado de visibilidade, representação de fluxo local, eventos de navegação/formulário e seleção de histórico. Backend, endpoints, envelope público e DDL: **sem alteração**. Eventos locais ficam apenas em memória do navegador; não geram evidência regulatória. Constituição: **sem alteração**.

## Tarefas

- [x] T-36: documentar CHG-01 e sincronizar referências nos artefatos-base.
- [x] T-37: obter aprovação explícita deste incremento.
- [x] T-38: implementar visibilidade inicial, fluxo local e atualização em todas as ações.
- [x] T-39: testar os seis critérios, executar regressão BDD e inspeção renderizada.
- [x] T-40: registrar evidências e publicar em commits separados `docs(sdd)` / `feat(ui)` / `test(ui)`.

Rastreabilidade: RF-01/02/22/23/24; RNF-09/10/11/14; CA-01/02/22/23/24. O escopo anterior continua autorizado enquanto este incremento aguarda aceite.

Validação local: 54 testes aprovados, zero falhas e zero pulos; inclui seis CA incrementais e regressão das jornadas. Evidências em [validation/README.md](../../validation/README.md).

Validação no Google Colab: os mesmos 54 testes passaram em 77,74s; fluxo desde o login/navegação confirmado pelo proxy real. Trinta simulações pelo proxy tiveram p95 frontend 578ms/backend 27ms. Código e testes publicados em `main`. Relatório em [validation/colab.md](../../validation/colab.md).
