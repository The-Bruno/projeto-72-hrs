# CHG-18 — Colunas mais baixas, sem reduzir fontes

Data: 26/12/2026 · Estado: **implementado e validado localmente**.

Autorização registrada antes do código: após a apresentação do CHG-18 e as definições de resolução/responsividade, o usuário instruiu **“Continue”**. Essa instrução autoriza prosseguir com o plano concreto apresentado; T-156 concluída antes de alterar a aplicação.

Solicitação: diminuir a altura dos cards verticais das colunas para apresentar o simulador sem rolagem da página em monitor de 24 polegadas, preservando o tamanho das fontes. O usuário já rejeitou a redução de letras do CHG-07; este ajuste não deverá reintroduzir aquele comportamento.

Complemento confirmado pelo usuário: **monitor 1920×1080, escala do Windows 100% e zoom do navegador 100%**. Responsividade nas demais telas é requisito explícito; não limitar o ajuste a essa resolução. A informação complementou o plano; a autorização posterior “Continue” está registrada acima.

O usuário também testará em **um monitor de 20 polegadas**. Resolução, escala e área útil desse segundo monitor ainda não foram informadas; não deduzi-las pela diagonal. Incluir seu teste manual entre as verificações de responsividade, registrando o viewport real quando o teste ocorrer.

## 1. Diagnóstico e referência

Inspeção do CSS atual e da interface em Chromium, com banco temporário e dados fictícios, sem alterar a aplicação:

- `.workspace` calcula `--panel-height: max(866px, calc(100dvh - 126px))`.
- Cabeçalho de 60px e padding vertical externo de 18px + 48px fazem a página medir no mínimo **992px**.
- Em viewport 1920×950, há 42px de excedente vertical; em 1536×740, há 252px. Evidências locais ignoradas pelo Git: `artifacts/chg18/before.json` e capturas `before-*.png`, incluindo inspeção visual da referência 1920×950.
- O smartphone usa 300×624px. Há margens verticais de 17px acima dele e 36px antes dos disparadores. São áreas a redistribuir sem reduzir letras.
- As fontes atuais, por exemplo, são 30px nos títulos principais e 12px/15,6px no JSON em desktop largo. A referência de preservação será o estilo computado anterior **no mesmo viewport**, incluindo família, tamanho, peso, espaçamento e altura de linha.

A diagonal física não determina o espaço disponível: resolução, escala do Windows, barras e zoom reduzem o viewport CSS. A configuração principal foi confirmada como 1920×1080/100%/100%. Medir a área útil pelo viewport real, descontando as barras automaticamente; não tratar os 1080px físicos como altura disponível obrigatória. Validar também 1920×950 e 1920×900 como áreas úteis de referência com barras, sem afirmar que são a medição exata do navegador do usuário. O encaixe será fluido e recalculado ao redimensionar a janela.

## 2. Requisitos

**RF-60 — Encaixe vertical dos três painéis.** Em desktop com largura mínima de 1366px e altura mínima de 740px CSS, exibir cabeçalho, Simulador, Fluxo em tempo real e Raio-X lado a lado, com suas bordas inferiores dentro do viewport, sem rolagem vertical ou horizontal da página. Smartphone, login, cinco disparadores, cabeçalhos/controles de JSON e acesso ao histórico devem continuar alcançáveis. Redimensionar durante a sessão não deve perder estado.

**RNF-27 — Preservação integral da tipografia.** Reduzir altura, espaços vazios, margens e padding vertical. Não reduzir font-size, line-height, peso ou escala visual de texto; não usar zoom, transform scale ou escala herdada para fazer caber. Comparar os estilos computados com a referência anterior no mesmo viewport, inclusive textos do smartphone, cards do Fluxo, JSON, endpoint e histórico. Preservar a largura do smartphone de 300px no desktop suportado. Sua altura pode se adaptar entre 480px e 624px conforme a altura útil, mantendo fontes, botões e o login inteiro visíveis; não reduzir proporcionalmente a interface inteira.

**Conteúdo extenso.** O pedido de ausência de scroll aplica-se à página e aos painéis externos no desktop suportado. JSONs, listas longas do Fluxo e jornadas extensas do app continuam com rolagem interna, pois seu conteúdo não tem comprimento fixo. Não ocultar linhas, omitir chamadas, truncar textos ou retirar controles para obter encaixe. Preservar ampliação de JSON e histórico em popup. Request/Response vazios mantêm uma linha de corpo, independentemente (CHG-16); preenchidos usam a área disponível, com ao menos três linhas visíveis no Request e seis no Response na matriz desktop.

**Responsividade e fallback acessível.** Usar três colunas no desktop a partir de 1366px de largura; em larguras intermediárias de 851px a 1365px, reorganizar em duas colunas com o Raio-X na linha seguinte; até 850px, empilhar Simulador → Fluxo → Raio-X em uma coluna. Larguras e alturas devem ser fluidas dentro dessas faixas, sem depender de um único modelo de monitor. Em largura inferior a 1366px ou altura inferior a 740px CSS, admitir rolagem vertical para preservar leitura e acesso; sem rolagem horizontal da página. Em telas estreitas, limitar a largura do smartphone ao espaço disponível, sem reduzir suas fontes. Não bloquear zoom do navegador ou esconder overflow global para mascarar conteúdo cortado. Em zoom elevado, priorizar acesso integral e fontes preservadas ao encaixe forçado.

**Requisitos preservados.** Fluxo somente com chamadas HTTP reais da interação do simulador; animação em cadeia de 120ms e movimento reduzido; Ferramentas/inspeção não substituem a interação. Menu vigente com seis ações, sem botão de ocultar Fluxo ou × de fechamento. Nenhuma alteração em APIs ou decisões financeiras.

RF-60 / CA-60 e RNF-27 substituem somente as alturas, espaçamentos e permissões de rolagem do RF-42/CHG-10 no desktop suportado. A restauração de legibilidade do CHG-10 continua vigente. Não reativar integralmente o CHG-07, cujas regras antigas de redução de fontes/escala e ocultação do Fluxo continuam superadas.

## 3. Plano visual e técnico

1. Preservar uma cópia independente do CSS e um manifesto dos arquivos/estilos de referência antes da implementação. Manter fixtures históricas intactas.
2. Calcular a altura útil dos painéis pelo viewport menos o cabeçalho e respiros externos menores. Remover o mínimo de 866px que força a rolagem. Aplicar a mesma altura aos três painéis no desktop suportado.
3. Reduzir prioritariamente o padding inferior externo de 48px e as margens de 17px/36px do Simulador. Usar espaçamento vertical adaptativo por altura, mantendo fontes e larguras.
4. No Simulador, distribuir título, smartphone e ofertas no espaço disponível. Usar até 624px de altura no smartphone quando couber; reduzir apenas sua altura, até 480px, quando a janela exigir. Preservar status/Android, logo, Entrar/Trocar, rodapé de login e todos os cinco disparadores sem sobreposição. Telas de conteúdo extenso mantêm rolagem interna.
5. Em Fluxo/Raio-X, usar grade/flex com `min-height: 0`, limites explícitos e rolagem interna de conteúdo, mantendo cabeçalhos, endpoint, controles de ampliação e histórico visíveis. Reduzir espaços verticais entre cards sem alterar tipografia ou mensagens. Altura variável dos cards deve acomodar textos quebrados.
6. Evitar mudanças em HTML/JS; caso necessárias para delimitar regiões acessíveis, restringir a marcação/medição de layout, sem alterar HTTP, estado, animação ou projeção do Fluxo. CSS permanece inline por meio do renderer existente.
7. Atualizar apenas expectativas geométricas explicitamente superadas nos testes CHG-03/04/07/10/14/16. Preservar verificações de fontes, menu, API, integridade, foco, modais e acesso a conteúdo. Criar manifesto incremental de assets alterados, com autorização vinculada a este CHG; não regravar referências históricas.
8. Aplicar e verificar a reorganização responsiva em três/duas/uma coluna conforme largura útil. Testar também larguras próximas aos pontos de transição (850/851 e 1365/1366px), telas menores, monitor maior e redimensionamento contínuo; o layout não será um ajuste exclusivo para 1920×1080. Margens/padding podem variar, mas tipografia não poderá ser reduzida para obter encaixe.

## 4. Matriz e critérios BDD — CA-60

Configuração principal confirmada: **1920×1080 físicos, Windows 100%, navegador 100%**. Matriz desktop em pixels CSS: **2560×1320, 1920×1080, 1920×950, 1920×900, 1585×992, 1536×740, 1440×800 e 1366×740**. A altura de 1080 CSS representa janela com essa área útil, não a altura garantida num navegador comum com barras. Responsividade/fallback: **1280×720, 1024×768, 768×1024, 390×844 e 360×800**, além de 1366×650 para pouca altura. Testar fronteiras 850/851 e 1365/1366px de largura, zoom ampliado e redimensionamento sem reload. A matriz não equivale à validação no monitor físico do usuário.

1. **Dado** cada viewport desktop da matriz, **quando** abrir/reabrir o login, **então** `scrollHeight <= innerHeight + 1` e `scrollWidth <= innerWidth + 1`, com os três painéis lado a lado e cabeçalho, bordas e controles iniciais integralmente visíveis, sem cortes ou sobreposições.
2. **Dado** a referência anterior no mesmo viewport, **quando** comparar os elementos representativos antes/depois, **então** tamanhos de fonte, família, peso, line-height e espaçamento de letras permanecem iguais; não existe escala global/local para encolher o texto.
3. **Dado** o desktop mais baixo suportado, **quando** usar Entrar, Trocar, controles Android e os cinco disparadores, **então** todos estão visíveis e acionáveis, o login não exige rolagem interna e o smartphone mantém largura de 300px, altura entre 480px e 624px e fontes anteriores.
4. **Dado** uma interação com Request/Response preenchidos e extensos e cadeia HTTP longa, **quando** ler e alcançar o último item, **então** o conteúdo completo é acessível por rolagem interna/inspeção, com ao menos três/seis linhas visíveis nos respectivos corpos; a página não passa a rolar e o Fluxo conserva todos os participantes e a cadeia de 120ms.
5. **Dado** Request/Response vazios ou um vazio e outro preenchido, **quando** exibir os cards, **então** cada corpo vazio conserva uma linha, independentemente, enquanto o conteúdo preenchido usa a área disponível; histórico em popup, ampliação, Escape e retorno do foco continuam funcionando sem replay ou mudança de Fluxo.
6. **Dado** uma sessão em andamento, **quando** alternar entre as dimensões desktop da matriz, **então** as alturas são recalculadas sem reload, perda da tela/conta/histórico ou interferência na interação; Ferramentas e documentos preservam o Fluxo.
7. **Dado** viewport intermediário, tablet, celular ou zoom ampliado, **quando** redimensionar/navegar e alcançar todo o conteúdo, **então** o layout passa a duas/uma coluna nas faixas definidas, preservando a ordem Simulador → Fluxo → Raio-X, e permite a rolagem vertical necessária, sem corte global, redução de fontes, rolagem horizontal ou bloqueio de teclado/zoom. Nas transições de breakpoint, controles e conteúdo continuam acessíveis sem perda de estado.
8. **Dado** o ajuste aprovado, **quando** verificar recursos e regressão afetada, **então** HTML/CSS/JS/fontes/imagens continuam inline/no-store e sob prefixo local, OpenAPI/DDL e jornadas financeiras permanecem equivalentes; capturas desktop/fallback são inspecionadas visualmente e os limites reais registrados.

## 5. Contratos, banco, privacidade e entrega

Somente apresentação do GET `/`. Sem nova rota, campo de request/response, status, schema, tabela, migração, regra de crédito, retenção ou dependência. Não atualizar o notebook para uma mudança de CSS já embutido automaticamente pelo renderer. Constituição intocada; nenhuma leitura/cópia de dados pessoais de `material-apoio/` é necessária. Execução/validação local; não declarar teste real de Colab ou monitor físico sem fazê-lo. Sem commit/push nesta rodada local; se versionado posteriormente, separar `docs(sdd): ...`, `style(ui): ...` e `test(sdd): ...`.

## 6. Tarefas

- [x] **T-155** — Diagnosticar layout atual, medir/capturar referência e sincronizar CHG-18/README/Spec/Plan/Contracts/Tasks antes do código. RF-60; RNF-27.
- [x] **T-156** — Autorização explícita “Continue” registrada antes da implementação. Configuração principal: 1920×1080, escala/zoom 100%; área útil obtida do viewport. Depende de T-155.
- [x] **T-157** — Preservar referência independente e ajustar altura útil/espaçamentos dos três painéis, sem reduzir fontes. Depende de T-156. CA-60/BDD 1–3.
- [x] **T-158** — Ajustar distribuição do Simulador, Fluxo e JSON e fallback acessível; preservar todos os controles/conteúdos. Depende de T-157. CA-60/BDD 3–7.
- [x] **T-159** — Atualizar expectativas geométricas superadas e manifesto incremental; validar oito BDD, contratos e regressão afetada. Depende de T-158. CA-60/BDD 1–8.
- [x] **T-160** — Inspecionar capturas, conferir tipografia por comparação computada e registrar medições/limites reais. Depende de T-159. RNF-27.
- Validação manual complementar de T-160: usuário testará nos monitores de 24 e 20 polegadas; registrar resolução/escala/zoom/viewport efetivos e eventuais ajustes. Esses testes ainda não ocorreram e não substituem a matriz automatizada.
- [x] **T-161** — Sincronizar resultados SDD/evidências, conferir Constituição/privacidade e entregar ajuste local. Depende de T-160.

Implementação concluída em CSS, sem alterar fontes, HTML/JS ou backend. 99 testes distintos aprovados, incluindo oito BDD. [Evidências, medições e limites](../../validation/chg18.md). Testes físicos dos monitores de 24/20 polegadas permanecem previstos pelo usuário.
