# CHG-03 — Redesign conforme novo-layout.png

Data: 24/12/2026 · Estado: **aprovado e implementado; 68 testes aprovados localmente; push para main confirmado em 24/12/2026**.

Aprovação registrada em 24/12/2026: “sim, aprovo”, em resposta à apresentação do CHG-03. Autoriza T-50…T-54. T-49 concluída antes de qualquer alteração da aplicação.

## 1. Objetivo e referência

Refazer a composição visual da página conforme pedido do usuário: “Refaça o design da pagina, seguindo fidedignamente […] material-apoio/novo-layout.png”. A imagem local foi inspecionada visualmente em sua resolução nativa de **1585×992**. Ela permanece privada e ignorada pelo Git; não será incorporada como fundo, copiada para assets públicos ou publicada em documentação.

A referência passa a orientar a composição externa: cabeçalho azul Banestes, três painéis independentes, tipografia arredondada de alto peso, ícones de contorno e linha do tempo vertical. Substitui, nesse âmbito, o quadro macOS, os três pontos e a seta curva do mockup anterior. As jornadas internas do smartphone e os comportamentos aprovados dos CHG-01/02 continuam obrigatórios. Nenhuma alteração da Constituição é proposta.

## 2. Requisitos e desenho verificável

**RF-31 — Identidade visual e composição conforme a nova referência.** Reproduzir hierarquia, proporções, espaçamentos, cores, bordas, ícones e organização da imagem, mantendo o simulador plenamente funcional. Rastreabilidade: RF-01/09/22/23/24/29/30; RNF-01/03/09/10/11/14; CA-31 e CHG03-CA-01…10.

| Região | Especificação visual e funcional |
| --- | --- |
| Cabeçalho | Faixa azul royal de aproximadamente 60px, logo branco Banestes à esquerda, divisor verde vertical, título branco em minúsculas “simulador de app e raio-x da api”, pill BCB e botão branco Ferramentas à direita. Detalhes geométricos verdes/ciano decorativos, sem interferir na leitura ou no clique. |
| Composição | Fundo branco/azulado muito claro; margens laterais próximas de 20px; início dos painéis a aproximadamente 78px do topo; espaçamento de 12px; três cards altos com cantos arredondados, bordas azul-lavanda claras e sombras discretas. Sem moldura macOS externa. |
| Proporções no alvo | Na imagem 1585×992: painel esquerdo aproximadamente 369px, central 789px, direito 365px; altura comum próxima de 866px. Coordenadas de referência: x≈20/400/1201. Alvo de comparação: até 8px de diferença nas bordas principais e 12px no telefone, no mesmo viewport e estado, ressalvadas diferenças documentadas de acessibilidade/conteúdo dinâmico. |
| Simulador | Ícone de telefone e título “simulador”; smartphone centralizado, aproximadamente 301×624px no alvo. Manter Android, login inicial, imagens autorizadas, três contas fictícias e jornadas existentes. Não redesenhar o conteúdo interno a partir de dados estáticos da imagem. |
| Ofertas | Ícone de alvo, título “Disparo de ofertas simuladas” e pill Res. 602/603. Botões brancos contornados de azul em duas linhas: Consignado / CLT / Pessoal e Veículos/Bens / Saque FGTS. Preservar os cinco gatilhos reais e seus bloqueios. |
| Raio-X | Ícone de sliders, título azul “raio-x da api” e badge de origem. Barra clara contornada com método azul, endpoint destacado e clicável, status com cor/ícone e duração; valores vêm da chamada selecionada. |
| JSON | Request e Response empilhados, cabeçalhos azulados claros, ícone de documento e corpo azul-marinho muito escuro. Sintaxe com chaves ciano, strings amarelo-lima e pontuação clara, respeitando contraste. Response conserva indicação de retenção. Manter botões compactos e acessíveis de ampliar nos cabeçalhos, mesmo ausentes da referência. |
| Stack e histórico | Divisores finos; ícone de camadas e título “rastro da stack”; três cards lado a lado para SQLite Auditoria 5a, Motor / Data Lake e APIs Externas, com estado real. Abaixo, ícone de relógio, “histórico da sessão”, contagem e correlação reais; expansão permanece funcional. |
| Fluxo | Ícone de sinal, título “fluxo em tempo real” e subtítulo “O caminho da sua ação, bloco a bloco.” Linha vertical com círculos conectados; checks verdes nas etapas concluídas, estados neutros nas não aplicáveis, alerta e bloqueio distinguíveis por texto/ícone além da cor. Cards claros com títulos azuis. Rodapé contextual azul-claro com ícone de informação. |
| Tipografia e ícones | Sans arredondada, títulos fortes e azuis, textos legíveis e JSON monoespaçado. Não atribuir nome de fonte não identificado na referência. Usar fonte local/embutida com licença compatível, se disponível, e fallback nativo; ícones SVG inline coerentes, sem novas dependências de CDN. |

O fluxo continua visível inicialmente. Interações locais mostram App bancário → Ação local → Interface atualizada e marcam API/fontes/dados/motor/auditoria como não aplicáveis. Requisições HTTP mostram suas etapas reais, fontes externas e árvore, conforme CHG-01. Ação local pode coexistir com a última chamada HTTP no Raio-X, mas o fluxo deve identificar claramente seu contexto; não fabricar request, duração, evidência ou correlação.

## 3. Critérios de aceite BDD

**CHG03-CA-01 — Cabeçalho.** Dado o viewport 1585×992; Quando abrir a página; Então exibir faixa azul, logo branco, divisor verde, título, pill, botão Ferramentas e decoração conforme referência, sem a antiga barra macOS e sem sobreposição de textos/controles.

**CHG03-CA-02 — Grade e smartphone.** Dada a página no login inicial, com fluxo visível; Quando comparar a renderização no viewport de referência; Então os três cards e o smartphone respeitam os alvos geométricos da seção 2, com registro visual das diferenças, bordas claras e hierarquia correspondente; login, status e navegação Android continuam utilizáveis.

**CHG03-CA-03 — Ofertas.** Dada uma conta fictícia com seus consentimentos e risco; Quando usar qualquer um dos cinco botões nas duas linhas previstas; Então executar a mesma modalidade e mostrar notificação ou negativa real no Raio-X, preservando a política e sem o redesign autorizar oferta indevida.

**CHG03-CA-04 — Raio-X e JSON.** Dada uma chamada real interna ou externa selecionada; Quando renderizar seus dados; Então mostrar origem, método, endpoint, status, duração e JSON integrais nos cards reorganizados, com a nova paleta, syntax highlighting seguro e retenção aplicável; permitir alcançar conteúdo extenso por rolagem sem reduzir fonte para forçar encaixe.

**CHG03-CA-05 — Stack e histórico.** Dadas chamadas de sucesso/erro e uma seleção histórica; Quando abrir o histórico e selecionar uma entrada; Então preservar payloads, contagem, correlação e estados reais dos três cards de stack, usando a nova apresentação sem confundir uma entrada antiga com a atual.

**CHG03-CA-06 — Linha do tempo.** Dadas uma interação local, uma consulta consolidada e uma decisão negada; Quando cada interação ocorrer; Então representar apenas suas etapas reais com linha/círculos/cards e rodapé contextual, distinguindo concluído, não aplicável, alerta e bloqueado por texto/ícone; ocultar manualmente continua válido até a próxima interação.

**CHG03-CA-07 — Documentação e ampliação.** Dado um endpoint selecionado e JSON longo; Quando abrir documentação ou Ampliar Request/Response; Então conservar os contratos do CHG-02, snapshot estável, acesso ao último campo, foco contido, Escape/Fechar e retorno ao acionador; a nova estilização não reexecuta operações nem cria auditoria financeira.

**CHG03-CA-08 — Responsividade e acessibilidade.** Dados os viewports 1920×1080, 1585×992, 1440×900, 1280×720 e 390×844; Quando navegar com mouse/teclado; Então não haver rolagem horizontal da página, controles inalcançáveis ou sobreposição da navegação do telefone; adaptar/empilhar painéis nas larguras menores, manter foco visível, contraste AA de texto, nomes acessíveis e alvos de toque do telefone ≥44px. Fidelity geométrica rígida aplica-se somente ao viewport de referência.

**CHG03-CA-09 — Colab e privacidade.** Dado o HTML servido sob prefixo de proxy; Quando carregar a página e interagir; Então CSS/JS/SVG/fontes/imagens necessários permanecem inline ou embutidos, fetch/documentação são relativos e Cache-Control é no-store; nenhuma requisição de rede busca a imagem privada de referência ou novas fontes/CDNs, e somente os cinco assets limpos autorizados são reutilizados.

**CHG03-CA-10 — Regressão e evidências.** Dado o redesign concluído após aprovação; Quando executar a suíte BDD e os testes visuais incrementais; Então todos os critérios anteriores e deste incremento passam, e as evidências distinguem testes locais de confirmação no Colab real. Não declarar aceite de áreas, produção ou fidelidade sem inspeção renderizada. Comparação da referência privada permanece local; screenshots públicos contêm apenas dados sintéticos gerados pelo sistema.

## 4. Impacto técnico e contratos

- Frontend: composição de `app/static/index.html`, estilos em `app/static/style.css` e adaptações estritamente necessárias em `app/static/app.js` para ícones/timeline e remoção segura do conector antigo. Preservar IDs/semântica usados pela lógica e ajustar testes quando a estrutura mudar.
- Modal documental e visualizador JSON mantêm funcionalidades aprovadas; compatibilizar suas cores e controles com o novo tema sem enfraquecer teclado ou snapshot.
- Backend, rotas `/api/v1/*` e `/external/*`, OpenAPI 3.0.3, envelopes, métodos/status e modelos públicos: **sem alteração contratual**. Nenhuma migração SQLite, mudança de seed, regra financeira, Medallion ou retenção.
- Colab: manter mecanismo inline e URLs relativas. Reiniciar servidor/atualizar checkout será necessário para visualizar a nova versão após sua implementação; notebook não passa a depender de assets da referência.
- Guardar decisões e diferenças visuais em evidência incremental; não editar Constituição, nem versionar `AGENTS.md` ou `material-apoio/`.

## 5. Tarefas e gate

| Tarefa | Resultado e dependência | Estado |
| --- | --- | --- |
| T-48 | Inspecionar referência; criar CHG-03 e sincronizar README/Spec/Plan/Contracts/Tasks. | [x] Documentação proposta |
| T-49 | Obter e registrar aprovação explícita do CHG-03 antes do código de aplicação. Depende de T-48. | [x] Aprovado em 24/12/2026 |
| T-50 | Implementar cabeçalho, grade, painel do telefone e ofertas conforme referência. Depende de T-49. | [x] Concluído |
| T-51 | Aplicar tema ao Raio-X, stack, histórico e timeline dinâmica; remover conector antigo com segurança. Depende de T-50. | [x] Concluído |
| T-52 | Integrar documentação/JSON ampliado, teclado, responsividade e assets inline. Depende de T-50/T-51. | [x] Concluído |
| T-53 | Executar BDD incremental, regressão e comparação renderizada nas cinco resoluções; corrigir diferenças. Depende de T-52. | [x] Concluído |
| T-54 | Registrar resultados reais e limites, revisar privacidade e publicar commits documentais/visuais/testes separados no remoto já autorizado. Depende de T-53. | [x] Concluído; push confirmado |

Commits previstos: `docs(sdd): especifique o redesign conforme a nova referencia`, `style(ui): reproduza o novo layout Banestes`, `test(sdd): valide o redesign e preserve as jornadas`. O gate de aprovação foi atendido pela mensagem explícita “sim, aprovo”; implementação autorizada.

## 6. Evidências da execução

Implementação e validação local concluídas em 24/12/2026 após aprovação. Resultado integral: 68 aprovados, zero falhas/pulos, cinco resoluções inspecionadas. [Relatório e limites](../../validation/chg03.md). Confirmação no Colab real permanece pendente; Constituição e contratos financeiros preservados.
