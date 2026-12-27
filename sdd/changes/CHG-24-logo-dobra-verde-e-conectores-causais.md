# CHG-24 — Dobra verde na marca Banestes e conexões causais no Fluxo

Data: 26/12/2026 · Estado: **aprovado explicitamente por “aprovo” em 26/12/2026; implementado e validado localmente**.

Solicitação: após concluir CHG-22/23, criar outro CHG para tornar verde a dobrinha do “b” da logo Banestes, conforme `material-apoio/logo-app-banestes.png`, e desenhar ligações no Fluxo somente quando um endpoint chamar outro. Duas chamadas independentes da mesma tela, mesmo uma após a outra, ficam sem ligação.

## 1. Diagnóstico e referência

Referência limpa inspecionada visualmente: ícone Banestes com “b” azul e dobra triangular verde na parte inferior esquerda. O arquivo autorizado está no diretório privado ignorado e já tem cópia limpa em `app/static/img/`. A marca horizontal `logo-app.png`, também inspecionada, possui letras e dobra claras; é usada no cabeçalho e no login. A mudança proposta conserva a marca horizontal e aplica verde somente à dobra correspondente, sem trocar o cabeçalho pelo ícone quadrado.

O JS já projeta eventos `HTTP_CALL_V1` por `call_id`/`parent_call_id`, expõe esses IDs nos cards e organiza pais/filhos. Entretanto, o CSS `.flow-block:before` desenha uma linha até o card seguinte; o último card apenas oculta a continuação. Essa apresentação associa visualmente chamadas adjacentes, mesmo quando não há relação de chamada entre elas. A cor verde acompanha o estado do card, não comprova causalidade.

Base de implementação encerrada: CHG-22/23,229 testes distintos aprovados no consolidado de execução integral e rechecagem; novos serviços de Cartões continuam sujeitos à mesma regra. Aprovação explícita “aprovo” recebida para este documento antes do código; entrega local sem publicação.

## 2. RF-69 / CA-69 — Dobra verde da logo

1. Aplicar à dobra do “b” da marca horizontal o verde da referência limpa fornecida. Preservar desenho, proporção, alinhamento e demais letras/cores da marca no cabeçalho e login, onde a mesma marca é utilizada. O ícone do desktop, já correto, permanece como referência visual.
2. Não tingir a logo inteira por filtro CSS; limitar a cor à região triangular da dobra, com contorno limpo e transparência/fundo compatíveis com o contexto existente. Preservar tamanhos/posicionamentos atuais e texto alternativo Banestes.
3. Utilizar somente o asset limpo autorizado e derivação visual própria da região; manter o original como referência e identificar o asset derivado, se necessário. Não incorporar capturas privadas ou copiar toda a pasta de apoio.
4. Incorporar o resultado inline/base64 na página como os demais recursos locais, sem URL externa ou download adicional, mantendo no-store e funcionamento sob prefixo do proxy Colab.

## 3. RF-70 / CA-70 — Conexões representam chamadas entre endpoints

1. Uma ligação só existe se o evento filho declara `parent_call_id` igual ao `call_id` de um evento pai efetivamente capturado/representado no mesmo contexto de sessão, conta e interação. Usar os identificadores do trace existente; não inferir por horário, correlação isolada, mesma tela, nome de serviço, endpoint ou posição na lista.
2. Chamadas iniciadas pelo App são raízes independentes. Exibir seus cards e marcadores de status, mas não ligar uma raiz a outra nem a outro endpoint apenas por ocorrer em seguida. Exemplo: GET preferências seguido de GET contas iniciado pelo App não cria aresta entre esses dois GETs.
3. Para A que chama B e C, representar A→B e A→C; nunca desenhar B→C só porque C aparece depois de B. Para A→B→C, representar as duas relações reais. Uma linha contínua de sequência com marcadores não pode sugerir relações entre irmãos ou entre árvores independentes.
4. Manter os cards alinhados e legíveis; usar conectores direcionais/ramificados em área lateral reservada, com pontos de origem/destino identificáveis. Conector que passa por outro card não pode parecer terminar nele. A direção deve distinguir chamador de chamado, inclusive quando o pai já respondeu ou o filho foi recusado.
5. A ligação descreve invocação, não aprovação financeira nem sucesso HTTP. O marcador de cada card conserva seu estado/status e texto acessível; resposta200/resultado NEGADO continua explícita. A ligação entre pai e filho recusado ou sem resposta ainda é causal, desde que a chamada tenha sido registrada.
6. Desenhar a ligação somente quando ambos os cards estiverem revelados. Com chegada fora de ordem/pai ausente por paginação ou captura incompleta, manter o filho visível sem inventar pai/aresta. Quando o pai chegar e for representado, reconciliar a relação real. IDs inválidos/autorreferentes/cíclicos não podem produzir loop de desenho ou uma falsa linha de sequência.
7. Tentativas repetidas do mesmo endpoint continuam distintas por call_id. Não unificar nem ligar tentativas independentes por igualdade de rota. Preservar a ordem/cadência visual existente de120ms, sem retardar requisições financeiras; respeitar prefers-reduced-motion.
8. Cancelar ligações/timers da geração anterior em nova interação/troca de conta/sessão/reset. Ferramentas, histórico e inspeção continuam sem alterar o Fluxo ou reexecutar chamadas. Layout inicial/local vazio não desenha linha residual.

Exemplo didático de relações aceitas (não é um novo card no aplicativo):

```mermaid
flowchart TD
  A[Endpoint A] --> B[Endpoint B]
  A --> C[Endpoint C]
  D[Endpoint D independente]
```

B e C são irmãos; D é outra chamada do App. O desenho não permite B→C, C→D ou A→D.

## 4. RNF-29 — Preservação visual e operacional

Preservar fontes/tamanhos aprovados, breakpoints, três/duas/uma coluna, dimensões do smartphone, acesso ao conteúdo por rolagem interna, seleção de card/teclado/foco e Request/Response completos. Não recriar cards durante simples atualização de status, evitando perder foco e reanimar a chamada. Recalcular a geometria ao revelar/remover/atualizar card, redimensionar ou alterar conteúdo, sem depender de altura fixa ou cortar conectores em textos longos.

Conectores decorativos podem ser SVG local com aria-hidden, mas a relação deve ser também consultável por nome acessível do card ou descrição equivalente: chamado por método/endpoint pai; raiz identificada como chamada iniciada pelo App. Não adicionar a palavra App de volta a todos os títulos visíveis (CHG-20). A interação com SVG não deve capturar cliques nem impedir a rolagem/inspeção. Evitar desenho contínuo por polling quando nada mudou.

## 5. Plano técnico aprovado e executado

1. Guardar baseline independente de assets/CSS/JS/HTML e screenshots do cabeçalho/login/Fluxo. Reproduzir raízes consecutivas, irmãos e cadeia aninhada por HTTP real, usando o mesmo catálogo de exemplos da validação.
2. Preparar asset limpo derivado da marca horizontal com a dobra verde. Conferir contra a referência autorizada em tamanho natural e de exibição, em fundos existentes, sem alterar o restante da marca. Atualizar a injeção inline e consumidores compartilhados se o nome do asset mudar.
3. Projetar uma lista explícita de arestas pai→filho a partir dos eventos filtrados do contexto ativo; deduplicar por par de IDs e rejeitar relações inválidas. A lista de cards permanece separada da lista de arestas.
4. Retirar a linha automática por adjacência do pseudo-elemento. Renderizar conectores laterais direcionais, por exemplo SVG local sobre o conteúdo rolável, calculados nas âncoras dos cards realmente revelados. Ramos de um pai usam origem comum e destinos distintos; raízes não compartilham um tronco que implique chamada entre si.
5. Sincronizar desenho com reconcile/reveal/resize e mudanças de altura, usando agendamento por frame e observação de tamanho, sem duplicar listeners ou gerar novo HTTP. Recalcular em coordenadas consistentes com o conteúdo rolável para acompanhar scroll sem deriva. Conectores não alteram altura/largura dos cards ou reduzem a fonte para caber.
6. Atualizar somente manifests/expectativas da evolução aprovada, mantendo fixtures históricas e testes financeiros/contratos. Registrar capturas e limites reais, executar regressão afetada e entregar localmente.

## 6. Contratos, banco e impacto

Sem nova rota, modelo REST, campo de negócio, chamada HTTP ou tabela/migração. Preservados OpenAPI3.0.3/60 caminhos, envelope, status, motor, consentimentos, instrumentos Pix, capacidade, auditoria append-only e retenção. `HTTP_CALL_V1`, `interacao_id`, `call_id`, `parent_call_id`, `servico_origem` e `servico_destino` continuam sendo os dados existentes; atributos de apresentação/arestas não são gravados como chamadas realizadas.

Arquivos previstos: marca derivada em `app/static/img/`, renderização inline/templates conforme o asset, `app/static/js/app.js`, `app/static/css/style.css` e testes/manifests incrementais. Catálogo de diagramas por cenário e PDF são ferramentas didáticas distintas: esta mudança trata o Fluxo em tempo real, não redesenha os PDFs. Sem dependência, serviço externo, publicação ou alteração da Constituição. `material-apoio/` e AGENTS.md permanecem ignorados.

## 7. BDD — Dado / Quando / Então

1. **CA69-01 — Cor localizada.** Dada a referência limpa, quando exibir a marca horizontal no cabeçalho e login, então a dobra do “b” é verde semelhante à referência e as demais letras, proporção, dimensões e alinhamento permanecem preservados; desktop e Sicoob não mudam.
2. **CA69-02 — Inline/responsividade.** Dada página local ou sob prefixo proxy, quando carregar em desktop/tablet/celular, então marca com dobra verde e texto alternativo aparecem sem requisição adicional de asset, com no-store e sem recorte/deformação.
3. **CA70-01 — Raízes independentes.** Dada mesma tela/interação com duas chamadas do App em sequência, quando os dois cards aparecerem, então ambos têm seus dados reais, sem linha/aresta entre eles, independentemente da distância de tempo.
4. **CA70-02 — Cadeia real.** Dado endpoint A que efetivamente chama B e B chama C, quando os cards forem revelados, então somente A→B e B→C aparecem com direção correta e cada aresta corresponde aos parent_call_id capturados.
5. **CA70-03 — Irmãos.** Dado A que chama B e C, quando concluir em qualquer ordem, então mostrar A→B/A→C, sem B→C/C→B; outra raiz D fica separada. Validar o desenho e não somente atributos no DOM.
6. **CA70-04 — Repetição/erro.** Dadas tentativas com mesmo método/endpoint e IDs diferentes, incluindo recusa422, transporte sem resposta e HTTP200 com decisão NEGADO, quando renderizar, então não fundir tentativas nem inferir ligações/sucesso por rota/cor; manter somente pais reais e status corretos.
7. **CA70-05 — Chegada parcial.** Dado filho recebido antes do pai, pai ausente ou relação inválida, quando atualizar/paginar, então não inventar ligação nem travar; ao receber pai válido do mesmo contexto, desenhar a relação uma vez, somente após ambos serem revelados.
8. **CA70-06 — Geração/cadência.** Dadas atualizações concorrentes, troca de conta/interação/reset e movimento reduzido, quando revelar/limpar, então manter120ms visuais ou redução solicitada, sem retardar HTTP, sem linhas/timers residuais de geração anterior e sem ligar contextos distintos.
9. **CA70-07 — Geometria/acesso.** Dadas árvores profundas, irmãos, textos longos e redimensionamento/scroll nos viewports1920×1080,1366×768,1024×768,768×1024 e390×844, quando ler/navegar por teclado, então não cortar/sobrepor destinos/conectores, preservar fontes e foco/inspeção, e permitir identificar o pai por descrição acessível.
10. **CA70-08 — Inspeção isolada/contratos.** Dado Fluxo real de Pix/empréstimo/Sicoob, quando usar Ferramentas, histórico, inspeção ou ampliar JSON, então não acrescentar/substituir chamadas/arestas, não reexecutar APIs e preservar banco, envelopes e contratos.

## 8. Tarefas e gate SDD

- [x] **T-211** — Concluir CHG-22/23; inspecionar marca/referência/trace/CSS e especificar CHG-24 com bases sincronizadas, antes do código.
- [x] **T-212** — Receber aprovação explícita do usuário para este CHG antes de T-213…T-220 (AGENTS.md §1.4).
- [x] **T-213** — Preservar baseline/capturas e reproduzir árvores/raízes independentes sobre HTTP real.
- [x] **T-214** — Produzir/aplicar dobra verde localizada com asset limpo e renderização inline, mantendo dimensões.
- [x] **T-215** — Projetar/validar arestas exclusivamente por identidade pai→filho/contexto, incluindo casos parciais/inválidos.
- [x] **T-216** — Remover conector por adjacência e desenhar ramos direcionais com ciclo de vida/resize/scroll/foco/cadência preservados.
- [x] **T-217** — Validar dez BDD, referência visual, acessibilidade e geometria em viewports representativos; capturar comparação.
- [x] **T-218** — Executar regressão afetada Pix/empréstimos/Sicoob/Fluxo/inspeção/contratos/inline, sem reset de runtime ou sobrescrita de fixtures históricas.
- [x] **T-219** — Conferir integridade/privacidade/Constituição; sincronizar evidências e bases com resultados/limites reais.
- [x] **T-220** — Entregar localmente; sem commit/push/publicação nesta rodada.

Dependência: T-211 → aprovação T-212 → baseline T-213 → logo T-214 + arestas/renderização T-215/216 → BDD/regressão T-217/218 → evidências/entrega T-219/220. Aprovação registrada; implementação e validação locais concluídas.


## Registro de execução

Aprovação explícita “aprovo”, em26/12/2026, antes de alterações de aplicação. Baseline independente em artifacts/chg24-before. A dobra foi implementada como camada vetorial SVG localizada sobre o PNG original incorporado, preservando seus pixels e dimensões; não foi necessário editar a imagem raster ou introduzir dependência.


## Encerramento

T-211…T-220 concluídas.124 testes distintos aprovados na regressão afetada, incluindo os dez BDD; zero falhas/erros/pulos. [Relatório, capturas, comparação de pixels/fontes, integridade e limites](../../validation/chg24.md). PNG original e demais letras preservados por composição SVG localizada; marcadores externos duplicados substituídos por âncoras/setas direcionais, conservando os badges de status, largura/alinhamento dos cards e fontes. Sem mudança em contratos/SQLite/backend de negócio ou publicação.
