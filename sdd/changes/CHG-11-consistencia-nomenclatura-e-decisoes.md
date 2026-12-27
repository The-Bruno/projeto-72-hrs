# CHG-11 — Consistência de nomenclatura e decisões de empréstimos

Data: 25/12/2026 · Estado: **aprovado explicitamente pelo usuário por “Aprovo”; implementado e validado localmente; sem commit/push**.

Aprovação T-98 registrada em 25/12/2026 antes de qualquer alteração de código desta revisão. Escopo: seções 3 a 7 deste documento, execução local sem commit/push.

## 1. Objetivo e origem

Corrigir os problemas discutidos pelo usuário: nomes internos `credito` para rotas `/emprestimos` e recusa de uma simulação por HTTP 403. Expandir a revisão para inconsistências equivalentes comprovadas nos módulos relacionados, com nomes que revelem a operação e separação entre resultado financeiro e execução HTTP.

O usuário concordou com a direção e solicitou revisão/correção. Este documento torna o conjunto adicional concreto para revisão conforme AGENTS.md §1.4. Não considerar essa revisão estática como teste de execução, aceite de áreas ou correção já implementada. Constituição preservada; entrega local, sem commit/push nesta rodada.

## 2. Achados comprovados no código atual

| ID / prioridade | Evidência | Problema e correção proposta |
| --- | --- | --- |
| REV-01 / alta | `app/api/routers/credito.py:9`, `app/services/application.py:25`, `app/services/credito.py`, `app/repositories/credito.py` | A rota pública usa empréstimos e as camadas usam crédito. Alinhar módulos e atributo do serviço a `emprestimos`, sem renomear conceitos realmente mais amplos como política de crédito, modalidades ou consumidor `MOTOR_CREDITO_RISCO`. |
| REV-02 / alta | `app/services/credito.py:28/33`, `app/engine/decision.py:37/45/57` | Uma avaliação financeira concluída é representada como erro HTTP 403/422. Em simular, retornar 200 com decisão explícita, inclusive negativa. Preservar erros reais de acesso, entrada, contexto e infraestrutura. |
| REV-03 / alta | `app/static/js/app.js`, `forms.simulate` e `screens.denied` | A UI considera todo HTTP 200 uma proposta contratável; a mensagem da negativa depende de `erro.mensagem`. Consultar `dados.aprovada`, resultado e motivos da decisão; negativa não pode apresentar botão/fluxo de contratar. |
| REV-04 / alta | `app/engine/decision.py:26`, `app/services/credito.py:69`, `app/services/ofertas.py`, `app/services/pix.py` | O motor retorna tuplas posicionais contendo status HTTP, consumidas de modos distintos. Substituir por resultado tipado com atributos nomeados e sem status HTTP; cada caso de uso aplica seu contrato. Evitar que a nova semântica de simular libere oferta ou Pix indevidamente. |
| REV-05 / média | Onze módulos de `app/services/` definem `class Operations`; routers/casos de uso usam `simulate`, `contracts`, `accounts`, enquanto repositories usam verbos em português | Usar classes por responsabilidade e verbos de negócio explícitos. Preservar identificadores públicos de operações e classificação técnica ao renomear handlers. |
| REV-06 / média | `app/schemas/credito.py:7/19/33/39`, `app/services/audit.py`, `app/services/auditoria.py`, `app/services/painel.py` | `Offer` e `ExternalLoan` estão em um módulo genérico de crédito; nomes de auditoria e painel escondem funções distintas. Separar schemas por assunto; distinguir gravação de evidências da consulta de auditoria e nomear o serviço `painel_dividas`. |
| REV-07 / média | `app/schemas/common.py:Envelope`, `app/api/responses.py`, `app/api/documentation.py` | O envelope usa dicionário livre para dados e as respostas de erro são globais. Acrescentar DTO de simulação verificável e documentação específica por operação, com exemplo de avaliação negada em 200 e motivos estruturados. Não declarar que todos os DTOs do sistema já são tipados. |
| REV-08 / média | `app/static/js/app.js`, `showHTTP` | Todos os status abaixo de 400 aparecem como OK, inclusive 201; todos os erros aparecem como NEGADO, inclusive indisponibilidade. Mostrar código e descrição HTTP correspondente, mantendo a decisão financeira nos campos/blocos próprios. |
| REV-09 / baixa | `app/services/credito.py:30/31`, `app/shared/finance.py:stamp` | Expiração da simulação usa relógio de negócio injetado, mas criação usa relógio real. Usar o mesmo instante de negócio para criação/expiração da simulação; auditoria continua usando UTC real conforme contrato existente. |

A inspeção cobriu registros de rotas, composição de serviços, schemas, todos os nomes de funções dos repositories, motor, executor, auditoria, integração de ofertas/Pix e consumidores da simulação no frontend. Não encontrou imports top-level sem uso no código próprio inspecionado, desconsiderando reexports. Esta revisão não certifica ausência de todos os defeitos possíveis.

## 3. Requisitos

**RF-43 — Avaliação de empréstimo como resultado de negócio.** POST `/api/v1/emprestimos/simular` retorna 200 quando a avaliação puder ser concluída, com `dados.aprovada`, `dados.resultado` e `dados.motivos`, e `erro=null`. Resultado é `APROVADO`, `APROVADO_COM_ALERTA` ou `NEGADO` e coincide com `motor_decisao.resultado`. Inclui negativas por vulnerabilidade, modalidade incompatível, fit e pro-forma. Ausência/revogação de consentimento continua 403; payload inválido 422; conflitos 409; recurso ausente 404; fonte/auditoria indisponível 503. Nenhuma negativa autoriza dinheiro novo.

**RF-44 — Correspondência entre nomes e responsabilidades.** Empregar `emprestimos.py` nas quatro camadas relacionadas às rotas `/emprestimos` e `services.emprestimos` na composição. Classes de casos de uso recebem nomes específicos (`ServicoEmprestimos`, `ServicoContas`, etc.) e operações usam verbos em português por intenção. Nome genérico `Operations` deixa de existir nessas onze classes. Não traduzir bibliotecas/frameworks, enums públicos nem tabelas existentes por substituição textual indiscriminada.

**RF-45 — Decisão explicável e apresentação coerente.** Resultado tipado do motor, sem HTTP ou índices posicionais, compartilhado pelos consumidores. A UI distingue HTTP bem-sucedido de crédito aprovado; exibe motivos da recusa mesmo com `erro=null`, mantém nós bloqueados no Fluxo, não habilita contratar e apresenta status HTTP reais. A simulação segue auditada com status HTTP efetivo e decisão NEGADO no documento canônico.

**RNF-18 — Clareza e consistência entre camadas.** Casos de uso, DTOs e repositories têm responsabilidades identificáveis; handlers continuam finos. Dados de decisão têm atributos nomeados; contratos e exemplos correspondem ao comportamento. Reformatação limita-se às rotinas alteradas, dividindo expressões extensas em trechos legíveis. Preservar transações/idempotência, cálculos, DDL/dados, privacidade, recursos inline, caminhos relativos e comportamento visual CHG-08/09/10.

## 4. Convenções e mapa de nomes

| Atual | Proposto |
| --- | --- |
| `api/routers/credito.py`, `services/credito.py`, `repositories/credito.py` | `api/routers/emprestimos.py`, `services/emprestimos.py`, `repositories/emprestimos.py` |
| `schemas/credito.py` | `schemas/emprestimos.py` para Simulation/Contract; `schemas/ofertas.py` para Offer; `schemas/externas.py` para ExternalLoan |
| `ApplicationServices.credito` | `ApplicationServices.emprestimos` |
| Onze classes `Operations` com aliases como `CreditoOperations` | `ServicoEmprestimos`, `ServicoContas`, `ServicoConsentimentos`, `ServicoCapacidades`, `ServicoMotor`, `ServicoOfertas`, `ServicoPix`, `ServicoExternas`, `ServicoAuditoria`, `ServicoObservabilidade`, `ServicoDemo` |
| `simulate`, `contract`, `installments`, `contracts` nos casos de uso de empréstimos | `simular_emprestimo`, `contratar_emprestimo`, `listar_parcelas_do_contrato`, `listar_contratos_da_conta` |
| `accounts` / `enter`, `catalog` / `debt_panel`, `audit` / `events` | `listar_contas_da_sessao` / `entrar_na_conta`, `consultar_catalogo_semantico` / `consultar_painel_dividas`, `consultar_evidencias` / `listar_eventos_da_correlacao` |
| `offer` / `notifications` / `read_notification` | `disparar_oferta` / `listar_notificacoes_da_conta` / `marcar_notificacao_como_lida` |
| Operações genéricas de consentimentos/Pix/externas/demo/motor | Verbos específicos: consultar/salvar/revogar consentimento, consultar/confirmar destinatário Pix, consultar formas de pagamento, confirmar Pix, consultar fonte externa, contratar empréstimo externo, verificar saúde, consultar estado, resetar demo, listar regras. Registrar mapa exato antes da renomeação. |
| `services/audit.py:evidence` | `services/evidencias.py:registrar_evidencia`; `services/auditoria.py` fica com o serviço de consulta |
| `services/painel.py:PanelService` | `services/painel_dividas.py:ServicoPainelDividas` |
| `CreditDomain` e métodos `simulation`, `get_simulation`, `create_contract` | `DominioEmprestimos`, `simular_emprestimo`, `buscar_simulacao_apta_para_contratacao`, `registrar_contrato_e_parcelas`, respeitando a diferença entre coordenação e domínio |
| `failure[0]`, `failure[1]`, `failure[2]` | Resultado tipado de decisão com resultado, aprovação e motivos nomeados; status escolhido pelo caso de uso |

Preservar nomes públicos dos componentes Pydantic existentes (Simulation, Contract, Offer, ExternalLoan) nos reexports e OpenAPI: são contratos já publicados. Os novos DTOs terão nomes explícitos. Preservar nomes estáveis de rota com `name=` no decorator, se o handler mudar: metadados documentais, `operationId` e política de auditoria técnica dependem deles. Nomes técnicos como `create_app`, `Request`, `Context`, `Outcome` e `ApplicationServices` não são operações de negócio e não precisam de tradução nesta revisão.

## 5. Contratos propostos

### 5.1 Simular

Método/caminho e request permanecem. Campos financeiros atuais são preservados quando calculados. DTO de resposta sempre inclui:

- `aprovada: bool`, `resultado: APROVADO|APROVADO_COM_ALERTA|NEGADO`;
- `motivos: [{codigo, mensagem, no}]`, vazio em aprovação sem alerta;
- `simulacao_id` e `expira_em` nullable: nulos na recusa precoce sem simulação persistida; válidos quando houver registro atual de simulação, inclusive recusa pro-forma;
- `antes`, `depois` e `parcela_maxima_segura` nullable se pro-forma não foi percorrida; cronograma vazio quando não for disponibilizado. Não inventar métricas ou etapas PASSOU.

Em todos os 200, `erro=null`; a negativa está no resultado e nos motivos, nunca oculta. Exemplo parcial, sem substituir o envelope completo:

```json
{
  "dados": {
    "aprovada": false,
    "resultado": "NEGADO",
    "simulacao_id": null,
    "expira_em": null,
    "motivos": [
      {
        "codigo": "VULNERABILIDADE_ALTA",
        "mensagem": "Dinheiro novo indisponível para este risco na política da demonstração.",
        "no": "N2_VULNERABILIDADE"
      }
    ],
    "antes": null,
    "depois": null,
    "parcela_maxima_segura": null,
    "cronograma": []
  },
  "erro": null
}
```

### 5.2 Contratar, ofertas e Pix

POST `/api/v1/emprestimos/contratar`: simulação persistida negada, risco atual, fit ou pro-forma impedindo efetivação retornam 422 com código de negócio e nenhuma movimentação. Ausência de consentimento continua 403; simulação expirada/consumida/regras divergentes continua 409; contexto/recurso seguem contratos próprios. Sucesso continua 201.

POST `/api/v1/pix/confirmar`: aplicar a mesma classificação de recusa financeira de uma efetivação (422), mantendo 403 para autorização/consentimento ausente e nenhum débito/contrato no erro. GET formas de pagamento mantém 200 com crédito omitido e motivo quando inelegível.

Ofertas ativas continuam retornando 403 para opt-out/risco/fit, e 422 para proposta que excede capacidade, inclusive quando valor/prazo são fornecidos. Nunca converter automaticamente os resultados de todos os consumidores em 200. Banco externo simulado mantém seu contrato atual.

### 5.3 Compatibilidade e persistência

A troca de status de simular/contratar é uma alteração deliberada do contrato da demonstração em desenvolvimento, **não retrocompatível** para consumidores que dependam dos códigos antigos. Manter `/api/v1` e a versão do envelope nesta revisão pré-produção; documentar o novo comportamento e atualizar UI, OpenAPI, exemplos e testes em conjunto. Não declarar preservação integral do snapshot OpenAPI anterior: comparar a diferença e permitir somente as mudanças previstas. Nomes públicos existentes de operações/componentes e demais endpoints ficam estáveis.

Sem DDL, renomeação de tabela/coluna, migração ou remoção de dados. Simulações negadas precocemente continuam sem registro financeiro próprio, mas com auditoria; negativas pro-forma preservam a persistência já existente. Não reescrever documentos de auditoria anteriores, hashes ou replays idempotentes já armazenados, que conservam seu status histórico. Testes novos usam sessões limpas; uma nova tentativa real usa nova chave.

`criada_em` e `expira_em` de simulação partem do mesmo relógio de negócio. Data real de auditoria e retenção continuam independentes. GET `/` segue inline/no-store; Fluxo continua exclusivo do simulador, com cadeia de 120ms e Ferramentas isoladas; dimensões CHG-10 preservadas.

## 6. BDD — CA-43, CA-44 e CA-45

1. **CHG11-CA-01 / CA-43 — Devedor.** Dado Carlos com consentimento válido e dados iniciais; Quando simular valor/prazo válidos; Então HTTP 200, aprovada=false, resultado=NEGADO, motivo VULNERABILIDADE_ALTA, erro=null, nó 2 bloqueado, auditoria registrada e nenhuma contratação/movimentação.
2. **CHG11-CA-02 / CA-43 — Pro-forma e fit.** Dado Pedro com proposta acima da capacidade ou fixture inelegível/MODERADA incompatível; Quando simular; Então 200 com negativa explicada, antes/depois/máximo quando avaliados e nós não percorridos NAO_AVALIADO, sem mascarar recusa em aprovação.
3. **CHG11-CA-03 / CA-43 — Erros reais.** Dado consentimento ausente/revogado, payload inválido, contexto conflitante ou fonte indisponível; Quando simular; Então respectivamente 403/422/409/503, envelope de erro e nenhuma proposta aprovada; regras de privacidade/auditoria preservadas.
4. **CHG11-CA-04 / CA-43/45 — Crédito aprovado.** Dada Mariana ou Pedro com MEDIO_FIT e proposta segura; Quando simular, aceitar ciências e contratar; Então simulação 200 com resultado correto, contratação 201 e parcelas/saldo reconciliados, sem dispensar ciência do alerta.
5. **CHG11-CA-05 / CA-45 — Efetivação recusada.** Dada simulação negada persistida ou simulação aprovada antes da dívida Sicoob; Quando contratar/confirmar Pix com crédito sem capacidade; Então 422 com motivo e sem contrato/débito; consentimento ausente mantém 403 e conflitos mantêm 409; repetição exata preserva idempotência.
6. **CHG11-CA-06 / CA-45 — Consumidores compartilhados.** Dadas ofertas com/sem valor e formas/pagamento Pix; Quando o motor negar; Então cada consumidor mantém a classificação definida na seção 5.2, não cria notificação indevida e jamais contrata por interpretar HTTP 200 como elegibilidade.
7. **CHG11-CA-07 / CA-44 — Navegação no código.** Dado o projeto refatorado; Quando localizar `/emprestimos`, suas classes/métodos e schemas; Então módulos/atributos são emprestimos, classes não são Operations e verbos distinguem simular/contratar/buscar/listar; nenhum import interno aponta aos módulos removidos. Nomes públicos preservados; contas/regras/polling continuam técnicos sem auditoria regulatória.
8. **CHG11-CA-08 / CA-45 — UI e trace.** Dada negativa financeira em 200; Quando a resposta chegar; Então Raio-X mostra 200 OK e decisão NEGADO, smartphone exibe motivo e não oferece contratar, Fluxo mostra nós reais bloqueados. Quando houver 201/403/422/503; Então a descrição HTTP não é substituída por OK/NEGADO genéricos. Ferramentas/histórico não substituem o Fluxo e modais continuam acessíveis.
9. **CHG11-CA-09 / CA-43/44 — Documentação e tempo.** Dado OpenAPI e relógio de negócio injetado; Quando validar contrato e simular; Então schema 3.0.3 válido com exemplos positivos/negativos e DTO validado na resposta, criação/expiração coerentes e evidência usando UTC real. Diferenças de OpenAPI limitadas ao escopo aprovado.
10. **CHG11-CA-10 / RNF-18 — Regressão e dados.** Dado banco existente com evidências e replays, desktop/mobile e proxy Colab simulado; Quando carregar/refatorar/executar suíte completa; Então DDL/dados/hashes históricos e replays permanecem, importação/factory não cria estado indevido, recursos são inline/no-store e jornadas anteriores passam com expectativas atualizadas somente para mudanças aprovadas.

## 7. Plano e tarefas

- [x] **T-97** — Revisar código sem mutações de aplicação, registrar achados e sincronizar README/Spec/Plan/Contracts/Tasks. RF-43/44/45; RNF-18.
- [x] **T-98** — Aprovação explícita “Aprovo” registrada em 25/12/2026 antes da implementação. Depende de T-97.
- [x] **T-99** — Registrar mapa exato, renomear módulos/atributos/classes/casos de uso, separar schemas e atualizar imports/factory/ferramentas/guia; preservar identidades públicas e classificação técnica. Depende de T-98. RF-44.
- [x] **T-100** — Introduzir decisão tipada sem HTTP e adaptar motor/consumidores; simular 200 negativo e efetivações financeiras 422, com persistência/revalidação/auditoria preservadas. Depende de T-99. RF-43/45.
- [x] **T-101** — Adaptar UI de negativas/aprovações, mensagens e status HTTP; manter Fluxo/inspeção/menus/layout aprovados. Depende de T-100. RF-45.
- [x] **T-102** — Tipar DTO da resposta de simulação e validar emissão; atualizar OpenAPI/metadados/exemplos/status por operação e conferir diferenças de contrato permitidas. Depende de T-100. RF-43/44; RNF-18.
- [x] **T-103** — Unificar relógio de negócio da criação/expiração da simulação e verificar UTC real da evidência. Depende de T-99. RNF-18.
- [x] **T-104** — Executar os dez BDD, regressão integral HTTP/domínio/navegador, DDL/banco existente, contratos/proxy e comparação visual sem alterar geometria; atualizar apenas expectativas legitimamente substituídas. Depende de T-101/T-102/T-103. CA-43/44/45.
- [x] **T-105** — Registrar resultados reais, diferenças/limites, privacidade e Constituição intacta; entregar localmente sem commit/push. Depende de T-104.

Rastreabilidade: RF-43 → CA-43 / CHG11-CA-01…05/09 → T-100/T-102/T-104; RF-44 → CA-44 / CHG11-CA-07/09 → T-99/T-102/T-104; RF-45 → CA-45 / CHG11-CA-04…06/08 → T-100/T-101/T-104; RNF-18 → CHG11-CA-07/09/10 → T-99…T-105.

## 8. Resultado final

T-97…T-105 concluídas após aprovação explícita. Nove achados corrigidos, dez BDD novos e **123 testes distintos aprovados no consolidado final**, sem falhas/erros/pulos. A execução integral aprovou 119 testes; quatro expectativas antigas de HTTP foram corrigidas e os quatro cenários reaprovados. O consolidado reúne resultados mais recentes e não representa uma segunda execução integral. [Relatório detalhado e limites](../../validation/chg11.md).

Mapa exato em [CHG-11-mapa-nomes.json](CHG-11-mapa-nomes.json). Os tópicos de proposta acima documentam o escopo aprovado, agora implementado. CSS, HTML, DDL, cálculo financeiro compartilhado, recursos visuais e notebook preservados. OpenAPI permite exatamente três operações alteradas e cinco novos DTOs; componentes públicos antigos idênticos. Sem migração, commit/push ou novo teste no Colab/Drive reais. Constituição SHA-256 `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06` preservada.
