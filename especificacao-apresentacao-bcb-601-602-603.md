# Especificação da Apresentação — Simulador de App Bancário (Resoluções BCB nº 601, 602 e 603)

## 1. Objetivo Geral

Realizar uma apresentação interativa utilizando um **aplicativo bancário simulado** para demonstrar, na prática, a implementação das **Resoluções nº 601, 602 e 603 do Banco Central do Brasil (BCB)**.

O diferencial da demonstração é o formato **lado a lado**:
- **À esquerda:** moldura de smartphone com a interface clicável do aplicativo bancário (visão do cliente).
- **À direita:** painel técnico (**Raio-X da API**) exibindo, em tempo real a cada ação do apresentador, o *endpoint* chamado, o código de status HTTP e o JSON retornado — permitindo que o público técnico acompanhe o funcionamento por trás da interface.

### Restrições, Premissas e Stack Definida
- **Hospedagem:** toda a solução deverá rodar hospedada no **Google Colab**.
- **Stack técnica:** **FastAPI** (APIs REST versionadas `/api/v1/...` + servidor do frontend) + **HTML/CSS/JS** (interface visual fiel ao app) + **SQLite** (persistência e trilha de auditoria imutável de 5 anos).
- **Identidade visual fiel (telas de referência em `material-apoio/`):** o App Bancário Principal reproduzirá fielmente o visual e a navegação das telas do aplicativo **Banestes** (`login`, `home`, `menu` e `submenu-emprestimos`), substituindo integralmente nomes, agências, contas, saldos e transações reais por **dados 100% fictícios**.
- **Escopo atual:** simulação funcional dos fluxos e das telas de ponta a ponta. A lógica real e detalhada de avaliação de endividamento do cliente será definida em uma etapa posterior (nesta apresentação o comportamento será simulado de acordo com o perfil selecionado).

---

## 2. Estrutura Visual da Tela de Apresentação

1. **Área do Simulador (Esquerda):** moldura de smartphone com tela interativa.
2. **Barra de Gatilhos de Ofertas (Acima ou abaixo do smartphone):** conjunto de botões exclusivos do apresentador para disparar ofertas fictícias (ex.: *Consignado*, *Empréstimo CLT*, *Empréstimo Pessoal*, etc.) e demonstrar em tempo real o respeito às permissões do cliente.
3. **Painel Raio-X da API (Direita):** exibe dinamicamente, a cada clique no app ou nos botões de gatilho:
   - **Classificação/origem da chamada:** identificação explícita indicando se é uma **API Interna (do próprio banco)** ou uma **API Externa** (ex.: **Open Finance** ou **SCR — Sistema de Informações de Crédito do Banco Central**);
   - Método e *endpoint* acionado;
   - Código de retorno HTTP;
   - Payload/JSON retornado pela API.
4. **Fluxograma de Interação em Tempo Real (ao lado do Raio-X da API):** sempre que a **API Interna** interagir com uma **API Externa** (como *Open Finance* ou *SCR*), exibe automaticamente, ao lado do Raio-X da API, um **gráfico em blocos/quadrados no formato de fluxograma** ilustrando a comunicação em tempo real no momento em que o apresentador clica na opção (ex.: `App Bancário → API Interna → API Externa (Open Finance / SCR) → Retorno Consolidado`).

---

## 3. Fluxo Lógico da Apresentação (Passo a Passo)

### Etapa 1 — Área de Trabalho, Tela de Login (Banestes) e Seleção de Conta Fictícia
- Ao abrir a página pela primeira vez, é exibida a **área de trabalho simulada do smartphone** contendo **dois ícones de aplicativos bancários**:
  - **App Bancário Principal (Banestes):** aplicativo completo reproduzindo fielmente a identidade visual do Banestes com as Resoluções BCB nº 601, 602 e 603;
  - **Segundo App Bancário (Instituição Externa):** aplicativo simplificado com **uma única função** (contratação de empréstimo), utilizado para demonstrar o compartilhamento de dívidas via Open Finance.
- Ao clicar no ícone do **App Bancário Principal**, abre-se a **tela de Login fiel ao Banestes** (baseada em `0 - login-v2.jpg`), apresentando o card de boas-vindas com o botão **`Entrar`** e a opção **`Alterar conta`** no rodapé para alternar entre as **3 contas fictícias** (todas com nomes, agências e números de conta fictícios):
  1. **Devedor** *(ex.: Carlos Devedor)* — perfil com alto endividamento/superendividado;
  2. **Bom Pagador** *(ex.: Mariana Bom Pagador)* — perfil adimplente com crédito saudável;
  3. **Poupador** *(ex.: Pedro Poupador)* — perfil conservador com reserva financeira.
- O apresentador seleciona a conta desejada (via **`Alterar conta`** ou seletor inicial) e clica em **`Entrar`** para iniciar a demonstração.

---

### Etapa 2 — Consentimento de Ofertas (Resoluções BCB nº 602 e 603)
- Assim que o usuário entra no aplicativo, é exibida uma **única tela unificada** tratando das Resoluções 602 e 603, com linguagem clara e amigável. Exemplo de mensagem:
  > *"Caro cliente, em atendimento às Resoluções nº 602 e nº 603 do Banco Central, selecione abaixo quais tipos de ofertas você deseja receber (caso queira)..."*
- A tela lista todos os tipos de ofertas disponíveis (ex.: *Empréstimo Consignado*, *Empréstimo CLT*, *Crédito Pessoal*, *Antecipação de Crédito*, *Crédito Imobiliário*, *Financiamento de Veículos/Bens* e *Saque FGTS*) para que o usuário marque livremente o que aceita ou recusa receber.
- Ao final da mesma tela, há um **checkbox específico** para o usuário indicar se aceita ou não **receber ofertas de crédito no Pix**.
- **Tela/aviso de confirmação:** após o cliente salvar suas escolhas, o aplicativo exibe uma tela ou aviso orientando claramente o caminho para alterar suas preferências a qualquer momento (ex.: **Menu → Novidades → Preferências de Ofertas**).

---

### Etapa 3 — Tela Principal (Home) e Menu do Aplicativo (Fiel ao Banestes)
Após concluir o consentimento inicial, o usuário acessa a **Home fiel ao app Banestes** (baseada em `1 - home.jpg`), contendo:
- **Cabeçalho azul Banestes** com avatar circular verde (iniciais fictícias), nome/agência/conta fictícios, **ícone de sino** (exibindo notificações das ofertas disparadas na Etapa 5) e botão de sair;
- **Card sobreposto de Conta Corrente** com saldo fictício compatível com o perfil selecionado e botão de ocultar/exibir saldo;
- **Atalhos circulares rápidos:** `Pix`, `Transferir`, `Pagar` e `Recarga de celular`;
- **Banner promocional / destaque** (incluindo atalho visual para o **Painel de Dívidas — Res. 601**);
- **Lista de Transações Favoritas** com destinatários e valores 100% fictícios;
- **Botão circular azul flutuante (Menu)** no canto inferior direito, que abre a tela **Menu** (baseada em `2 - menu.jpg`):
  - Campo de busca (`O que está buscando?`);
  - Seção **`Novidades`** (com selo verde **`Novo`**): `Conta Global Banestes`, **`Painel de Dívidas`** *(Res. 601)* e **`Preferências de Ofertas`** *(Res. 602/603)*;
  - Seções expansíveis: `Pagamentos`, `Extratos`, `Cartões`, **`Empréstimos`**, `Investimentos`, `Seguros` e `Praticidade e vantagens`.

---

### Etapa 4 — Fluxo de Pix com Oferta Condicional de Crédito (Resoluções 602 e 603)
1. O usuário clica na opção **Pix** e digita uma chave Pix fictícia.
2. O aplicativo exibe os dados de identificação do destinatário para o cliente confirmar se é realmente a pessoa correta.
3. Na etapa de seleção da forma de pagamento, são exibidas as opções:
   - **Saldo da conta** (sempre disponível);
   - **Cartão de crédito (uso do limite no Pix)** — exibida/habilitada **somente caso o usuário tenha autorizado** o recebimento de ofertas de crédito no Pix na Etapa 2.

---

### Etapa 5 — Teste ao Vivo de Disparo de Ofertas (Controles do Apresentador)
- Utilizando os botões posicionados **acima ou abaixo do simulador do smartphone**, o apresentador dispara ofertas fictícias (*Consignado*, *Empréstimo CLT*, etc.).
- O comportamento segue rigorosamente as preferências definidas pelo cliente na Etapa 2:
  - **Oferta autorizada:** uma notificação é exibida na tela do smartphone simulado;
  - **Oferta negada:** o envio é bloqueado/recusado pelo motor de regras.
- Simultaneamente, o painel **Raio-X da API** (à direita) exibe o *endpoint* consultado, o status HTTP e o JSON de retorno para a audiência técnica.

---

### Etapa 6 — Painel de Dívidas, Open Finance e Consulta ao SCR (Resolução BCB nº 601)
1. Na tela principal, o usuário clica na opção especial **Painel de Dívidas**.
2. Antes de exibir os dados consolidados, o aplicativo solicita o **consentimento do usuário para conexão ao Open Finance**, explicando que o banco precisará acessar informações de outras instituições financeiras para montar o painel completo.
3. Após a conclusão do consentimento, o backend consulta e consolida múltiplas fontes de dados para montar os gráficos e indicadores do usuário:
   - **Dados internos** do próprio banco;
   - **API Externa — Open Finance:** obrigações e contratos de outras instituições financeiras;
   - **API Externa — SCR (Sistema de Informações de Crédito do Banco Central):** consulta complementar para compor a visão consolidada de crédito e endividamento do cliente.
4. No painel **Raio-X da API**, essas integrações são sinalizadas explicitamente como **APIs Externas** (*Open Finance* e *SCR*), exibindo os respectivos *endpoints*, códigos de status HTTP e JSONs retornados — acompanhados, ao lado, pelo **fluxograma em blocos em tempo real** ilustrando a comunicação entre a API Interna e as APIs Externas.
5. Com os dados consolidados, o aplicativo apresenta o **Painel de Dívidas** conforme os requisitos da Resolução 601, incluindo **gráficos, evolução do endividamento e resumo consolidado**.

---

### Etapa 7 — Simulação, Contratação de Empréstimos e Bloqueio por Superendividamento (Resolução BCB nº 601)
1. Dando sequência ao atendimento da Resolução 601, o usuário acessa **Menu → Empréstimos** (submenu fiel a `3 - submenu-emprestimos.jpg`), exibindo as modalidades:
   - Todas as opções;
   - Antecipação de crédito;
   - Consignado;
   - Empréstimo CLT;
   - Crédito imobiliário;
   - Crédito pessoal;
   - Financiamento de Veículos/Bens;
   - Saque FGTS.
2. O cliente seleciona uma modalidade para iniciar o fluxo completo de crédito:
   - **Se o cliente não estiver superendividado (ex.: perfil Bom Pagador / Poupador):** poderá percorrer todas as etapas do empréstimo:
     1. **Simular** o valor, prazo e condições;
     2. **Contratar (efetivar)** o empréstimo;
     3. **Visualizar as parcelas** do contrato efetivado.
   - **Se o cliente já estiver superendividado** (seja pelo perfil inicial *Devedor* ou ao tentar contratar novos empréstimos após atingir o limite simulado de endividamento): o aplicativo **impede a contratação de novos empréstimos**, exibindo uma justificativa amigável na tela e o respectivo status/motivo no JSON do painel **Raio-X da API**.
3. *(A regra real de cálculo que define se o cliente está ou não superendividado será incorporada em uma fase futura; nesta demonstração, o fluxo e o bloqueio são simulados).*

---

### Etapa 8 — Segundo App Bancário e Reflexo em Tempo Real via Open Finance (Fechamento da Resolução BCB nº 601)
1. O apresentador retorna à **área de trabalho do smartphone** e abre o **Segundo App Bancário (Instituição Externa)**, que possui uma **única função**: contratar um empréstimo.
2. O usuário contrata um empréstimo nesse segundo banco (com a chamada registrada em tempo real no **Raio-X da API**, identificada como **API Externa**).
3. Em seguida, o apresentador volta ao **App Bancário Principal** e demonstra dois impactos imediatos proporcionados pela integração externa:
   - **Atualização automática no Painel de Dívidas:** ao abrir o Painel de Dívidas, o app consulta novamente as **APIs Externas (Open Finance e SCR)** — devidamente sinalizadas no **Raio-X da API** — e o empréstimo recém-contratado na outra instituição já aparece refletido nos gráficos, no total consolidado e na evolução do endividamento.
   - **Proteção contra comprometimento de renda:** ao tentar contratar um novo empréstimo no App Bancário Principal que, somado à dívida recém-adquirida no outro banco, **comprometa a renda do cliente**, o aplicativo identifica o risco de superendividamento e **nega a contratação**, exibindo a justificativa na tela e o respectivo retorno JSON no **Raio-X da API**.

---

## 4. Rastreabilidade (Guarda de 5 Anos), Persistência e Integração entre Squads

### 4.1 Guarda de Evidências por 5 Anos (Trilha de Auditoria Imutável)
- Todas as ações regulatórias relevantes — consentimentos das Resoluções 602/603 (e alterações posteriores), consentimento Open Finance, consultas ao SCR, disparos/bloqueios de ofertas e simulações/contratações/recusas de empréstimos — devem gerar um **registro imutável (*append-only*)** em banco de dados **SQLite**.
- Cada registro de auditoria armazenado na tabela de evidências (ex.: `audit_evidencias`) contém:
  - `evidencia_id` (identificador único / UUID);
  - `correlation_id` (rastreabilidade ponta a ponta entre telas, APIs internas, APIs externas e demais squads);
  - `timestamp_utc` (data e hora em formato ISO-8601);
  - `retencao_ate` (calculado automaticamente como `timestamp_utc + 5 anos`, formalizando a política de guarda legal);
  - `politica_retencao` (ex.: `BCB_5_ANOS_IMUTAVEL`);
  - `hash_sha256` (hash de integridade do payload, comprovando não adulteração);
  - `origem_api` (`INTERNA`, `EXTERNA_OPEN_FINANCE`, `EXTERNA_SCR`, `EXTERNA_BANCO_B`).
- No **Raio-X da API**, todo retorno JSON inclui um bloco padrão `"auditoria"` exibindo `evidencia_id`, `correlation_id`, `retencao_ate` (5 anos) e `hash_sha256`.

### 4.2 Persistência em Banco de Dados (SQLite)
- A persistência principal da aplicação (contas fictícias, consentimentos, transações Pix, empréstimos internos/externos e trilha de auditoria de 5 anos) é realizada diretamente em **SQLite** (nativo do Python) dentro do Google Colab.
- Para evitar perda de dados caso a sessão do Colab reinicie, o arquivo de banco de dados (`.db`) pode ser armazenado no **Google Drive** montado no Colab.
- *(Opcional)* Os logs/evidências gravados no banco podem ser exportados ou espelhados sob demanda para o **Google Sheets** quando necessário, sem impactar a velocidade das interações durante a apresentação.

### 4.3 Integração com os Contratos dos Demais Squads
- **Endpoints versionados:** todas as rotas da API seguem versionamento explícito (ex.: `/api/v1/consentimentos`, `/api/v1/ofertas/validar`, `/api/v1/dividas/painel`, `/api/v1/emprestimos/simular`).
- **Envelope JSON padronizado:** as respostas seguem um contrato consistente contendo `meta` (`versao_contrato`, `correlation_id`, `origem_api`, `timestamp`), `dados` e `auditoria`.
- **Contratos formais (OpenAPI / JSON Schema):** o **FastAPI** com modelos **Pydantic** expõe automaticamente a especificação **`/openapi.json`**, facilitando o alinhamento e consumo pelos demais squads.
- **Camada de *Adapter*:** caso outros squads adotem nomenclaturas de campos específicas, uma camada fina de tradução (*Adapter/Mapper*) no backend adapta os contratos sem necessidade de alterar as telas do app ou a estrutura do banco de dados.
