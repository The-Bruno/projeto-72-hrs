# Backlog executável e rastreabilidade

## CHG-04 — layout v2 e fluxo contextual aprovados em 24/12/2026

[CHG-04](changes/CHG-04-ordem-paineis-layout-v2.md), RF-32/33/34: Simulador → Fluxo central → Raio-X largo à direita; somente etapas participantes e revelação cancelável em cadeia de 120ms. Dez BDD. Aprovação explícita “aprovo” registrada; T-57…T-60 concluídas, 78 testes aprovados localmente; T-61 concluída; push em main confirmado em 24/12/2026. [Evidências](../validation/chg04.md).

- [x] T-55 — Inspecionar v2 e sincronizar CHG-04/README/Spec/Plan/Contracts/Tasks, incluindo complemento solicitado para fluxo contextual. Commit docs(sdd).
- [x] T-56 — Aprovação explícita do escopo completo em 24/12/2026: “aprovo”.
- [x] T-57 — Reordenar DOM/grade, redistribuir painéis ao ocultar fluxo e adaptar larguras menores. Depende de T-56. RF-32; CHG04-CA-01/02/03/05. Commit style(ui).
- [x] T-58 — Implementar projeção contextual de etapas comprovadas, cache/recusas, origem externa e histórico. Depende de T-56. RF-33; CHG04-CA-04/06/07/09. Commit feat(ui).
- [x] T-59 — Implementar cadeia de 120ms, cancelamento/identidade da interação, reconciliação de polling e movimento reduzido. Depende de T-58. RF-34; CHG04-CA-08/09/10. Commit feat(ui).
- [x] T-60 — Validar dez BDD, substituir expectativas geométricas/contagens superadas, verificar cadência com relógio controlado, regressão e cinco resoluções. Depende de T-57/T-58/T-59. RF-28/32/33/34; CHG04-CA-01…10. Commit test(sdd).
- [x] T-61 — Registrar evidências reais, revisar privacidade e publicar commits separados no remoto autorizado. Depende de T-60. RNF-01/03/12/13; CHG04-CA-06. Commit docs(demo).

Mapa: RF-32 → CA-32 / CHG04-CA-01…06 → T-57/T-60; RF-33 → CA-33 / CHG04-CA-07/09 → T-58/T-60; RF-34 → CA-34 / CHG04-CA-08/09/10 → T-59/T-60. T-55/56/61 cobrem documentação, gate e publicação. Constituição e contratos financeiros não mudam; os resultados anteriores permanecem históricos.

## CHG-03 — redesign aprovado em 24/12/2026

[Redesign conforme novo-layout.png](changes/CHG-03-redesign-novo-layout.md). A referência privada foi inspecionada em 1585×992. RF-31/CA-31 propõem cabeçalho azul, três painéis independentes e timeline vertical, preservando os incrementos anteriores. T-48…T-54 concluídas após aprovação explícita “sim, aprovo”; 68 testes aprovados e push para main confirmado em 24/12/2026. Relatório: [CHG-03](../validation/chg03.md).

| Tarefa | Ação e resultado verificável | Depende de | Rastreabilidade | Commit previsto |
| --- | --- | --- | --- | --- |
| T-48 | Criar CHG-03 e sincronizar README/Spec/Plan/Contracts/Tasks com referência, critérios e impactos. | Pedido de redesign | RF-31; CHG03-CA-01…10 | docs(sdd): especifique o redesign conforme a nova referencia |
| T-49 | Registrar aprovação explícita da proposta antes do código de aplicação. | T-48 | Gate SDD CHG-03 | docs(sdd): registre a aprovacao do redesign |
| T-50 | Reproduzir cabeçalho, grade de três cards, painel do smartphone e ofertas em duas linhas. | T-49 | RF-31/01/09; CHG03-CA-01…03 | style(ui): reproduza a composicao do novo layout |
| T-51 | Aplicar paleta/ícones ao Raio-X, stack e histórico; transformar fluxo em timeline e remover conector antigo com segurança. | T-50 | RF-31/22/23; CHG03-CA-04…06 | style(ui): alinhe raio x e timeline a nova referencia |
| T-52 | Integrar documentação e JSON ampliado; garantir cinco resoluções, teclado, contraste e assets inline. | T-50/T-51 | RF-29/30/31; RNF-03/09/10/14; CHG03-CA-07…09 | style(ui): adapte o redesign a modais e telas menores |
| T-53 | Verificar dez BDD, regressão integral e geometria; inspecionar renderizações e corrigir diferenças. | T-52 | RF-28/31; CHG03-CA-01…10 | test(sdd): valide o redesign e preserve as jornadas |
| T-54 | Documentar evidências reais/limites, revisar privacidade e publicar commits separados no remoto autorizado. | T-53 | RNF-01/12/13; CHG03-CA-09/10 | docs(demo): registre a validacao do redesign |

- [x] T-48 — Inspeção visual e proposta documental sincronizada.
- [x] T-49 — Aprovação explícita em 24/12/2026: “sim, aprovo”.
- [x] T-50 — Cabeçalho, composição e simulador.
- [x] T-51 — Raio-X, stack, histórico e timeline.
- [x] T-52 — Modais, responsividade e acessibilidade.
- [x] T-53 — BDD, regressão e comparação visual.
- [x] T-54 — Evidências, privacidade e push para main confirmado em 24/12/2026.

Mapa incremental: RF-31 → CA-31 / CHG03-CA-01…10 → T-50…T-53. RF-01/09 → T-50/T-53; RF-22/23 → T-51/T-53; RF-29/30 → T-52/T-53; RNF-01/03/09/10/11/14 → T-52…T-54. T-48/49/54 cobrem documentação, gate e entrega. A conclusão de incrementos anteriores não aprova nem valida o redesign.

## CHG-02 — incremento aprovado em 24/12/2026

[Documentação do endpoint e JSON ampliado](changes/CHG-02-documentacao-endpoint-json-ampliado.md). O usuário aprovou explicitamente RF-29/30 em 24/12/2026. T-41/42 concluídas; implementação autorizada. O escopo previamente aprovado conserva seu estado.

| Tarefa | Ação e resultado verificável | Depende de | Rastreabilidade | Commit previsto |
| --- | --- | --- | --- | --- |
| T-41 | Criar CHG-02 e sincronizar guia/Spec/Plan/Contracts/Tasks como proposta. | Pedido do usuário | RF-29/30; CHG02-CA-01…10 | docs(sdd): especifique documentacao contextual e json ampliado |
| T-42 | Registrar aprovação explícita deste incremento antes do código. | T-41 | Gate SDD CHG-02 | docs(sdd): registre a aprovacao do chg 02 |
| T-43 | Enriquecer OpenAPI por operação com contratos/regras reais, tags, operationId estável e x-demo; manter 3.0.3 válido. | T-42 | RF-29; CHG02-CA-01…04/10 | feat(api): documente regras e contratos das operacoes |
| T-44 | Implementar endpoint clicável e modal documental por método/template, snapshot histórico, referências locais, estados de falha e link relativo ao Swagger. | T-43 | RF-29; CHG02-CA-01…04/07…10 | feat(ui): abra a documentacao do endpoint selecionado |
| T-45 | Implementar Ampliar Request/Response com JSON integral, contexto congelado e modal quase em tela inteira, foco/fechamento e quebra visual de linhas. | T-42 | RF-30; CHG02-CA-05…10 | feat(ui): amplie request e response do raio x |
| T-46 | Verificar os dez BDD, OpenAPI, regressão, teclado, segurança e quatro resoluções; distinguir teste local de Colab real. | T-43/T-44/T-45 | RF-28/29/30; RNF-03/05/09/10/11/14 | test(sdd): valide documentacao contextual e json ampliado |
| T-47 | Registrar resultados reais, revisar privacidade e publicar commits SDD/implementação/testes separados no remoto autorizado. | T-46 | RF-29/30; RNF-01/12/13 | docs(demo): registre a validacao do chg 02 |

- [x] T-41 — Proposta e documentos-base sincronizados.
- [x] T-42 — Aprovação explícita do CHG-02 em 24/12/2026: “Sim, aprovo”.
- [x] T-43 — Metadados e contratos documentais no OpenAPI.
- [x] T-44 — Documentação contextual no endpoint.
- [x] T-45 — Request/Response ampliados.
- [x] T-46 — BDD, regressão e inspeção visual.
- [x] T-47 — Evidências e publicação separada em main; push confirmado em 24/12/2026. Confirmação do incremento no Colab real continua pendente no relatório.

Mapa incremental: RF-29 → CA-29 / CHG02-CA-01…04/08…10 → T-43/T-44/T-46; RF-30 → CA-30 / CHG02-CA-05…10 → T-45/T-46. T-41/42/47 cobrem documentação, gate e entrega de ambos. Os checkboxes anteriores não certificam este incremento.

## Incremento solicitado após a aprovação inicial

[CHG-01 — fluxo em todas as interações](changes/CHG-01-fluxo-em-todas-interacoes.md), **aprovado explicitamente pelo usuário em 24/12/2026**. T-36 [x] artefato e sincronização; T-37 [x] aprovação; T-38 [x] frontend; T-39 [x] BDD/inspeção; T-40 [x] evidências e commits separados. Rastreabilidade: RF-01/02/22/23/24 e RNF-09/10/11/14. A execução autorizada das tarefas T-01…T-35 continua independente.

Versão 1.0 · SDD aprovado explicitamente em 24/12/2026, conforme [aprovacao.md](aprovacao.md). Implementação integrada e ambiente completo instalados; resultados e limites em validation/README.md. Checkboxes indicam verificação concluída, não apenas código escrito.

## 1. Ordem e gates

G0: usuário revisa os seis artefatos e autoriza implementação. G1: base de dados/contratos/motor verificáveis. G2: jornadas, Raio-X e fluxograma integrados. G3: Colab/testes/inspeção visual aprovados. G4: evidências reais EV-01…EV-06 e aceite de negócio. G0 não significa G4; pendências de áreas não serão declaradas concluídas artificialmente.

| Tarefa | Ação e resultado verificável | Depende de | Rastreabilidade | Commit previsto |
| --- | --- | --- | --- | --- |
| T-01 | Revisar os seis artefatos, decisões de conciliação e limites da demo; registrar aprovação explícita e versão autorizada. | — | RF-01…RF-28; RNF-01…RNF-14 | docs(sdd): registre a aprovação da especificação |
| T-02 | Preparar Git local/remoto conforme contexto real; validar ignore de material-apoio/AGENTS/DBs; versionar somente documentação permitida em commit separado. | T-01 | RNF-01/12/13; CA-27 | docs(sdd): especifique o simulador regulatório |
| T-03 | Abrir mapa de decisões EV-01…EV-06 usando matriz e ata; ligar cada dúvida e requisito, mantendo pendentes até prova fornecida. Não enviar mensagens externas sem instrução. | T-01 | RF-27; RNF-13; CA-27 | docs(governanca): vincule requisitos às evidências |
| T-04 | Fixar ambiente Python/dependências compatíveis, estrutura futura e configuração sem segredos; comprovar JSON1/SQLite e estratégia OpenAPI 3.0.3. | T-01/T-02 | RF-25/26; RNF-02/05/12; CA-25/26 | chore(env): prepare o ambiente reproduzível |
| T-05 | Implementar migração do DDL completo, constraints, índices e triggers audit; conexões por operação e banco temporário de teste. | T-04 | RF-11/15/21; RNF-04/06/08; CA-11/15/21 | feat(db): crie o schema e a proteção de evidências |
| T-06 | Criar seeds sintéticos das três contas, seis competências, contratos sobrepostos, parcelas, sete produtos, regras e fit; comprovar totais iniciais. | T-05 | RF-02/11/13/15; RNF-01/06/12; CA-02/11/13/15 | feat(db): inicialize os cenários fictícios |
| T-07 | Implementar serviço de evidência, canonização/hash/calendário, falhas sem UUID inventado e retenção; teste de integridade/triggers e 29/02. | T-05 | RF-21; RNF-04/06; CA-21 | feat(audit): preserve evidências por cinco anos |
| T-08 | Definir DTOs/envelope/erros/correlação, sessão técnica, validação estrita e exportação OpenAPI 3.0.3 comprovada. | T-04/T-07 | RF-25; RNF-05/14; CA-25 | feat(api): padronize contratos e erros |
| T-09 | Implementar preferências sete+Pix, snapshots/versionamento/revogação, carência demo/referência e consentimento OF separado. | T-06/T-08 | RF-03/04/07/10; RNF-04/08; CA-03/04/07/08/10 | feat(api): controle consentimentos granulares |
| T-10 | Implementar mocks/adapters Core/OF/SCR com payloads reais da simulação, histórico e divergências de formato; validar consentimento e falhas de fonte. | T-06/T-08/T-09 | RF-10/11/25; RNF-06/11; CA-10/11/25 | feat(api): simule fontes de endividamento |
| T-11 | Implementar pipeline Bronze/Silver, chave canônica, precedência, atraso máximo, linhagem e falha de qualidade; impedir soma duplicada. | T-10 | RF-11; RNF-06/12; CA-11 | feat(data): normalize e deduplique dívidas |
| T-12 | Publicar Gold/catálogo/métricas e série histórica/projeção, revisão/invalidação; disponibilizar endpoint multi-consumidor e testar igualdade App/Risco/CRM. | T-11 | RF-12/13; RNF-06/11; CA-12/13 | feat(data): exponha a capacidade semântica |
| T-13 | Implementar motor de três nós, versões de regras/fit, distinção oferta ativa/crédito voluntário, fronteiras e dados insuficientes. | T-09/T-12 | RF-14/15; RNF-06/12; CA-14/15 | feat(engine): explique elegibilidade e vulnerabilidade |
| T-14 | Implementar Price/cronograma Decimal/pro-forma em todas as modalidades; Antes/Depois, máximo seguro e alerta Pedro; reconciliar custos/parcelas. | T-13 | RF-16/17; RNF-06; CA-16/17 | feat(engine): avalie a capacidade prospectiva |
| T-15 | Implementar simular/contratar/listar parcelas com lock, BEGIN IMMEDIATE, revalidação, ciência, validade 10min e idempotência; testar concorrência. | T-14/T-07 | RF-17/18; RNF-08; CA-17/18 | feat(credito): efetive contratos com revalidação |
| T-16 | Implementar ofertas/notificações para sete produtos com cinco gatilhos obrigatórios; 403 sem notificação e pro-forma quando houver proposta com valor. | T-13/T-14 | RF-09/14; RNF-11; CA-09/14 | feat(ofertas): respeite preferências e risco |
| T-17 | Implementar Pix fictício: consulta/identificação/confirmação/formas/efetivação; saldo ou crédito sob motor, carência e atomicidade; rejeitar tipos fora de escopo. | T-09/T-15 | RF-07/08; RNF-06/08; CA-07/08 | feat(pix): controle a jornada e o crédito autorizado |
| T-18 | Implementar contratação externa Sicoob com revisão e duplicata OF/SCR canônica; cenário 24.000/12/0%; comprovar mudança Mariana e revalidação de simulação anterior. | T-10/T-15 | RF-19/20; RNF-08/11; CA-19/20 | feat(external): reflita a dívida contratada no Sicoob |
| T-19 | Implementar trace por etapa/chamada, cursor de polling, histórico e estado de revisão; sem evidência por polling técnico e sem latência artificial. | T-08/T-10/T-13 | RF-22/23; RNF-07/11; CA-22/23 | feat(observability): exponha eventos correlacionados |
| T-20 | Preparar frontend/Chart.js local, copiar apenas cinco imagens autorizadas, injetar assets e recursos base64 no GET /, no-store e caminhos relativos. | T-04/T-08 | RF-26; RNF-01/03/14; CA-26 | feat(ui): sirva recursos compatíveis com o Colab |
| T-21 | Construir quadro fiel ao mockup, cabeçalho/pill/Ferramentas, grade, telefone Android e seta curva; ajustar tamanhos desktop/mobile e safe areas. | T-20 | RF-01/22/23/24; RNF-09/10; CA-01/22/23/24 | style(ui): reproduza a composição do mockup |
| T-22 | Implementar login inicial, seletor, desktop limpo, Home/Voltar/multitarefa, sessão por conta e tela Sicoob com função única. | T-21/T-18 | RF-01/02/19; RNF-01/09/10; CA-01/02/19 | feat(ui): implemente a navegação dos dois apps |
| T-23 | Construir Home, Menu, busca/acordeão e submenu; somente Home pós-login azul, todos demais topos brancos; atalhos fora do escopo com aviso ilustrativo. | T-22 | RF-05/06; RNF-09/10; CA-05/06 | feat(ui): reproduza a Home e o menu Banestes |
| T-24 | Integrar consentimentos/confirmacão/alteração/revogação e Pix; controles sem pré-seleção, identificação antes de pagamento e aviso de carência demo. | T-23/T-09/T-17 | RF-03/04/07/08/10; RNF-10; CA-03/04/07/08/10 | feat(ui): conecte preferências e jornada Pix |
| T-25 | Integrar Painel e gráficos Chart.js, lista e parcelas, simular/contratar/negativas; mostrar Antes/Depois, máximo seguro, alertas e atualização após Sicoob. | T-23/T-12/T-15/T-18 | RF-13/16/17/18/20; RNF-06/09/10; CA-13/16/17/18/20 | feat(ui): apresente dívidas e decisões de crédito |
| T-26 | Integrar gatilhos externos ao telefone/sino; Raio-X com JSON escapado/origens/status/ms/retenção, Rastro e histórico; selecionar chamadas individuais. | T-16/T-19/T-21 | RF-09/22; RNF-11/14; CA-09/22 | feat(ui): conecte ofertas e o Raio-X da API |
| T-27 | Integrar fluxograma autoaberto com eventos, fontes/Medallion/nós/pro-forma/auditoria; ocultar/exibir e estados não aplicáveis/falha. | T-19/T-26 | RF-23; RNF-09/10/11; CA-23 | feat(ui): acompanhe o fluxo em blocos |
| T-28 | Implementar seis ferramentas: catálogo, regras, auditoria paginada, toggle de fluxo, docs e reset com confirmação; reset preserva sessão histórica/evidências. | T-07/T-12/T-19/T-27 | RF-21/24/25; RNF-04/08; CA-21/24/25 | feat(demo): organize ferramentas e reinício seguro |
| T-29 | Criar notebook de quatro células + túnel/testes opcionais; instalação reproduzível, thread/saúde/abertura e reexecução sem duplicação. | T-04/T-20/T-28 | RF-26; RNF-02/03/12; CA-26 | feat(colab): execute o simulador no notebook |
| T-30 | Integrar backup consistente sqlite3.backup local→Drive, restauração, status e falhas; comprovar retenção após reinício sem copiar DB ativo incompleto. | T-07/T-29 | RF-21/26; RNF-02/04; CA-21/26 | feat(colab): preserve o banco no Drive |
| T-31 | Consolidar suíte tests/test_acceptance_sdd.py com mapeamento CA, parametrização 7×3, contratos e falhas; testar saldo/contratos imutáveis na recusa e hash. | T-09…T-19/T-24…T-28 | RF-28; RNF-04/05/06/08/12/14; CA-01…CA-28 | test(sdd): verifique os critérios de aceite |
| T-32 | Inspecionar renderização das jornadas em resoluções alvo; teclado/contraste/foco, JSON inerte e gráficos textuais; registrar diferenças do mockup e aprovar com UX. | T-24…T-28/T-31 | RF-01…RF-08/13/19/22/23; RNF-09/10/14; CA-01…CA-08/13/19/22/23 | test(ui): confira fidelidade e acessibilidade |
| T-33 | Executar Colab limpo no proxy, modo efêmero/Drive, medição p95 30 amostras, refresh Sicoob, OpenAPI/docs e testes opcionais; registrar commit e resultados reais. | T-29/T-30/T-31/T-32 | RF-20/25/26/28; RNF-02/03/07/12; CA-20/25/26/28 | test(colab): valide a demonstração completa |
| T-34 | Vincular provas reais e “De acordo” EV-01…EV-06, registrar limites aceitos de política/Pix/retencão; manter bloqueio de aceite final enquanto faltar evidência. | T-03/T-33 | RF-27; RNF-13; CA-27 | docs(governanca): registre as validações das áreas |
| T-35 | Preparar roteiro de apresentação e handoff dos contratos, resultados e limitações; conferir privacidade do conjunto versionável e separar commits SDD/implementação. | T-33/T-34 | RF-25/27/28; RNF-01/12/13; CA-25/27/28 | docs(demo): documente a apresentação e o handoff |

### Checkboxes de execução

- [x] T-01 — Aprovação explícita do pacote SDD.
- [x] T-02 — Git e commit documental privado seguro.
- [x] T-03 — Matriz de decisões/evidências preparada.
- [x] T-04 — Ambiente e versões fixados.
- [x] T-05 — DDL/migração/constraints.
- [x] T-06 — Seeds sintéticos e históricos.
- [x] T-07 — Evidências/retencão/hash.
- [x] T-08 — DTOs/envelope/OpenAPI.
- [x] T-09 — Consentimentos e revogação.
- [x] T-10 — Fontes e adapters.
- [x] T-11 — Bronze/Silver/dedupe.
- [x] T-12 — Gold/catálogo/reuso.
- [x] T-13 — Motor e fit.
- [x] T-14 — Cálculo/pro-forma.
- [x] T-15 — Crédito/parcelas/idempotência.
- [x] T-16 — Ofertas/notificações.
- [x] T-17 — Pix.
- [x] T-18 — Sicoob/reflexo externo.
- [x] T-19 — Trace e revisão.
- [x] T-20 — Assets/inline/proxy.
- [x] T-21 — Quadro/Android/seta.
- [x] T-22 — Login/desktop/multitarefa.
- [x] T-23 — Home/Menu/submenu.
- [x] T-24 — UI consentimentos/Pix.
- [x] T-25 — UI Painel/crédito/gráficos.
- [x] T-26 — UI ofertas/Raio-X/histórico.
- [x] T-27 — Fluxograma.
- [x] T-28 — Ferramentas/auditoria/reset.
- [x] T-29 — Notebook Colab.
- [x] T-30 — Drive/backup/restauração.
- [x] T-31 — Suíte BDD/contratos.
- [ ] T-32 — Inspeção técnica realizada; aceite UX/EV-06 pendente.
- [ ] T-33 — Colab efêmero/proxy/testes/tempos concluídos; Drive real pendente.
- [ ] T-34 — Validação com as seis áreas.
- [ ] T-35 — Roteiro/handoff/privacidade.

## 2. Matriz requisito → aceite → tarefas

| Requisito | BDD | Tarefas principais |
| --- | --- | --- |
| RF-01 | CA-01 | T-21/T-22/T-32 |
| RF-02 | CA-02 | T-06/T-22/T-31 |
| RF-03 | CA-03 | T-09/T-24/T-31 |
| RF-04 | CA-04 | T-09/T-24/T-31 |
| RF-05 | CA-05 | T-23/T-32 |
| RF-06 | CA-06 | T-23/T-32 |
| RF-07 | CA-07 | T-09/T-17/T-24/T-31 |
| RF-08 | CA-08 | T-17/T-24/T-31 |
| RF-09 | CA-09 | T-16/T-26/T-31 |
| RF-10 | CA-10 | T-09/T-10/T-24/T-31 |
| RF-11 | CA-11 | T-05/T-10/T-11/T-31 |
| RF-12 | CA-12 | T-12/T-31 |
| RF-13 | CA-13 | T-06/T-12/T-25/T-32 |
| RF-14 | CA-14 | T-13/T-16/T-31 |
| RF-15 | CA-15 | T-05/T-06/T-13/T-31 |
| RF-16 | CA-16 | T-14/T-25/T-31 |
| RF-17 | CA-17 | T-14/T-15/T-25/T-31 |
| RF-18 | CA-18 | T-15/T-25/T-31 |
| RF-19 | CA-19 | T-18/T-22/T-32 |
| RF-20 | CA-20 | T-18/T-25/T-33 |
| RF-21 | CA-21 | T-07/T-28/T-30/T-31 |
| RF-22 | CA-22 | T-19/T-21/T-26/T-32 |
| RF-23 | CA-23 | T-19/T-27/T-32 |
| RF-24 | CA-24 | T-21/T-28/T-31 |
| RF-25 | CA-25 | T-08/T-10/T-28/T-33/T-35 |
| RF-26 | CA-26 | T-04/T-20/T-29/T-30/T-33 |
| RF-27 | CA-27 | T-03/T-34/T-35 |
| RF-28 | CA-28 | T-31/T-33/T-35 |

| Qualidade | Tarefas / verificações |
| --- | --- |
| RNF-01 Privacidade | T-02/T-06/T-20/T-35; nenhum dado de captura real em artefatos. |
| RNF-02 Stack/Colab | T-04/T-29/T-30/T-33; runtime limpo. |
| RNF-03 Proxy/no-store | T-20/T-29/T-33; assets/docs/fetch sob prefixo real. |
| RNF-04 Retenção | T-05/T-07/T-28/T-30/T-31; trigger/reset/backup. |
| RNF-05 Contratos | T-08/T-31/T-33; OpenAPI 3.0.3 e envelopes de erro. |
| RNF-06 Precisão | T-06/T-11/T-12/T-14/T-17/T-31; centavos e fronteiras. |
| RNF-07 Tempo | T-19/T-33; p95 com 30 amostras e ambiente identificado. |
| RNF-08 Transações | T-05/T-09/T-15/T-17/T-18/T-28/T-31; concorrência/replay. |
| RNF-09 Fidelidade | T-21…T-28/T-32; quatro larguras e referência local. |
| RNF-10 Acessibilidade | T-21…T-27/T-32; foco, texto alternativo, contraste. |
| RNF-11 Trace | T-10/T-12/T-16/T-18/T-19/T-26/T-27; evidência real da simulação. |
| RNF-12 Reprodutibilidade | T-04/T-06/T-13/T-29/T-31/T-33/T-35; versões/fixtures. |
| RNF-13 Governança | T-03/T-34/T-35; não concluir sem provas reais. |
| RNF-14 Conteúdo seguro | T-08/T-20/T-26/T-31/T-32; escaping/validação. |

## 3. Estratégia BDD e evidências de qualidade

`tests/test_acceptance_sdd.py` terá nomes/prefixos que identifiquem CA-01…CA-28. API e domínio usam TestClient/ASGI e DB isolado; relógio de negócio injetável nos testes para simulação expirada, carência e 29/02. Frontend é exercitado por testes de navegação/renderização e critérios visuais associados, acionáveis pela suíte de aceitação ou seus auxiliares; não marcar CA de UI coberto apenas por teste de API. Não criar testes de aplicação nesta etapa SDD.

Parametrizações mínimas: sete produtos × três contas; opt-in true/false/ausente/revogado; ALTA/MODERADA/BAIXA; fit ALTO/MEDIO/SEM; pro-forma abaixo/exato/acima; residual 600/599,99; índice 30/30,01/35/>35; atraso30/31; renda inválida; OF/SCR falhando/conflitantes; repetição/concorrência e conta divergente. Para MODERADA usar fixtures calculadas, não mudar os três seeds da apresentação. Predicados de motor usam centavos e dados autorizados reais dos mocks.

Critério de saída G3: todos os CA passaram com resultados verificáveis, documentação e contratos sincronizados com implementação, sem falhas abertas de privacidade/cálculo/dedupe/consentimento/auditoria. Verificação visual confirma topos, ícones, proporções, barras transparentes, labels e setas, sem armazenar capturas pessoais. Critério de saída G4: seis EV reais e aceite; listas pendentes não contam como evidência.

## 4. Agenda das evidências de áreas

| EV | Responsável pela validação | Perguntas/decisões a registrar | Requisitos afetados |
| --- | --- | --- | --- |
| EV-01 | Jurídico/Compliance/Regulatório | Texto 602/603/OF, limiares apresentados como política demo, carência Pix abreviada, cinco anos/limites Colab e distinção oferta ativa/solicitação voluntária. | RF-03/04/07/08/10/14/15/21/27 |
| EV-02 | Risco/Política de Crédito | Fórmulas, 30/35/600/30d, MODERADA, fit, pro-forma, risco externo e cronogramas sintéticos. | RF-11…RF-20/27 |
| EV-03 | Produtos Pix/Empréstimos | Identificação antes de pagamento, carência, sete produtos, custos simulados/ciência, fluxo de parcelas. | RF-06/07/08/16/17/18/27 |
| EV-04 | CRM/Marketing | Opt-in por modalidade, gatilhos, notificações sem pré-aprovação e bloqueio ALTA. | RF-03/04/09/12/14/27 |
| EV-05 | TI/Arquitetura/Open Finance | Contratos/schemas/adapters, dedupe, Gold, trace, retenção/backup e integração entre squads. | RF-10…RF-26/27 |
| EV-06 | UX/Canais | Fidelidade, login inicial, seletor, desktop limpo, transparência de escolhas/alertas e acessibilidade. | RF-01…RF-10/13/16/17/19/22/23/24/27 |

Estado atual de todas: **Pendente**. Usuário/organização fornece contatos e provas; não inventar nomes, datas, conversas ou aprovações. Utilizar modelos existentes em Docs/Sheets se solicitado, preservando evidências pessoais em destino restrito.

## 5. Evolução e disciplina de commits

Primeiro commit documental separado, depois commits de schema/API/dados/motor/UI/Colab/testes conforme a tabela. Não incluir `material-apoio/`, AGENTS, DBs ou artefatos de referência pessoais, nem forçar arquivos ignorados. Antes de cada commit, revisar conjunto staged. Publicação em main autorizada pelo usuário; escrita Git e rede funcionam na execução elevada aprovada pelo aplicativo, conforme relatório de validação.

Mudança futura de função/escopo: criar CHG incremental com objetivo, requisitos, BDD, contratos/banco e tarefas, sincronizar Spec/Plan/Contracts/Tasks e obter aprovação explícita antes do código. Constituição não recebe regras operacionais do agente nem alterações sem solicitação/aprovação do usuário. Registro de aprovação ficará no guia/alteração, não como princípio de produto.

## 6. Situação da execução

Código de dados, APIs, motor, interface e Colab integrado. Dependências fixadas instaladas, Chart.js local e testes HTTP/Chromium executados. T-32 tem inspeção técnica local concluída e aceite UX/EV-06 pendente; T-33 tem Colab efêmero/proxy/54 testes/30 amostras concluídos e Drive real pendente; T-34 depende de evidências das áreas; T-35 tem roteiro e contratos preparados, com aceite final dependente desses gates. Resultados em [validation/README.md](../validation/README.md). A Constituição não foi alterada.
