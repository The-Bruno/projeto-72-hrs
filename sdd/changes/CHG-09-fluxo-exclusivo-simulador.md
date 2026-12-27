# CHG-09 — Fluxo exclusivo do simulador e sempre visível

Data: 24/12/2026 · Estado: **implementado e validado localmente; sem commit/push**.

Aprovação registrada antes do código em 24/12/2026: o usuário respondeu **“aprovo”** à proposta CHG-09. T-88 concluída; executar T-89…T-92 localmente, sem commit/push.

## Objetivo e diagnóstico

Atender ao pedido: somente interações com o simulador devem mudar o Fluxo em tempo real; remover Mostrar/Ocultar Fluxograma de Ferramentas e o botão × do painel.

O listener global de cliques atual inicia uma cadeia local para botões, links e summaries fora do smartphone. Além disso, `api()` inicia uma cadeia HTTP para consultas das ferramentas; fechamento de inspeção por Escape e seleção de histórico também substituem o fluxo. Excluir somente a abertura do seletor, como na correção anterior, não isola essas outras entradas.

## Requisitos

**RF-40 — Fluxo acompanha exclusivamente a interação do simulador.** Iniciam ou substituem a interação representada: navegação, cliques, edição e envio de formulários dentro do smartphone Banestes/Sicoob, botões Android e os cinco disparadores de ofertas do painel Simulador. As chamadas reais e atualizações correlacionadas produzidas por essas ações continuam representadas com etapas efetivamente observadas e cadência de 120ms. A abertura inicial mantém seu contexto local, sem auditoria regulatória, conforme CHG-05.

Abrir/fechar Ferramentas, consultar Camada Semântica/Regras do Motor/Auditoria, paginar evidências, abrir OpenAPI, abrir/fechar documentação ou JSON ampliado, rolar/expandir o histórico e selecionar uma chamada passada **não iniciam, cancelam ou substituem** o contexto atual do Fluxo. Inspeção de histórico continua atualizando o Raio-X com o snapshot escolhido, sem reexecutar a operação ou projetá-la no Fluxo atual. Consultas de ferramentas preservam suas ações e apresentação no Raio-X; separar essa apresentação do rastreamento do simulador.

Uma cadeia já iniciada por uma ação válida pode continuar recebendo seus resultados e revelando cards enquanto o usuário inspeciona ferramentas. Isso é continuidade da mesma ação, não uma nova ação causada pela inspeção. Falhas HTTP, respostas tardias e polling das ferramentas não podem contaminar a correlação, etapas ou indicadores do Fluxo do simulador.

**RF-41 — Fluxo sempre disponível, sem controles de ocultação.** Remover de fato a opção Mostrar/Ocultar Fluxograma e o botão × do painel, seus handlers e estilos/ícones exclusivos que ficarem sem uso. O painel permanece visível na ordem Simulador → Fluxo → Raio-X, com refluxo acessível em telas pequenas. Ferramentas passa a conter cinco opções: Camada Semântica, Regras do Motor, Auditoria 5 Anos, OpenAPI /docs e, após o divisor, Resetar Demo. Preservar o visual CHG-08 das opções restantes e o encaixe desktop CHG-07.

**RNF-17 — Origem da apresentação explícita e isolada.** Distinguir no frontend ações do simulador de ações de inspeção, inclusive chamadas assíncronas. Não reutilizar a classificação de consulta técnica para suprimir auditoria de uma ferramenta: a política do servidor permanece vigente. Não criar flag HTTP de dispensa de evidência nem mudar contratos/DDL. Inspeção não limpa eventos, muda a geração da interação, altera a correlação ativa ou cria cards de domínio.

Resetar Demo mantém sua confirmação e semântica existentes. Apenas abrir/cancelar a confirmação preserva o Fluxo. **Ao confirmar o reset**, a sessão antiga é encerrada: cancelar callbacks da sessão antiga e limpar seu contexto visual, mostrando estado neutro de espera pela próxima interação no simulador. Não representar o clique de reset nem suas chamadas como jornada bancária. Essa limpeza de ciclo de vida evita manter evidências de uma conta/sessão anterior na nova demo; o painel continua visível.

CA-40 reúne os critérios de origem/isolamento; CA-41, remoção/visibilidade/layout. Este incremento substitui explicitamente os comportamentos anteriores de ocultação, reabertura e projeção de histórico do CHG-01/04/07/08. As funcionalidades bancárias e os demais critérios continuam vigentes. Constituição inalterada.

## BDD — Dado / Quando / Então

1. **CHG09-CA-01 — Inspeção local preserva o Fluxo.** Dado um fluxo do simulador concluído, quando abrir/fechar Ferramentas, expandir o histórico ou abrir/fechar JSON/documentação por clique/Escape, então os cards, contexto, correlação e geração do Fluxo permanecerão iguais, sem novas etapas locais.
2. **CHG09-CA-02 — Consultas e erros de ferramentas.** Dado um fluxo HTTP do simulador, quando consultar catálogo, regras, auditoria e próximas evidências, inclusive com falha ou resposta atrasada, então as ferramentas e o Raio-X manterão seus resultados previstos sem alterar o Fluxo; auditoria e classificação do servidor permanecerão iguais.
3. **CHG09-CA-03 — Interações válidas.** Dado o smartphone ou disparadores do Simulador, quando navegar, trocar conta/banco, preencher um campo, enviar formulário ou disparar oferta, então o Fluxo acompanhará a nova ação local/HTTP real com somente participantes e cadência de 120ms, respeitando movimento reduzido.
4. **CHG09-CA-04 — Concorrência e continuidade.** Dado uma ação do simulador em andamento e uma consulta de ferramenta, quando suas respostas/polls chegarem em ordens diferentes, então apenas resultados da interação válida atual poderão alterar o Fluxo; a inspeção não reiniciará a cadeia e a ação válida seguinte cancelará callbacks da anterior.
5. **CHG09-CA-05 — Histórico apenas no Raio-X.** Dado chamadas antigas no histórico e um fluxo atual, quando selecionar uma chamada anterior e inspecionar seu JSON/documentação, então o Raio-X mostrará o snapshot anterior, sem reexecutar a operação ou substituir o fluxo/correlação atuais do simulador.
6. **CHG09-CA-06 — Controles removidos e cinco opções.** Dado a página carregada, quando abrir Ferramentas e examinar o Fluxo por mouse/teclado, então não existirão a opção Mostrar/Ocultar nem o botão ×, o painel estará visível e as cinco opções restantes preservarão ordem, ícones, divisor e ações.
7. **CHG09-CA-07 — Reset e ciclo de vida.** Dado um fluxo atual, quando abrir e cancelar Resetar Demo, então o fluxo permanecerá igual; quando confirmar o reset, então a nova sessão mostrará estado neutro no painel visível, sem cards de ferramentas/reset ou callbacks da sessão anterior; a próxima ação no simulador iniciará a nova cadeia.
8. **CHG09-CA-08 — Compatibilidade e layout.** Dado o incremento aprovado, quando executar regressão, matriz desktop de oito viewports do CHG-07, mobile 390×844 e prefixo local de proxy, então preservar jornadas, contratos OpenAPI/DDL, política de auditoria, recursos inline/no-store, foco/JSON integral e página sem rolagem externa no desktop suportado.

## Plano e impactos

- Restringir captura de ações locais ao smartphone/disparadores; isolar submit/input e fechamento das inspeções. Remover entradas globais que inventam ações locais para Ferramentas/Raio-X/histórico.
- Separar a origem de apresentação na rotina de chamadas e nas consultas de ferramentas/paginação: retornar/exibir resultados sem usar `beginFlow`, alterar eventos do simulador ou iniciar polling para o Fluxo. Manter tratamento de erros, histórico HTTP e classificação de auditoria do servidor. Controlar respostas tardias de inspeção sem sobrescrever uma seleção mais recente do Raio-X.
- Selecionar histórico somente para inspeção do snapshot; manter o contexto vivo do Fluxo separado. Atualizações legítimas do simulador usam a correlação/geração atuais, nunca a chamada selecionada para leitura.
- Remover markup de menu/fechamento, bindings e ramificações de ocultação sem função remanescente; preservar layout de três painéis e estados neutros. Revisar seletores CSS para retirar espaço antes reservado ao ×.
- Atualizar os testes anteriores somente nos requisitos explicitamente superados: seis opções passam a cinco; ocultação deixa de existir; seleção do histórico e ferramentas deixam de projetar o Fluxo. Conservar testes de cancelamento, rastreabilidade, cadência, teclado, modal e negócio.
- Registrar hashes aprovados dos recursos JS/HTML/CSS afetados em referência incremental, preservando as referências históricas e a comparação dos demais recursos, OpenAPI e DDL. Executar os oito BDD e regressão integral, inspecionar capturas e registrar resultados reais.

**Contratos/banco:** nenhuma nova rota, schema, status, header, tabela ou migração; nenhuma mudança da política de auditoria. Alteração de apresentação/eventos da interface servida em GET `/`. O contrato do menu passa a cinco itens; Fluxo fica sempre presente. Nenhuma nova dependência ou alteração no notebook. Entrega local sem commit/push; dados privados e Constituição preservados.

## Tarefas

- [x] **T-87** — Diagnosticar origens dos eventos e sincronizar CHG-09/README/Spec/Plan/Contracts/Tasks. RF-40/41; RNF-17.
- [x] **T-88** — Aprovação explícita “aprovo” registrada em 24/12/2026 antes de alterar aplicação/testes. Depende de T-87.
- [x] **T-89** — Separar captura de ações e apresentação HTTP de simulador/inspeção, histórico e respostas tardias. Depende de T-88. RF-40; RNF-17; CHG09-CA-01…05.
- [x] **T-90** — Remover controles/ramificações de ocultação e adaptar menu/painel/reset neutro. Depende de T-88/T-89. RF-41; CHG09-CA-06/07.
- [x] **T-91** — Atualizar BDD/referências somente no escopo superado; verificar isolamento, concorrência, oito critérios e regressão. Depende de T-89/T-90. CA-40/41; CHG09-CA-01…08.
- [x] **T-92** — Inspecionar capturas, matriz desktop/mobile e prefixo local; registrar evidências, privacidade e limites sem commit/push. Depende de T-91. RNF-03/09/10/16/17.

Mapa: RF-40 → CA-40 / CHG09-CA-01…05/07 → T-89/T-91; RF-41 → CA-41 / CHG09-CA-06/08 → T-90/T-91/T-92; RNF-17 → CHG09-CA-02/04/05 → T-89/T-91. T-87/88 cobrem proposta e aprovação. Os 102 testes anteriores permanecem históricos; a versão CHG-09 tem **110 testes aprovados**, zero falhas/erros/pulos em 385,06s (JUnit). [Evidências reais e limites](../../validation/chg09.md). Constituição preservada; sem commit/push; Colab/Drive reais não repetidos.
