# Fundamentação Regulatória, Melhores Práticas e Guia de Q&A para a Banca

> Material de apoio rápido para responder com segurança técnica, jurídica e de negócio a perguntas das áreas de **Risco de Crédito, Compliance, Jurídico, Produtos e TI** durante a apresentação.

---

## 1. Resumo das Resoluções BCB nº 601, 602 e 603

Aprovadas pelo Banco Central do Brasil em **23/10/2026**, atuam de forma **preventiva** contra o superendividamento ao longo de toda a jornada de crédito PF:

| Norma | Foco Principal | Pontos-Chave Aplicados no Simulador | Vigência |
| :--- | :--- | :--- | :---: |
| **Resolução BCB nº 601** | **Painel de Dívidas Consolidadas & Adequação (*Suitability*)** | Ambiente digital no app consolidando obrigações financeiras (dados internos + **Open Finance** + **SCR**), mostrando comprometimento mensal, gráficos de evolução, simulações claras de custo e alertas/bloqueios preventivos contra superendividamento. | 01/07/2027 |
| **Resolução BCB nº 602** | **Oferta Ativa de Crédito e Controle de Publicidade** | Mecanismo claro e granular de **opt-in / opt-out** por tipo de produto, transparência de onde alterar preferências no app e **proteção reforçada a vulneráveis** (vedação de oferta de endividamento adicional/"dinheiro novo", permitindo apenas melhora da condição financeira, como renegociação ou portabilidade). | 31/03/2027 |
| **Resolução BCB nº 603** | **Oferta de Crédito na Iniciação do Pix** | Exige **consentimento prévio e específico** para habilitar ofertas de crédito no Pix, garantindo recebimento integral ao recebedor e proteção contra crédito por impulso (prevê também trava mínima de reflexão de 24h após habilitação e vedação em Pix Agendado, Saque e Troco). | 01/07/2027 |

---

## 2. Fundamentação dos Parâmetros do Motor de Regras (`CHG-02`)

> **Ponto central de defesa:** As Resoluções BCB 601 e 602 **não engessam** um percentual único em lei — elas exigem que cada instituição estruture e documente sua própria política de vulnerabilidade e *suitability*. Por isso, adotamos **referências reconhecidas do mercado brasileiro e de legislações correlatas**, mantendo todos os limiares **parametrizáveis** na tabela `regras_motor_decisao` para calibração pela área de Risco de Crédito.

| Parâmetro no Motor | Valor Padrão | Origem Real (Mercado / Legislação Brasileira) |
| :--- | :---: | :--- |
| **`limite_saudavel_pct`** *(Vulnerabilidade BAIXA)* | `≤ 30,0%` da renda | Benchmark clássico de risco de crédito PF no varejo bancário brasileiro e referência do **Caderno de Educação Financeira do Banco Central** como faixa saudável de comprometimento mensal com dívidas. |
| **`limite_alerta_pct`** *(Vulnerabilidade MODERADA)* | `30,1% a 35,0%` | Zona prudencial de alerta: restringe a liberação apenas a linhas de menor custo/com garantia (ex.: *Consignado* e *Saque FGTS*), bloqueando linhas mais caras sem garantia. |
| **`limite_vulneravel_pct`** *(Vulnerabilidade ALTA)* | `> 35,0%` da renda | Baseado no teto legal da **margem consignável** (**Lei nº 10.820/2003**, atualizada pelas **Leis nº 14.431/2022 e 14.509/2022**) e teto prudencial amplamente adotado em políticas de crédito PF. |
| **`minimo_existencial_brl`** | `R$ 600,00` | Valor normativo vigente fixado pelo **Decreto nº 11.567/2023** (alterando o Decreto nº 11.150/2022), que regulamenta a **Lei do Superendividamento (Lei nº 14.181/2021)**. |
| **`atraso_scr_ativo`** | `> 30 dias` | Critério clássico de inadimplência/estresse financeiro via consulta ao **SCR (Sistema de Informações de Crédito do Banco Central)** e boas práticas da **Autorregulação Bancária FEBRABAN** contra oferta agressiva a públicos vulneráveis. |
| **`vedacao_dinheiro_novo_vulneravel`** | `true` | Regra direta da **Resolução BCB nº 602**: para clientes vulneráveis, vedar liberação de endividamento adicional e redirecionar para melhora da condição financeira (*Painel de Dívidas*, renegociação ou portabilidade). |

---

## 3. Perguntas Difíceis da Banca & Respostas "Na Ponta da Língua"

### Pergunta 1 (Risco de Crédito): *"De onde vocês tiraram 30% e 35%? Isso está escrito na Resolução 601?"*
> **Resposta pronta:**  
> *"Não — a Resolução 601 exige que cada banco defina e documente seus próprios critérios de comprometimento de renda, vulnerabilidade e suitability. Usamos **30%** (referência de boas práticas de risco PF e do Caderno de Educação Financeira do BCB) e **35%** (referência legal da margem consignável — Lei 10.820/2003 atualizada pelas Leis 14.431 e 14.509/2022) como parâmetros iniciais de mercado. E o mais importante: na nossa arquitetura esses cortes **não estão fixos no código** — ficam parametrizados na tabela `regras_motor_decisao` e expostos em `GET /api/v1/motor/regras` para calibração direta pela área de Risco."*

---

### Pergunta 2 (Jurídico / Compliance): *"Por que R$ 600,00 de mínimo existencial? O STF não permite análise caso a caso?"*
> **Resposta pronta:**  
> *"Exatamente. Os **R$ 600,00** são o piso normativo oficial vigente pelo **Decreto nº 11.567/2023** (Lei do Superendividamento nº 14.181/2021), ideal como trava objetiva mínima no motor automatizado. Como o parâmetro é configurável no banco, o banco pode facilmente ajustar o piso por faixa ou combinar com regras mais protetivas conforme orientação do Jurídico e entendimentos judiciais."*

---

### Pergunta 3 (Compliance — Res. 602): *"Um cliente classificado como vulnerável nunca pode receber nenhuma oferta?"*
> **Resposta pronta:**  
> *"Pela Resolução 602, ele **não** pode receber oferta ativa voltada a gerar endividamento adicional ('dinheiro novo'). Ofertas ativas para esse público dependem de autorização prévia/específica e só podem ter como finalidade **melhorar a situação financeira do cliente** — como renegociação ou portabilidade para juros menores. Por isso, no nosso motor de regras, quando o `Carlos Devedor` (ou a `Mariana` após o empréstimo no banco externo) recebe `flag_vulnerabilidade = ALTA`, novas contratações são bloqueadas e o app recomenda o **Painel de Dívidas / Renegociação**."*

---

### Pergunta 4 (Produtos / Pix — Res. 603): *"A Resolução 603 fala em trava de 24 horas para crédito no Pix. Como vocês trataram isso?"*
> **Resposta pronta:**  
> *"Sim, a Resolução 603 exige consentimento específico prévio e um intervalo mínimo de **24 horas** de reflexão entre a habilitação e a primeira oferta/contratação de crédito no Pix (além de vedar em Pix Agendado, Saque e Troco). Na demonstração ao vivo, mantemos o consentimento explícito controlando a exibição do cartão no Pix sem travar o apresentador por 24 horas reais — e deixamos o registro de `timestamp_utc` pronto na trilha de auditoria para aplicar a regra de carência de 24h em produção."*

---

### Pergunta 5 (Auditoria / Compliance): *"Como vocês garantem a guarda de evidências por 5 anos?"*
> **Resposta pronta:**  
> *"Toda ação regulatória (consentimento 602/603, alteração de preferência, consentimento Open Finance, consulta ao SCR, disparo/bloqueio de oferta e decisão do motor de crédito) grava um registro **imutável (append-only)** na tabela `audit_evidencias` com `evidencia_id` (UUID), `correlation_id`, `timestamp_utc`, **`retencao_ate = +5 anos`** e **`hash_sha256`** para prova de integridade. No protótipo no Colab isso roda em SQLite; em produção, o mesmo contrato se conecta a storage imutável WORM (ex.: Object Lock / banco particionado com política de retenção de 5 anos)."*

---

### Pergunta 6 (TI / Arquitetura): *"Como essa solução conversa com os contratos dos demais squads?"*
> **Resposta pronta:**  
> *"Todas as APIs já nascem versionadas (`/api/v1/...`), tipadas com Pydantic e documentadas automaticamente em **OpenAPI 3.0 (`/openapi.json`)**, com envelope JSON padronizado (`meta`, `dados`, `motor_decisao`, `chamadas_externas`, `auditoria`) e **`correlation_id`** trafegando de ponta a ponta. Além disso, prevemos uma camada fina de **Adapter/Mapper** na borda da API para traduzir eventuais nomes de campos distintos de outros squads sem acoplar interface ou banco."*

---

### Pergunta 7 (Engenharia / Banca): *"Por que adotaram SDD e Angular Conventional Commits em um desafio curto?"*
> **Resposta pronta:**  
> *"Em temas regulatórios como BCB 601/602/603, rastreabilidade é tudo. Com **SDD (Spec-Driven Development)**, cada tela, regra do motor e endpoint nasce de um artefato validado (`Constitution → Spec → Plan → Contracts → Tasks → Changes`), facilitando o alinhamento com as áreas antes da codificação. E com **Git + Angular Conventional Commits**, o histórico do repositório comprova a evolução limpa de cada artefato e entrega — já deixando a base pronta para handoff aos squads de produção."*
