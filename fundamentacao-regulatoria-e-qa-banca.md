# Fundamentação Regulatória, Melhores Práticas e Guia de Q&A para a Banca

> Material de apoio rápido para responder com segurança técnica, jurídica e de negócio a perguntas das áreas de **Risco de Crédito, Compliance, Jurídico, Produtos e TI** durante a apresentação.

---

## 1. Resumo das Resoluções BCB nº 601, 602 e 603

Aprovadas pelo Banco Central do Brasil em **23/10/2026**, atuam de forma **preventiva** contra o superendividamento ao longo de toda a jornada de crédito PF:

| Norma | Foco Principal | Pontos-Chave Aplicados no Simulador | Vigência |
| :--- | :--- | :--- | :---: |
| **Resolução BCB nº 601** | **Painel de Dívidas Consolidadas & Adequação (*Suitability*)** | Ambiente digital no app consolidando obrigações financeiras (dados internos + **Open Finance** + **SCR**), mostrando comprometimento mensal, gráficos de evolução, simulações claras de custo e alertas contra superendividamento. A norma pede alerta, não bloqueio. | 01/07/2027 |
| **Resolução BCB nº 602** | **Oferta Ativa de Crédito e Controle de Publicidade** | Mecanismo claro e granular de **opt-in / opt-out** por tipo de produto, transparência de onde alterar preferências no app e **proteção reforçada a vulneráveis** (vedação de oferta de endividamento adicional/"dinheiro novo", permitindo apenas melhora da condição financeira, como renegociação ou portabilidade). | 31/03/2027 |
| **Resolução BCB nº 603** | **Oferta de Crédito na Iniciação do Pix** | Exige **consentimento prévio e específico** para habilitar ofertas de crédito no Pix, garantindo recebimento integral ao recebedor e proteção contra crédito por impulso (prevê também trava mínima de reflexão de 24h após habilitação e vedação em Pix Agendado, Saque e Troco). | 01/07/2027 |

---

## 2. Fundamentação dos Parâmetros do Motor de Regras (`CHG-02`)

> **Ponto central de defesa:** parte dos limites está escrita na norma e não é negociável: alerta aos **40%** da capacidade de pagamento (601, art. 7º, IV), **3 faturas em 6 meses** no rotativo ou parceladas e **90 dias** de atraso (602, art. 6º, parágrafo único). O restante (renda mínima, idade, *suitability*) cada instituição define e documenta. Todos ficam na tabela `parametros_regras`, que marca o que é `NORMA` e o que é `PROVISORIO`. As faixas de 30% e 35% abaixo são só o **nível de risco do Painel**; não definem quem é vulnerável pela 602.

| Parâmetro no Motor | Valor Padrão | Origem Real (Mercado / Legislação Brasileira) |
| :--- | :---: | :--- |
| **`limite_saudavel_pct`** *(nível de risco BAIXO no Painel)* | `≤ 30,0%` da renda | Benchmark clássico de risco de crédito PF no varejo bancário brasileiro e referência do **Caderno de Educação Financeira do Banco Central** como faixa saudável de comprometimento mensal com dívidas. |
| **`limite_alerta_pct`** *(nível de risco MODERADO no Painel)* | `30,1% a 35,0%` | Zona prudencial de alerta: restringe a liberação apenas a linhas de menor custo/com garantia (ex.: *Consignado* e *Saque FGTS*), bloqueando linhas mais caras sem garantia. |
| **`limite_vulneravel_pct`** *(nível de risco ALTO no Painel)* | `> 35,0%` da renda | Baseado no teto legal da **margem consignável** (**Lei nº 10.820/2003**, atualizada pelas **Leis nº 14.431/2022 e 14.509/2022**) e teto prudencial amplamente adotado em políticas de crédito PF. |
| **`minimo_existencial_brl`** | `R$ 600,00` | Valor normativo vigente fixado pelo **Decreto nº 11.567/2023** (alterando o Decreto nº 11.150/2022), que regulamenta a **Lei do Superendividamento (Lei nº 14.181/2021)**. |
| **`atraso_scr_ativo`** | `> 30 dias` | Critério clássico de inadimplência/estresse financeiro via consulta ao **SCR (Sistema de Informações de Crédito do Banco Central)** e boas práticas da **Autorregulação Bancária FEBRABAN** contra oferta agressiva a públicos vulneráveis. |
| **`vedacao_dinheiro_novo_vulneravel`** | `true` | Regra direta da **Resolução BCB nº 602**: para clientes vulneráveis, vedar liberação de endividamento adicional e redirecionar para melhora da condição financeira (*Painel de Dívidas*, renegociação ou portabilidade). |

---

## 3. Perguntas Difíceis da Banca & Respostas "Na Ponta da Língua"

### Pergunta 1 (Risco de Crédito): *"De onde vocês tiraram 30% e 35%? Isso está escrito na Resolução 601?"*
> **Resposta pronta:**  
> *"Não. O percentual que está na 601 é o de **40%**, que dispara o alerta (art. 7º, IV), e ele está no sistema como regra da norma. Para o nível de risco exibido no Painel, usamos **30%** (referência de boas práticas de risco PF e do Caderno de Educação Financeira do BCB) e **35%** (referência legal da margem consignável — Lei 10.820/2003 atualizada pelas Leis 14.431 e 14.509/2022) como parâmetros iniciais de mercado. E o mais importante: na nossa arquitetura os limites da norma ficam na tabela `parametros_regras`, visível em `GET /api/v1/demo/regras`, e os provisórios esperam o aval de Riscos."*

---

### Pergunta 2 (Jurídico / Compliance): *"Por que R$ 600,00 de mínimo existencial? O STF não permite análise caso a caso?"*
> **Resposta pronta:**  
> *"Exatamente. Os **R$ 600,00** são o piso normativo oficial vigente pelo **Decreto nº 11.567/2023** (Lei do Superendividamento nº 14.181/2021), ideal como trava objetiva mínima no motor automatizado. Como o parâmetro é configurável no banco, o banco pode facilmente ajustar o piso por faixa ou combinar com regras mais protetivas conforme orientação do Jurídico e entendimentos judiciais."*

---

### Pergunta 3 (Compliance — Res. 602): *"Um cliente classificado como vulnerável nunca pode receber nenhuma oferta?"*
> **Resposta pronta:**  
> *"Pela Resolução 602, ele **não** pode receber oferta ativa voltada a gerar endividamento adicional ('dinheiro novo'). Ofertas ativas para esse público dependem de autorização prévia/específica e só podem ter como finalidade **melhorar a situação financeira do cliente** — como renegociação ou portabilidade para juros menores. Por isso, no nosso motor de regras, quando o `Carlos Devedor` é classificado como vulnerável pelos quatro critérios do art. 6º, o banco deixa de **oferecer** crédito novo a ele. Se ele procurar o crédito por conta própria, não é bloqueado: vê a simulação e os alertas e decide."*

---

### Pergunta 4 (Produtos / Pix — Res. 603): *"A Resolução 603 fala em trava de 24 horas para crédito no Pix. Como vocês trataram isso?"*
> **Resposta pronta:**  
> *"Sim, a Resolução 603 exige consentimento específico prévio e um intervalo mínimo de **24 horas** de reflexão entre a habilitação e a primeira oferta/contratação de crédito no Pix (além de vedar em Pix Agendado, Saque e Troco). No simulador a espera é real: o cartão no Pix fica bloqueado até completar 24 horas no relógio da demonstração, que avança pelo menu **Opções**. A trilha guarda a data simulada e também a hora real da gravação."*

---

### Pergunta 5 (Auditoria / Compliance): *"Como vocês garantem a guarda de evidências por 5 anos?"*
> **Resposta pronta:**  
> *"Toda ação regulatória (consentimento 602/603, alteração de preferência, consentimento Open Finance, consulta ao SCR, disparo/bloqueio de oferta e decisão do motor de crédito) grava um registro **imutável (append-only)** na tabela do seu assunto (`consentimentos_ofertas`, `autorizacoes_servicos_externos`, `evidencias_painel_dividas`, `decisoes_oferta`, `devolucoes_pix`) com `evidencia_id` (UUID), `ocorrido_em`, `registrado_em` (hora real), **`retencao_ate = +5 anos`** e **`hash_sha256`** para prova de integridade. No protótipo no Colab isso roda em SQLite; em produção, o mesmo contrato se conecta a storage imutável WORM (ex.: Object Lock / banco particionado com política de retenção de 5 anos)."*

---

### Pergunta 6 (TI / Arquitetura): *"Como essa solução conversa com os contratos dos demais squads?"*
> **Resposta pronta:**  
> *"Todas as APIs já nascem versionadas (`/api/v1/...`), tipadas com Pydantic e documentadas automaticamente em **OpenAPI 3.0 (`/openapi.json`)**, com envelope JSON padronizado (`dados`, `erro`, `meta`) e **`correlation_id`** trafegando de ponta a ponta. Além disso, prevemos uma camada fina de **Adapter/Mapper** na borda da API para traduzir eventuais nomes de campos distintos de outros squads sem acoplar interface ou banco."*

---

### Pergunta 7 (Engenharia / Banca): *"Por que adotaram SDD e Angular Conventional Commits em um desafio curto?"*
> **Resposta pronta:**  
> *"Em temas regulatórios como BCB 601/602/603, rastreabilidade é tudo. Com **SDD (Spec-Driven Development)**, cada tela, regra do motor e endpoint nasce de um artefato validado (`Constitution → Spec → Plan → Contracts → Tasks → Changes`), facilitando o alinhamento com as áreas antes da codificação. E com **Git + Angular Conventional Commits**, o histórico do repositório comprova a evolução limpa de cada artefato e entrega — já deixando a base pronta para handoff aos squads de produção."*
