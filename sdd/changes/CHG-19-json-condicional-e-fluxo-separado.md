# CHG-19 — Request/Response condicionais e Fluxo com chamadas destacadas

Data: 26/12/2026 · Estado: **implementado e validado localmente**.

Autorização registrada antes do código: **“Aprovado.”**, após apresentação deste CHG e definição de GET sem corpo. T-163 concluída; implementação autorizada dentro do escopo descrito.

Solicitação: Request e Response aparecem somente quando houver uma chamada pertinente; refazer o destaque de cada ação no Fluxo conforme a referência privada `material-apoio/fluxo-separado.png`. A imagem foi inspecionada visualmente, sem copiá-la para o aplicativo ou para arquivos versionáveis.

**Definição explícita do usuário:** para GET sem corpo JSON, **“Ocultar o Request sem corpo”**. Escopo aprovado posteriormente por “Aprovado.”.

## 1. Diagnóstico e referência visual

- O HTML atual renderiza ambos os cards desde a abertura, com `{}` e botões desabilitados. `selectedHTTP` começa null; o CHG-16 compacta os corpos vazios, mas não oculta os cards.
- `showHTTP` recebe o snapshot selecionado e renderiza as duas seções sem uma política independente de presença do corpo. Seleção pelo histórico ou pelo Fluxo reutiliza essa função.
- As consultas técnicas de inicialização não selecionam automaticamente uma chamada no Raio-X. Elas não deverão fazer aparecer os cards na abertura.
- No reset atual, a sessão muda e o Fluxo é limpo, mas a seleção anterior do Raio-X não é explicitamente invalidada. Este CHG deve voltar ao estado inicial dos cards ao concluir o reset, sem apagar evidências persistidas.
- O Fluxo atual junta método, endpoint, status e duração em `.flow-description`. O título já mostra origem → destino, e os registros possuem identidade/pai/ordem de início reais.
- A imagem separa visualmente cada chamada: **título origem → destino**, **badge azul de método + endpoint legível**, **badge de status e badge de duração com relógio**, sobre card verde muito claro quando a chamada foi concluída com sucesso. Círculos verdes com check e linha vertical conectam os cards. Os cards ficam alinhados no mesmo eixo.

A imagem é uma referência da hierarquia/composição, não uma instrução para ampliar a interface pela escala do recorte. Preservar fontes e encaixe do CHG-18; não acrescentar imagens remotas ou reduzir letras para acomodar os campos.

## 2. Requisitos

### RF-61 / CA-61 — Exibição independente por chamada e presença de corpo

1. **Abertura ou nova sessão:** ocultar completamente os dois cards, inclusive cabeçalhos, corpos e controles de ampliação, enquanto nenhuma chamada estiver selecionada para inspeção. Não reservar altura/margens de cards ocultos. Manter título do Raio-X, endpoint em espera e acesso ao histórico.
2. **Request:** mostrar somente se a chamada selecionada efetivamente enviou corpo. GET sem corpo permanece oculto, mesmo com parâmetros no endpoint. Não deduzir presença apenas pelo método: um POST sem corpo também fica sem card Request. A barra de endpoint continua expondo path/query.
3. **Response:** mostrar somente se houve corpo de resposta capturado para a chamada selecionada. Uma resposta sem corpo, como 204, não cria um card artificial. Ausência de resposta por pendência/falha de transporte não equivale a JSON retornado pelo servidor; preservar os avisos existentes sem fabricar resposta/status.
4. **Ausência ≠ JSON vazio:** `{}`, `[]`, string vazia/whitespace ou `null` JSON explicitamente transmitidos são corpos presentes quando a captura comprova isso. Preservar o payload e a compactação de uma linha do CHG-16 para JSONs visualmente vazios. `false` e `0` são valores presentes, não ausência. Usar sinalização de presença capturada, sem decidir por truthiness ou apenas pelo número de chaves.
5. **Seleção estável:** a política se aplica à chamada selecionada no Raio-X, inclusive ao escolher snapshots no histórico ou cards concluídos no Fluxo. Navegação local/Ferramentas não deverá apagar arbitrariamente uma inspeção válida; as regras de seleção já existentes continuam vigentes. A presença de uma chamada no Fluxo ainda pendente não exige criar uma nova modalidade de inspeção de chamadas sem resposta.
6. **Reset:** após reset bem-sucedido, invalidar seleção antiga e ocultar ambos os cards; operações/respostas atrasadas da sessão anterior não podem reexibi-los. Reset cancelado ou recusado preserva a seleção. Não apagar auditoria ou histórico por causa dessa política visual.
7. **Acessibilidade:** card oculto e seu botão não aparecem visualmente nem na navegação por teclado. Quando reaparecer, manter os rótulos e a ampliação íntegra; se uma mudança de seleção ocultar o controle focado, devolver foco a um controle visível pertinente. Histórico e inspeção continuam sem replay.

Este requisito supera o estado inicial com duas linhas vazias dos CHG-16/18. A regra de uma linha continua válida **quando existir corpo JSON capturado e visualmente vazio**, não como placeholder de ausência.

### RF-62 / CA-62 — Um card estruturado por chamada HTTP real

- Cada card representa exatamente uma chamada HTTP capturada na interação atual, com call_id e parent_call_id preservados. Não agrupar chamadas distintas nem acrescentar cards de navegação local, auditoria, Medallion ou nós do motor.
- Seguir a imagem com três regiões: (1) título **origem → destino**, (2) **método em badge azul + endpoint**, (3) **status HTTP em badge próprio + duração em badge azul claro com ícone de relógio**. Permitir quebras de linha responsivas sem reticências que escondam partes do endpoint.
- Cards alinhados no mesmo eixo e separados por respiro consistente; marcador circular externo e conector vertical contínuo entre chamadas. Retirar somente o recuo visual progressivo que comprime chamadas profundas. A relação pai/filho continua nos dados e na ordem real de apresentação, expressa também por origem/destino.
- Usar fundo verde muito claro, borda verde suave e check para sucesso HTTP, conforme a imagem. Diferenciar pendência e erro com texto/ícone e paleta adequada; não depender somente de cor.
- Status e duração vêm dos registros reais: exibir, por exemplo, `200 OK`, `201 Created`, `403 Forbidden` ou `422 Unprocessable Content` conforme a chamada. Sem resposta HTTP, não exibir 200 ou duração inventada; usar estado textual e “—” quando a duração não estiver disponível. Os 66/17/19ms da imagem não são valores fixos do aplicativo.
- HTTP 200 com avaliação financeira NEGADO continua mostrando o status HTTP verdadeiro e a indicação separada **Decisão NEGADO**. Não confundir sucesso do transporte com aprovação de empréstimo.
- Manter clique e Enter/Espaço para inspecionar a chamada concluída sem nova requisição. Preservar foco/hover visíveis; atualização de status deve conservar a identidade do card e o foco.
- Manter os 120ms de revelação em cadeia, cancelamento de interações antigas, tratamento de resposta tardia e suporte a movimento reduzido. Ferramentas/JSON/documentação/histórico continuam sem substituir o Fluxo da interação do simulador.

### RNF-28 — Fidelidade visual com legibilidade e adaptação

Preservar família, tamanhos de fonte e alturas de linha de leitura vigentes do CHG-18, sem zoom/escala. Adicionar hierarquia por estrutura, badges, peso/contraste, bordas e espaçamentos; não diminuir fontes existentes. Usar SVG inline para método/status/relógio e os recursos locais já autorizados. Manter três/duas/uma coluna, desktop sem scroll externo na matriz do CHG-18 e rolagem interna do Fluxo/JSON para conteúdo extenso. Cards com textos longos podem crescer internamente na lista; não comprimir o texto para caber toda a cadeia simultaneamente.

## 3. Plano técnico e limites de escopo

1. Guardar referência independente de HTML/CSS/JS, screenshots e contratos/DDL antes da implementação. Registrar manifesto incremental dos assets alterados; manter fixtures históricas.
2. Delimitar os dois cards com seletores estáveis e estado `hidden` inicial. Centralizar a decisão de visibilidade para a chamada selecionada e a presença capturada de cada corpo, incluindo seleção pelo histórico/Fluxo e reset.
3. Separar no estado local a presença de corpo do seu conteúdo. Ler a presença efetivamente enviada/recebida no cliente; preservar/normalizar os snapshots existentes do trace sem inventar metadados de rede. Metadados auxiliares de apresentação, se necessários, ficam no frontend, não em novas colunas ou contratos REST. Não alterar GET para enviar body nem introduzir chamadas adicionais para decidir visibilidade.
4. Preservar tratamento de erros, payloads e os envelopes da aplicação. Se a captura precisar distinguir resposta sem corpo de JSON explícito, adaptar a leitura sem mudar as regras de negócio ou apresentar um erro local como resposta externa real. Respostas sem corpo usadas em fixtures são casos de apresentação, não autorização para criar endpoints novos.
5. Renderizar os campos estruturados do Fluxo a partir de `call.metodo`, `call.endpoint`, `call.status_http`, `call.duracao_ms`, serviços e estado já capturados. Manter a modelagem da árvore/identidades; alterar apenas composição e recuo visual. Reutilizar o mapa de descrições HTTP existente, sem fixar status/tempos da imagem.
6. Escapar textos vindos dos dados, manter role/teclado/rótulos acessíveis e atualizar os elementos existentes durante a conclusão de chamadas. Não injetar conteúdo de request/response diretamente como HTML de card.
7. Ajustar CSS para badges, ícones, alinhamento e conectores, mantendo os limites de altura e breakpoints do CHG-18. Card oculto não reserva espaço. As alterações esperadas restringem-se a template, JS/CSS de apresentação e testes.
8. Atualizar somente expectativas superadas sobre cards iniciais visíveis, corpo ausente, markup/recuo do Fluxo e hashes dos assets. Preservar testes de conteúdo, presença de cada chamada, decisões financeiras, cadência, fonte, foco, histórico, viewport e integridade.

**Fora do escopo:** novo backend/microserviço/banco, mudança de endpoints/envelopes/status financeiros, nova árvore de decisão, coleta real de dados, remoção de auditoria/histórico, animação com atraso artificial no HTTP ou alteração do PDF de cenários. Nenhuma mudança na Constituição ou instalação de dependências.

## 4. BDD — Dado / Quando / Então

1. **CA61-01 — Inicialização.** Dado uma nova abertura com consultas técnicas de bootstrap concluídas, quando nenhum snapshot estiver selecionado, então Request/Response e seus controles ficam ocultos, sem altura reservada, mantendo endpoint em espera e histórico acessível; nenhuma auditoria regulatória é criada pela abertura.
2. **CA61-02 — GET sem corpo.** Dado um GET real sem corpo e com retorno JSON, quando a chamada for selecionada, então Request fica oculto, Response mostra o JSON completo e endpoint/query permanecem consultáveis.
3. **CA61-03 — Corpos presentes.** Dado uma chamada com corpo enviado e recebido, inclusive erro HTTP com JSON, quando selecionar a chamada, então ambos os cards aparecem e podem ser ampliados integralmente; tamanho de fonte e payload são preservados.
4. **CA61-04 — Ausência e vazio.** Dado snapshots com ausência de corpo, JSON vazio explícito, false e zero, quando alternar a seleção, então ausência oculta somente o respectivo card, JSON vazio presente ocupa uma linha e false/zero permanecem presentes; resposta sem corpo/sem HTTP não é fabricada como JSON retornado.
5. **CA61-05 — Reset e respostas tardias.** Dado uma inspeção existente e operações em andamento, quando confirmar reset com sucesso, então ambos os cards voltam a ocultos e nenhuma resposta antiga os reabre; cancelar ou falhar o reset preserva a inspeção. Evidências persistidas permanecem guardadas.
6. **CA61-06 — Histórico, foco e isolamento.** Dado chamadas com e sem corpo no histórico/Fluxo, quando selecionar snapshots, abrir/fechar popups e navegar por teclado, então a visibilidade acompanha o snapshot, controles ocultos não recebem foco e não há replay nem substituição da interação atual do Fluxo.
7. **CA62-01 — Composição fiel.** Dado uma cadeia HTTP real concluída, quando renderizá-la, então cada chamada tem card alinhado com origem → destino, método/endpoint, badges de status/duração e marcador/conector conforme a imagem; os campos exibidos correspondem ao evento real e todos os call_ids/pais permanecem preservados.
8. **CA62-02 — Estados verdadeiros.** Dado chamadas pendentes, sucesso, erro 403/422, falha de transporte e HTTP200 com NEGADO, quando seus estados atualizarem, então ícones/textos/cores distinguem os estados, não há status/tempo inventado e a negativa financeira continua separada do resultado HTTP; o card mantém identidade/foco.
9. **CA62-03 — Cadeia e interação.** Dado duas interações sucessivas e movimento reduzido, quando chegarem eventos e respostas fora de ordem, então continuam a cadência de 120ms, cancelamento da geração anterior e ordenação pai/filho; não são acrescentados cards locais/regulatórios e inspeção/Ferramentas não reexecutam ou substituem a interação.
10. **CA62-04 — Responsividade, segurança e regressão.** Dado viewports da matriz abaixo e textos/endpoints longos, quando redimensionar e alcançar a última chamada, então fontes permanecem legíveis/sem redução, badges e controles não se sobrepõem, endpoint completo é acessível, desktop continua sem scroll externo e fallback é alcançável; conteúdo malicioso permanece texto inerte, recursos são inline/no-store e contratos/DDL/jornadas financeiras permanecem equivalentes.

## 5. Matriz visual e evidências

Desktop: 1920×1080, 1920×950, 1920×900, 1536×740 e 1366×740 CSS. Responsividade: 1280×720, 1024×768, 768×1024, 390×844 e 360×800, mais limites 850/851 e 1365/1366px. Referência principal do usuário: monitor de 24 polegadas, 1920×1080/escala100%/zoom100%; monitor de 20 polegadas terá teste manual posterior sem presumir resolução. Comparar fontes/encaixe do CHG-18 e inspecionar capturas com conteúdo real fictício.

Testar abertura, GET, POST, erro JSON, ausência de corpo, JSON vazio presente, seleção de histórico, reset, cadeia longa e estados em andamento/erro. Comparar estrutura visual com a imagem privada sem copiá-la, incorporar textos pessoais ou declarar que o recorte foi reproduzido em escala literal. Registrar resultados locais e distinguir proxy reproduzido de Google Colab real.

## 6. Impacto em contratos, dados e privacidade

Sem nova rota, campo público obrigatório, status, schema de negócio, tabela, migração, regra financeira ou política de retenção. O envelope JSON pode continuar completo; a visibilidade dos cards não determina o conteúdo da API. Metadados auxiliares de presença no estado frontend não são mudanças de REST/SQLite. A seleção não faz nova chamada para obter o corpo já capturado. Bootstrap/inspeções mantêm as regras existentes de auditoria técnica/regulatória.

Conservar OpenAPI3.0.3, fluxos entre serviços, auditoria de cinco anos, CSS/JS/SVG/imagens inline, no-store e fetch relativo. Não copiar/versionar `material-apoio/fluxo-separado.png` nem AGENTS.md. Nenhuma imagem de apoio é necessária no produto final. Constituição intocada. Execução local, sem commit/push nesta rodada; quando versionado posteriormente, separar docs(sdd), feat(ui)/style(ui) e test(sdd).

## 7. Tarefas e rastreabilidade

- [x] **T-162** — Inspecionar imagem/código, esclarecer GET sem corpo e sincronizar CHG-19/README/Spec/Plan/Contracts/Tasks antes da implementação. RF-61/62; RNF-28.
- [x] **T-163** — Aprovação explícita “Aprovado.” registrada antes de modificar aplicação/testes. Depende de T-162.
- [x] **T-164** — Preservar baseline de assets/contratos/DDL e inventariar os pontos de seleção/presença/reset. Depende de T-163.
- [x] **T-165** — Implementar visibilidade independente por presença capturada, estado inicial/reset e seleção histórica, mantendo foco e conteúdo. CA61-01…06.
- [x] **T-166** — Separar markup/dados de título, método/endpoint, status, duração e decisão no Fluxo, preservando eventos/identidades/estado. CA62-01…03.
- [x] **T-167** — Aplicar cards/badges/conectores conforme a imagem, responsivos e sem reduzir fontes. RNF-28; CA62-04.
- [x] **T-168** — Atualizar expectativas superadas/manifestos e validar dez BDD, regressão afetada, viewport, contratos/DDL e segurança de conteúdo. CA-61/62.
- [x] **T-169** — Inspecionar capturas, comparar hierarquia visual e fontes, registrar medições e limites reais. RNF-28.
- [x] **T-170** — Sincronizar resultados SDD/evidências, conferir Constituição/privacidade e entregar localmente.

Dependências: T-162 → T-163 → T-164 → T-165/T-166/T-167 → T-168 → T-169 → T-170. Proposta aprovada antes de alterar aplicação/testes; execução local concluída com 109 testes distintos aprovados no consolidado, incluindo dez BDD. Evidências e limites em [validation/chg19.md](../../validation/chg19.md). As verificações anteriores do CHG-18 permanecem como baseline histórica.
