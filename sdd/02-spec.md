# Especificação funcional e critérios de aceite

Incremento **proposto, aguardando aprovação explícita**: [CHG-04 — composição v2 e fluxo contextual](changes/CHG-04-ordem-paineis-layout-v2.md). RF-32/33/34 propõem Simulador → Fluxo → Raio-X conforme `novo-layout-v2.png`, somente cards participantes e efeito em cadeia de 120ms, cancelável na próxima interação. Substitui ordem e placeholders do CHG-03 após aprovação; não altera aplicação nesta etapa.

Incremento **aprovado explicitamente em 24/12/2026 (“sim, aprovo”)**: [CHG-03 — redesign conforme nova referência](changes/CHG-03-redesign-novo-layout.md). RF-31/CA-31 propõem substituir a composição externa pelo layout de `material-apoio/novo-layout.png` (1585×992), preservando jornadas e CHG-01/02. Implementação deste incremento autorizada.

Incremento **aprovado explicitamente em 24/12/2026**: [CHG-02 — documentação do endpoint e JSON ampliado](changes/CHG-02-documentacao-endpoint-json-ampliado.md). O usuário autorizou RF-29/30 e CA-29/30 abaixo, que complementam a versão 1.0 e o CHG-01.

Incremento aprovado em 24/12/2026: [CHG-01 — fluxo em todas as interações](changes/CHG-01-fluxo-em-todas-interacoes.md). Amplia RF-23/CA-23 para visibilidade inicial e interações locais/internas/externas; seis critérios adicionais no CHG. **Aprovado pelo usuário**; estes critérios complementam o escopo 1.0 abaixo.

Versão 1.0 · Aprovado para implementação em 24/12/2026 · Dependências: [Constituição](01-constitution.md), [Plano](03-plan.md), [Contratos](04-contracts.md).

## 1. Escopo e atores

Cliente PF fictício usa Banestes e Sicoob no mesmo smartphone. Apresentador dispara ofertas e consulta ferramentas. Squads App PF, Risco, CRM, Dados, Pix, Open Finance e Auditoria consomem contratos. As seis áreas EV-01…EV-06 validam decisões; não há conversas comprovadas nos arquivos existentes.

Inclui jornadas demonstrativas completas, motor calculado, dados Medallion, auditoria, Raio-X/fluxograma e notebook Colab. Não inclui acesso real a bancos/BCB, autenticação bancária real, transferência financeira real, onboarding de clientes reais ou renegociação/portabilidade efetiva. Atalhos fora das jornadas especificadas exibem aviso “Função ilustrativa”, sem chamadas bancárias inventadas. Sicoob é integração local simulada, sem representar suas políticas reais.

## 2. Dados iniciais determinísticos

Valores abaixo são novos dados sintéticos. Cada reset cria uma sessão isolada com o mesmo conjunto inicial. Saldo não se confunde com reserva; renda positiva é mensal e informada pelo seed. Perfil é rótulo de cenário, nunca decisão automática.

| Conta / perfil | Renda | Saldo | Reserva | Dívida Core / externa | Parcela Core / externa | Índice / atraso SCR | Flag inicial |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| ACC-01 Carlos Devedor / DEVEDOR | R$4.000 | R$850 | R$100 | R$18.000 / R$30.000 | R$800 / R$1.000 | 45% / 45 dias | ALTA |
| ACC-02 Mariana Bom Pagador / BOM_PAGADOR | R$6.000 | R$3.200 | R$8.000 | R$6.000 / R$3.000 | R$400 / R$200 | 10% / 0 dias | BAIXA |
| ACC-03 Pedro Poupador / POUPADOR | R$8.000 | R$5.500 | R$80.000 | R$4.000 / R$2.000 | R$200 / R$120 | 4% / 0 dias | BAIXA |

Agência fictícia `900`, contas sintéticas `900001-0`, `900002-0`, `900003-0`; máscaras no login, sem CPF real. Instituição externa inicial é Sicoob simulado. Cada contrato externo inicial aparece nas duas fontes Open Finance/SCR com a mesma identidade canônica: não duplicar os totais da tabela. SCR de Carlos informa 45 dias mesmo quando o valor preferido vem do Open Finance.

Consentimentos iniciais ausentes; sete preferências e Pix desmarcados. Consulta externa requer aceite. Destinatários Pix são `destino.demo@example.invalid` (Loja Horizonte Demo) e `amigo.demo@example.invalid` (Alex Exemplo), com documentos sintéticos mascarados. Chaves desconhecidas não são resolvidas em serviços reais.

## 3. Requisitos funcionais

| ID | Comportamento obrigatório | Aceite |
| --- | --- | --- |
| RF-01 | Iniciar no login Banestes; Voltar no login e Home abrem desktop; multitarefa alterna Banestes/Sicoob e preserva conta. | CA-01 |
| RF-02 | Entrar/Trocar com mesma formatação; Alterar conta e Trocar selecionam as três contas dentro do Banestes; sessão de demo não é autenticação bancária. | CA-02 |
| RF-03 | Primeira entrada de cada conta exige uma tela única opcional de preferências: sete modalidades e checkbox Pix específico, sem pré-seleção; aceitar nenhuma permite continuar. | CA-03 |
| RF-04 | Salvar/alterar/revogar preferências com versão e auditoria; confirmação ensina Menu → Novidades → Preferências de Ofertas; não repetir onboarding já respondido. | CA-04 |
| RF-05 | Home fiel: topo azul, avatar, dados fictícios, sino, sair, saldo com olho, quatro atalhos circulares, destaque Painel, favoritos sintéticos e FAB Menu. | CA-05 |
| RF-06 | Menu pesquisável com Novidades/Novo e seções; Empréstimos expande Todas as opções e as sete modalidades com nomes completos. | CA-06 |
| RF-07 | Pix resolve somente chave fictícia, mostra recebedor e exige confirmação antes das formas de pagamento; saldo sempre listado, crédito só com autorização Pix e elegibilidade. | CA-07 |
| RF-08 | Pix simulado permite confirmação com saldo ou crédito elegível, gera registro sem dinheiro real; recusa destinatário não confirmado, saldo insuficiente e crédito sem autorização; não oferece crédito em Agendado/Saque/Troco. | CA-08 |
| RF-09 | Gatilhos do apresentador para Consignado, CLT, Pessoal, Veículos/Bens e Saque FGTS; API suporta as sete modalidades; autorizado cria notificação, vedado retorna 403 e não notifica. | CA-09 |
| RF-10 | Painel pede consentimento Open Finance antes de integrar; explicar também consulta SCR simulada, escopo, fontes e revogação; recusa/revogação impede novas consultas externas. | CA-10 |
| RF-11 | Pipeline dedicado ingere três fontes em Bronze, normaliza/deduplica Silver e publica Gold com linhagem, qualidade, versão e timestamps. | CA-11 |
| RF-12 | Capacidade multi-consumidor e catálogo semântico expõem as seis métricas canônicas com mesma fórmula, unidade e resultado para App/Risco/CRM na mesma versão. | CA-12 |
| RF-13 | Painel mostra KPIs, evolução mensal histórica, projeção distinguível, gráfico por instituição e contratos/parcelas consolidados; atualização sem dupla contagem. | CA-13 |
| RF-14 | Motor de três nós ordenados: governança/opt-in, vulnerabilidade, fit PF; todas as modalidades passam pelo motor; árvore mostra PASSOU/ALERTA/BLOQUEADO/NAO_AVALIADO. | CA-14 |
| RF-15 | Parametrizar/ versionar em SQLite limites 30%, 35%, R$600 e atraso >30d, política de produtos e matriz de fit; GET regras expõe valores/origens da política. | CA-15 |
| RF-16 | Simulação usa parcelas consolidadas + nova parcela; acima de 35% ou residual <R$600 nega com 422; retorna Antes/Depois, parcela máxima segura e árvore também na recusa. | CA-16 |
| RF-17 | Simular → Contratar → Visualizar parcelas para sete produtos; mostrar valor, taxa, custo total, parcela e impacto; MEDIO_FIT exige ciência; SEM_FIT bloqueia. | CA-17 |
| RF-18 | Contratação revalida dados, consentimento necessário e regras; impede simulação expirada, conta divergente e duplicação; parcela futura não pode ignorar dívida recém-chegada. | CA-18 |
| RF-19 | Sicoob com paleta própria e função única de contratar dívida externa; endpoint externo e destaque de simulação; atualizar fonte Open Finance/SCR em transação. | CA-19 |
| RF-20 | Retorno ao Banestes atualiza dados e motor; dívida Sicoob eleva Mariana acima de 35% e impede crédito novo mesmo com simulação anterior aprovada. | CA-20 |
| RF-21 | Toda ação regulatória, inclusive negada e consulta externa, grava evidência append-only UUID/correlação/UTC/+5 anos/SHA-256; endpoint permite inspeção paginada. | CA-21 |
| RF-22 | Raio-X mostra origem interna/externa, método/URL/status/ms, request e response reais, JSON colorido seguro, auditoria e histórico recolhível; três cards Rastro da Stack. | CA-22 |
| RF-23 | Conforme CHG-01 aprovado: coluna visível desde o login, mostrando todas as interações locais/internas/externas. Navegação local é identificada sem fabricar HTTP; chamadas reais acompanham App → API → fontes → Bronze/Silver/Gold → nós → auditoria. Ocultação manual dura até a próxima interação. | CA-23; CHG01-CA-01…06 |
| RF-24 | Ferramentas abre catálogo semântico, regras, auditoria, fluxograma e OpenAPI; Reset cria sessão com seeds e preserva evidências anteriores. | CA-24 |
| RF-25 | Contratos internos/externos tipados, envelope uniforme de sucesso/erro, correlação propagada, adapters e OpenAPI 3.0 válidos e revisáveis entre squads. | CA-25 |
| RF-26 | Notebook Colab enxuto executa instalação, SQLite/Drive, servidor thread 8000 e abertura; opcionais túnel e testes; página inline e fetch relativo. | CA-26 |
| RF-27 | Governança liga cada decisão a EV-01…EV-06; estado pendente permanece visível na documentação até prova real e “De acordo”. | CA-27 |
| RF-28 | Cada critério e ramo de política tem teste BDD rastreável; fluxos e identidade visual têm verificação renderizada adicional. | CA-28 |
| RF-29 (CHG-02 aprovado) | Endpoint do Raio-X clicável abre documentação contextual por método/template: finalidade, parâmetros, schemas, respostas e regras; distinguir política demo de decisão real e oferecer atalho para operação no OpenAPI, sem reexecutar ações. | CA-29; CHG02-CA-01…04/08…10 |
| RF-30 (CHG-02 aprovado) | Botões Ampliar Request/Response abrem modal quase em tela inteira com JSON integral e snapshot da chamada atual ou histórica, leitura acessível e quebra visual de linhas; rolagem vertical apenas quando o conteúdo exceder a área útil. | CA-30; CHG02-CA-05…10 |
| RF-31 (CHG-03 aprovado) | Reproduzir cabeçalho azul Banestes, três painéis independentes, proporções, hierarquia, tipografia, paleta, ícones e timeline vertical da nova referência local; preservar ações, dados reais da simulação, documentação e JSON ampliado, com adaptação responsiva e assets inline. | CA-31; CHG03-CA-01…10 |

### RF-32 — Composição v2 (CHG-04 proposto)

Ordenar a composição e a leitura estrutural como Simulador → Fluxo → Raio-X, mantendo o Raio-X mais largo, conforme medidas e seis critérios CHG04-CA-01…06. Preservar funções e identidade do CHG-03, redistribuição ao ocultar fluxo, responsividade, acessibilidade e execução Colab. Aceite: CA-32.

**RF-33 — Fluxo contextual (CHG-04 proposto).** Mostrar apenas etapas participantes da ação atual, comprovadas por interação local ou eventos/resultados da correlação. Excluir etapas não aplicáveis/não avaliadas e cancelar contexto antigo na nova ação; cache não inventa pipeline executado. Aceite: CA-33; CHG04-CA-07/09.

**RF-34 — Cadeia visual (CHG-04 proposto).** Primeiro card imediato; próximos com intervalo de 120ms, sem atrasar API ou negócio. Cancelar entradas antigas, reconciliar polling sem duplicar/reiniciar e respeitar movimento reduzido/foco. Aceite: CA-34; CHG04-CA-08/09/10.

## 4. Modalidades, elegibilidade e decisão

Enums: `CONSIGNADO`, `EMPRESTIMO_CLT`, `CREDITO_PESSOAL`, `ANTECIPACAO_CREDITO`, `CREDITO_IMOBILIARIO`, `FINANCIAMENTO_VEICULOS_BENS`, `SAQUE_FGTS`. Enum `canal`: `OFERTA_ATIVA`, `SOLICITACAO_CLIENTE`, `PIX`. Todos os contratos da demo representam PF e finalidade `DINHEIRO_NOVO`; renegociação é orientação educativa, não operação disponível.

Nó 1: oferta ativa exige opt-in da modalidade; Pix exige opt-in Pix e modalidade de crédito aplicável. Crédito iniciado voluntariamente pelo cliente não exige consentimento de publicidade, mas exige consentimento para consolidar as fontes externas usadas pelo motor. Esta distinção evita transformar opt-out em impedimento comercial indevido. Sem dados externos autorizados, o app orienta consentir e a concessão completa fica indisponível nesta demo.

Nó 2: comparar valores exatos sem arredondamento de exibição. BAIXA se índice ≤30%, renda livre ≥600 e atraso ≤30d; MODERADA se >30% e ≤35%, mantendo os outros critérios; ALTA se >35% **ou** renda livre <600 **ou** atraso >30d. O intervalo aberto em 30% cobre 30,01%, sem lacuna entre 30 e 30,1. Renda ausente/nula/≤0 ou fonte indisponível gera DADOS_INSUFICIENTES e não aprova. MODERADA permite somente Consignado e Saque FGTS com elegibilidade sintética válida; os demais retornam 403. ALTA bloqueia dinheiro novo para todos os sete produtos (403).

Nó 3: matriz de fit versionada por perfil/produto e elegibilidade. Como proposta inicial, todos os produtos elegíveis têm ALTO_FIT, exceto Pedro em Crédito Pessoal: MEDIO_FIT e alerta para comparar custo com sua reserva, sem movimentá-la automaticamente. Inexistência de vínculo/garantia sintética exigida gera SEM_FIT (403). MEDIO_FIT admite simulação segura e só contrata com ciência do alerta. Seeds tornam as sete modalidades elegíveis para isolar as demonstrações; fixtures negativas exercitam SEM_FIT.

Após os três nós, avaliar pro-forma para todo produto elegível, incluindo baixo custo/garantia. Nova parcela superior à capacidade segura gera 422, mesmo para BAIXA/MODERADA e MEDIO_FIT. Ordem de precedência: validação 422 → governança 403 → dados externos 503/403 → vulnerabilidade 403 → fit 403 → prospectiva 422 → aprovado/alerta 200. Registrar nós não percorridos como NAO_AVALIADO, nunca como PASSOU. Negativa prospectiva tem etapa própria `PRO_FORMA`, preservando os três nós originais.

`parcela_maxima_segura = max(0, min(0,35 × renda − parcelas_atuais, renda − parcelas_atuais − 600))`, com truncamento para centavos. Renda livre = renda − parcelas; reserva não substitui renda. O plano define cálculo de parcelas, arredondamento, chave canônica e versões. Nenhum endpoint aceita taxa ou nova parcela arbitrária como decisão do Banestes.

## 5. Pix e limites da demonstração

Consentimento Pix tem `habilitado_em` e `eficaz_em`. A referência de carência é 24h; a proposta de apresentação usa `modo=DEMONSTRACAO`, carência efetiva 0h e mensagem “Demonstração: carência de 24h abreviada”. Registrar parâmetro efetivo em cada evidência/retorno, sem backdating do UTC. No modo de referência/teste, antes de 24h não listar crédito; em 24h liberar se demais requisitos passarem. Revogar remove oferta de crédito imediatamente. A simplificação é submetida à aprovação EV-01/EV-03, conforme apoio; não afirmar atendimento integral à Res.603 neste modo.

Formas Pix: `SALDO` e `CREDITO`. Mostrar SALDO mesmo se insuficiente, com motivo ao confirmar. CREDITO requer oferta elegível, simulação e ciência de custos, limite não superior ao Pix e mesma avaliação prospectiva. Destinatário recebe o valor integral apenas no ledger fictício. Agendado/Saque/Troco não têm jornada própria e não aceitam oferta de crédito por chamada direta. MED/devoluções/rotativo não são implementados nesta demonstração e não se declara cobertura integral de todos os dispositivos normativos.

## 6. Requisitos não funcionais

| ID | Requisito verificável | Evidência planejada |
| --- | --- | --- |
| RNF-01 | Somente dados sintéticos; material privado e AGENTS ignorados; cópia limitada aos cinco ativos autorizados. | Varredura de arquivos versionáveis + revisão dos ativos. |
| RNF-02 | Python/FastAPI/Pydantic/Uvicorn/SQLite + HTML/CSS/JS/Chart.js; execução integral Colab, sem serviço pago obrigatório. | Smoke test do notebook limpo. |
| RNF-03 | GET / com CSS/JS/Chart.js locais inline, imagens data URI, Cache-Control: no-store; fetch e documentação sob prefixo relativo do proxy. | Inspeção HTML/headers e fluxo no proxy real. |
| RNF-04 | Evidências imutáveis por UPDATE/DELETE; UTC e cinco anos calendários; reset mantém histórico; hash reproduzível. | Testes de triggers, calendário e integridade. |
| RNF-05 | HTTP tipado, envelope em 403/404/409/422/503/500, OpenAPI 3.0; sem detalhes internos sensíveis. | Validação de contrato e JSON Schema. |
| RNF-06 | Precisão em centavos/Decimal; decisões sem float e sem arredondar percentuais antes de comparar. | Casos de fronteira, dedupe e soma de parcelas. |
| RNF-07 | Ação simulada comum com alvo ≤2s p95 em runtime Colab aquecido, conjunto de três contas e 30 amostras; medir, não prometer SLA. | Relatório de tempo frontend/backend separado. |
| RNF-08 | Escritas atômicas, idempotência em contratações/Pix/reset, isolamento de sessão/conta e revalidação concorrente. | Repetição e duas contratações concorrentes. |
| RNF-09 | Base aprovada: quadro fiel ao mockup em 1440×900 e 1920×1080, adaptação a 1280×720 e 390px. CHG-03 propõe nova referência principal em 1585×992, com três painéis e cabeçalho azul, substituindo moldura macOS/seta curva após aprovação; manter as demais resoluções, rolagem interna sem sobreposição e empilhamento responsivo. | Comparação renderizada com alvos e tolerâncias do CHG-03; referência privada não publicada. |
| RNF-10 | Teclado, foco visível, rótulos/aria-live, contraste AA de texto, alvos ≥44px no telefone; gráficos com resumo textual, redução de movimento. | Checklist UX e inspeção de acessibilidade. |
| RNF-11 | Trace e histórico por correlação; nenhuma chamada externa real, nenhum payload inventado pela UI; pure navigation não fabrica endpoint. | Comparação trace/resposta/banco. |
| RNF-12 | Seeds e testes reproduzíveis, relógio injetável nos testes, SQLite por teste; versões de regras e dependências registradas. | Suíte BDD e manifesto da execução. |
| RNF-13 | Contratos e decisões revisáveis por squads, EV pendentes não convertidas em validação. | Matriz e atas verificadas antes do aceite final. |
| RNF-14 | Escape de JSON, sem execução de conteúdo em destaque; origem única, validação estrita e nenhuma credencial bancária. | Payload com marcação HTML exibida como texto. |

## 7. Critérios BDD

Cada CA corresponde ao RF de mesmo número. As tabelas, enumerações e fronteiras citadas em um CA são parametrizações obrigatórias, não exemplos opcionais.

**CA-01 — Navegação Android.** Dado o carregamento inicial sem estado de tela; Quando abrir a página; Então ver login Banestes, punch-hole, barras transparentes e botões ◁/▢/|||; Quando usar Home, Voltar no login e multitarefa; Então abrir desktop limpo ou alternar apps sem perder conta e sem barras brancas artificiais.

**CA-02 — Troca isolada.** Dadas as três contas sintéticas; Quando usar Trocar ou Alterar conta e Entrar; Então selecionar somente dentro do Banestes, mostrar a conta escolhida mascarada e carregar apenas seus consentimentos, contratos e notificações; Entrar e Trocar têm tipografia/cor/peso idênticos.

**CA-03 — Consentimento granular.** Dada primeira entrada sem preferências; Quando ver a tela única e salvar inclusive todas desmarcadas; Então apresentar exatamente sete modalidades + checkbox Pix específico, texto amigável 602/603, persistir escolha por conta e permitir continuar sem adesão.

**CA-04 — Revogação.** Dado consentimento salvo; Quando alterar uma modalidade e desabilitar Pix via Menu → Novidades → Preferências de Ofertas; Então criar nova versão, preservar anterior, mostrar orientação pós-salvamento e aplicar revogação na próxima ação, sem repetir onboarding ao entrar novamente.

**CA-05 — Home.** Dado login concluído; Quando abrir Home, alternar olho, sino e sair; Então renderizar todos os elementos RF-05 com dados sintéticos, ocultar saldo sem alterá-lo, listar ofertas permitidas e retornar ao login; somente Home pós-login tem topo azul.

**CA-06 — Menu.** Dada Home; Quando abrir Menu, pesquisar e expandir Empréstimos; Então mostrar Novidades e selo Novo, três itens definidos, todas as seções da referência e oito opções (Todas as opções + sete produtos); topo branco com seta azul em todas as telas derivadas.

**CA-07 — Identidade no Pix.** Dada conta e chave sintética; Quando consultá-la sem confirmar recebedor; Então mostrar identificação e impedir avançar ao pagamento; Quando confirmar; Então listar SALDO e listar CREDITO apenas com autorização Pix eficaz e elegibilidade; chave desconhecida retorna 404.

**CA-08 — Execução Pix controlada.** Dados recebedor confirmado e valor positivo; Quando confirmar SALDO com fundos; Então registrar débito e recebimento fictício integral uma vez; Quando não houver fundos, faltar confirmação, faltar opt-in para CREDITO ou houver Agendado/Saque/Troco com crédito; Então recusar sem débito; em CREDITO aprovado criar contrato/parcelas e evidência. Dado modo de referência, Quando transcorrer 23h59 e depois 24h do aceite, Então esconder e depois permitir crédito se elegível; em modo demo, Então sinalizar abreviação e carência efetiva 0h.

**CA-09 — Ofertas.** Dadas as sete modalidades parametrizadas e perfis; Quando disparar com opt-in ausente, revogado, vulnerabilidade ALTA ou SEM_FIT; Então retornar 403 com motivo/árvore e nenhuma notificação; Quando autorizado/seguro com fontes consentidas e disponíveis; Então retornar 200 e uma notificação; Quando faltar autorização para avaliar fontes externas, Então retornar 403 CONSENTIMENTO_OF_AUSENTE e orientar consentimento sem notificar. Os cinco botões obrigatórios ficam fora do telefone.

**CA-10 — Consentimento externo.** Dado Painel ainda não autorizado; Quando abrir, recusar ou revogar consentimento; Então não chamar Open Finance/SCR, não exibir consolidação antiga como atual e orientar novo aceite; Quando autorizar; Então iniciar três fontes e registrar versão/escopo, sem usar API bancária real.

**CA-11 — Medallion e qualidade.** Dado contrato externo sobreposto em OF e SCR; Quando consolidar; Então gravar três origens Bronze, manter chave canônica única por competência na Silver e somar contrato uma vez em Gold, preservando atraso máximo e linhagem de ambas as fontes; Quando fonte essencial falhar; Então não publicar Gold completo nem aprovar crédito, retornar 503 e manter versão anterior marcada desatualizada.

**CA-12 — Reuso semântico.** Dada mesma execução de dados e regras; Quando App, Risco e CRM consultarem capacidade e catálogo; Então obter mesmas seis métricas, unidade/fórmula/versão/dono e identificação do consumidor; consumidor desconhecido retorna 422, e catálogo estático não é interpretado como conta.

**CA-13 — Painel visual.** Dadas três contas com seis competências históricas sintéticas; Quando abrir Painel; Então apresentar totais iniciais da seção 2, série mensal, projeção identificada, composição por instituição e lista de contratos reconciliáveis com Gold; gráfico tem alternativa textual e nenhum valor duplicado.

**CA-14 — Árvore.** Dado produto de cada uma das sete modalidades; Quando avaliar oferta/crédito; Então ordenar nós 1/2/3 e pro-forma, exibir status textual/ícone, entrada, regra/versão e razão; primeira falha impede aprovação e nós não executados aparecem NAO_AVALIADO; oferta opt-out não impede crédito voluntário seguro com dados autorizados.

**CA-15 — Fronteiras de política.** Dadas fixtures com renda/parcelas exatas; Quando índice for 30%, 30,01%, 35% e >35%, residual 600 e 599,99, atraso 30 e 31 dias; Então classificar respectivamente pelos limites da seção 4 sem lacunas; MODERADA só admite Consignado/FGTS elegíveis; renda zero/ausente impede decisão; GET regras mostra parâmetros versionados em SQLite.

**CA-16 — Prospectiva.** Dado Pedro com renda 8.000 e parcela atual 320; Quando nova parcela calculada superar 2.480; Então responder 422, manter dívida sem alteração e mostrar antes 4%, depois >35%, residual e parcela_maxima_segura=2.480; Quando parcela for exatamente o máximo; Então não bloquear por percentual, sem dispensar outros nós. Fixture de renda 800/parcela atual 100 permite no máximo 100 por mínimo existencial.

**CA-17 — Crédito completo.** Dada Mariana com consentimento externo e produto elegível em cada modalidade; Quando simular valor seguro, confirmar ciência de custos e contratar; Então produzir contrato com cronograma, total de parcelas reconciliado, saldo/Gold atualizados e consulta das parcelas; Dado Pedro em Pessoal, Quando simular seguro, Então MEDIO_FIT informa alerta e exige ciência para contratar; produto inelegível produz SEM_FIT e 403.

**CA-18 — Revalidação e repetição.** Dada simulação aprovada com validade 10min; Quando expirar, trocar conta, mudar regras/dados ou repetir contratação; Então rejeitar contexto inválido, reavaliar risco atual e evitar contrato duplicado; mesma Idempotency-Key/corpo retorna resultado original, chave com outro corpo retorna 409; duas contratações simultâneas não usam a mesma margem sem revalidar.

**CA-19 — Sicoob.** Dada Mariana selecionada; Quando alternar para Sicoob e contratar R$24.000 em 12 parcelas com taxa demo 0%; Então registrar parcela 2.000 na instituição externa, uma única dívida canônica exposta em OF e SCR, evidência/origem API EXTERNA e função única na tela Sicoob.

**CA-20 — Bloqueio dinâmico.** Dado seed Mariana, sem outras contratações; Quando realizar CA-19 e retornar ao Banestes; Então atualizar parcelas de 600 para 2.600, índice de 10% para 43,333…%, flag ALTA, dívida total de 9.000 para 33.000 e negar crédito novo com 403; incluir eventual parcela Banestes contratada antes no cenário de apresentação, sem perder sincronismo nem duplicar dívida Sicoob.

**CA-21 — Retenção e integridade.** Dadas ações de consentir/revogar, consultar fonte/painel, oferecer/negar, simular/contratar/recusar e confirmar Pix; Quando consultar auditoria; Então encontrar cada ação com UUID/correlação/UTC/retencao_ate/SHA-256/política e reproduzir hash; UPDATE/DELETE falham; 29/02 +5 anos resulta 28/02; reset mantém registros e erros regulatórios também têm evidência.

**CA-22 — Raio-X.** Dado clique que chama API; Quando concluir com 200/201/403/422/503; Então método/URL/origem/status/tempo e JSON correspondem à chamada real, Request/Response usam cabeçalho claro e corpo #242f3f, resposta mostra retenção, Rastro tem os três cards e histórico permite selecionar eventos internos/externos; payload HTML é texto inerte.

**CA-23 — Fluxograma.** Dado painel oculto; Quando iniciar integração OF/SCR/Sicoob; Então abrir automaticamente ao lado do Raio-X dentro do quadro, destacar blocos conforme eventos reais e vincular árvore/auditoria à mesma correlação; Quando não houver motor no fluxo (mera consulta), Então marcar nós NAO_APLICAVEL; falha de fonte aparece BLOQUEADO, sem animação de sucesso falsa.

**CA-24 — Ferramentas/reset.** Dada sessão com empréstimo e auditoria; Quando abrir cada uma das seis ferramentas e resetar com confirmação de interface; Então mostrar conteúdo correto, criar nova sessão com seeds/consentimentos iniciais/login e manter evidências e dados históricos da sessão anterior acessíveis por filtro; repetir a mesma requisição não cria dois resets.

**CA-25 — Interoperabilidade.** Dados endpoints internos, três provedores simulados e erros Pydantic; Quando consumir contratos, consultar /docs e validar /openapi.json; Então encontrar envelope comum, schemas tipados OpenAPI 3.0 e correlação consistente, erros sem stack trace e adaptação de nomenclaturas sem mudar frontend; navegação local não inventa requisição.

**CA-26 — Colab.** Dado runtime limpo e URL/ref reais configurados; Quando executar quatro células principais; Então instalar versões registradas, inicializar/reabrir SQLite, servir porta 8000 via thread e abrir pela API Colab; GET / usa no-store/inline/base64 e fetch relativo, incluindo gráficos; reiniciar servidor não duplica thread, persistir/restaurar Drive conserva auditoria; opcionais túnel/testes não são necessários ao caminho padrão.

**CA-27 — Governança.** Dados matriz/atas ainda com placeholders; Quando revisar a entrega; Então EV-01…EV-06 continuam pendentes e não há alegação de “De acordo”; Quando provas reais forem fornecidas, Então ligar orientação, requisito, impacto e evidência com acesso apropriado aos avaliadores antes de declarar aceite de negócio.

**CA-28 — Rastreabilidade de teste.** Dados todos os RF/RNF/CA aprovados; Quando executar a suíte; Então cada CA tem teste(s) identificado(s), ramificações são parametrizadas para sete produtos/três perfis e casos negativos/fronteiras, e verificação visual é registrada separadamente sem substituir asserções de negócio por screenshots.

**CA-29 — Documentação contextual (CHG-02 aprovado).** Dada uma chamada interna ou externa real selecionada no Raio-X ou histórico; Quando acionar seu endpoint; Então abrir documentação da mesma operação com contratos e regras aplicáveis, distinguir a decisão capturada e permitir acesso ao OpenAPI correspondente sem executar a operação. Tratar ausência/falha do schema, templates, teclado, conteúdo inerte e proxy conforme CHG02-CA-01…04/08…10.

**CA-30 — JSON ampliado (CHG-02 aprovado).** Dado Request ou Response de uma chamada selecionada, inclusive erro e conteúdo extenso; Quando ampliar; Então exibir todos os campos e valores em modal responsivo quase em tela inteira, com contexto, foco/fechamento acessíveis, quebra visual de linhas e snapshot estável, permitindo alcançar o último campo por rolagem quando necessário. Verificar CHG02-CA-05…10; não prometer ausência de rolagem para JSON arbitrariamente grande.

**CA-31 — Redesign da página (CHG-03 aprovado).** Dada a referência local `novo-layout.png`, inspecionada em 1585×992; Quando o incremento for aprovado e a página redesenhada; Então sua composição, proporções, cores, ícones e hierarquia devem seguir CHG03-CA-01…10, preservando funções anteriores, responsividade, acessibilidade e execução inline no Colab. A aparência não pode substituir estados reais por valores da imagem. O gate deste incremento é independente das aprovações anteriores.

**CA-32 — Composição v2 (CHG-04 proposto).** Dada a referência `novo-layout-v2.png`; Quando aprovar e aplicar o incremento; Então o fluxo deve ocupar a coluna central e o Raio-X a coluna direita mais larga, com DOM/teclado coerentes, layout adaptável e comportamentos anteriores preservados, conforme CHG04-CA-01…06. O gate desta proposta é independente dos incrementos anteriores.

**CA-33 — Etapas participantes (CHG-04 proposto).** Dada uma ação local, HTTP, cache ou recusa; Quando atualizar o fluxo; Então mostrar somente etapas comprovadamente participantes da interação selecionada, sem placeholders, nós não avaliados ou callbacks antigos, conforme CHG04-CA-07/09.

**CA-34 — Efeito em cadeia (CHG-04 proposto).** Dada uma sequência participante; Quando apresentá-la; Então revelar primeiro card imediatamente e seguintes a cada 120ms sem atrasar negócio, cancelar sequência anterior em nova ação e respeitar movimento reduzido, conforme CHG04-CA-08/09/10.

## 8. Condições para aprovação


Revisar especialmente: política de crédito voluntário distinta de oferta ativa; limiares demonstrativos; carência Pix abreviada; persistência lógica de cinco anos; e pendências EV-01…EV-06. A aprovação desta proposta autoriza construir o escopo descrito, sem equivaler à validação regulatória final. Tarefas, DDL e APIs estão detalhados nos documentos seguintes.
