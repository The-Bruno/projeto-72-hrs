# CHG-05 — Inicialização sem evidência de auditoria regulatória

Data: 24/12/2026 · Estado: **implementado e validado localmente; 84 testes aprovados; sem commit/push**.

Aprovação explícita recebida em 24/12/2026: “aprovo”. T-63 registrada antes de qualquer alteração de código deste incremento. Entrega local, sem commit/push.

## Objetivo e limite

Abrir a página e exibir o login sem gerar registros em `audit_evidencias`. O usuário observou que abrir o app sem entrar na conta não justifica uma evidência regulatória de cinco anos. A implementação atual registra também as consultas de contas e regras usadas no boot. Esta proposta corrige essa classificação; não afirma uma exigência jurídica para outros eventos. Registros técnicos podem continuar disponíveis sem lhes atribuir automaticamente a retenção regulatória.

A correção dos rótulos de participante/ação solicitada em “Corrija” pertence a RF-33/CHG-04 e é independente deste gate.

## Requisito proposto

**RF-35 — Inicialização técnica sem evidência regulatória.** Classificar explicitamente no servidor `GET /api/v1/contas` e `GET /api/v1/motor/regras` como consultas técnicas sem geração de evidência, inclusive quando acionadas por Ferramentas ou diretamente. Preservar a condição técnica de saúde, estado e leitura de eventos. `GET /`, `/docs` e `/openapi.json` também não produzem evidência regulatória. Carregar ou recarregar o login, sem outra interação, não aumenta a contagem de evidências. Classificação por método/operação no servidor, nunca por sinal enviado pelo cliente.

RF-21 continua aplicável às ações de domínio já auditadas: entrada explícita na conta simulada, consultas de consentimentos/painel/fontes, alterações de preferências, decisões, Pix e contratos. Este incremento não reclassifica essas operações, não implementa autenticação e não faz revisão geral da política de auditoria.

## Contratos e banco

- Preservar rotas, dados, modelos e OpenAPI 3.0.3. Nas consultas técnicas: `auditoria.registrada=false`, `aplicavel=false`, IDs/timestamps de evidência/retencao/política/hash nulos e `evidencias_relacionadas=[]`. Correlação técnica permanece em meta/trace; sem evidência ou guarda inventada.
- Aplicar classificação também nos erros das operações técnicas: validação, contexto inválido, versão de regras inexistente e falha interna/armazenamento. Revisar exceções centralizadas para não voltar ao padrão auditado, sem enfraquecer ações de domínio.
- Sem mudança de DDL, seeds, regras financeiras, backup ou imutabilidade. Evidências já existentes não serão removidas, atualizadas ou reescritas.
- Atualizar descrição OpenAPI e `x-demo.auditoria` das duas consultas. Consulta manual continua disponível no Raio-X/histórico/fluxo como HTTP real, com etapas comprovadas e sem card de auditoria.
- No boot, tratar chamadas como preparação técnica, sem mostrá-las como cliques do apresentador. Concluir com abertura/login local; não produzir cards de motor, fontes, pipeline ou auditoria pela inicialização. Preservar guarda contra boot tardio sobrescrever ação do usuário.

## Critérios BDD

**CHG05-CA-01 — Abrir e recarregar.** Dado banco isolado e contagem inicial de evidências; Quando abrir a página, aguardar login e recarregar sem clicar em Entrar; Então a contagem permanece idêntica e o fluxo mostra somente os três cards locais de abertura, sem auditoria mesmo durante o boot observado.

**CHG05-CA-02 — Operações técnicas.** Dadas chamadas diretas válidas de contas/regras e saúde/estado/eventos/documentação; Quando executá-las; Então preservar respostas/correlação aplicáveis sem novos registros em `audit_evidencias`; envelopes técnicos indicam auditoria não aplicável/não registrada.

**CHG05-CA-03 — Erros técnicos.** Dadas operações técnicas com versão de regra inexistente, UUID inválido, conta divergente ou falha interna/armazenamento controlada; Quando retornarem erro; Então preservar status/erro apropriados sem evidência regulatória/política de cinco anos. A exceção não se estende a métodos/rotas de domínio nem pode ser ativada por header/query/body do cliente.

**CHG05-CA-04 — Domínio preservado.** Dadas entrada explícita, leitura/alteração de consentimento, painel/fontes, decisão negada e contratação; Quando executá-las; Então manter a política atual e evidências correlacionadas/append-only com hash e retenção lógica, sem alterar registros anteriores. Falha de persistência da evidência de contratação continua impedindo efetivação.

**CHG05-CA-05 — Consulta manual e documentação.** Dada consulta manual de regras; Quando abrir documentação/histórico; Então refletir classificação técnica e etapas comprovadas sem card de auditoria ou reexecução pela visualização. Ajustar explicitamente testes que usam regras como exemplo de chamada auditada.

**CHG05-CA-06 — Concorrência e local.** Dado boot lento e ação do apresentador antes de seu término; Quando chegarem respostas de inicialização; Então não substituir o fluxo selecionado. Preservar cancelamento/cadência/movimento reduzido, assets inline/no-store, URLs relativas e contratos. Registrar validação local separada de Colab real; sem commit/push nesta rodada.

CA-35 consolida os seis critérios; rastreabilidade RF-21/22/23/28/33/35 e RNF-01/03/04/05/08/11/12/14.

## Plano e tarefas

- [x] **T-62** — Especificar CHG-05 e sincronizar README/Spec/Plan/Contracts/Tasks, distinguindo correção de rótulos autorizada.
- [x] **T-63** — Aprovação explícita “aprovo” registrada em 24/12/2026 antes de alterar política no código.
- [x] **T-64** — Aplicar classificação técnica no servidor/caminhos de erro e atualizar documentação contextual. Depende de T-63.
- [x] **T-65** — Tratar boot como preparação técnica, preservando consultas manuais/guarda de interação. Depende de T-63.
- [x] **T-66** — Validar seis BDD com contagens SQLite, exceções e regressão; atualizar expectativas antigas afetadas pela política aprovada. Depende de T-64/T-65.
- [x] **T-67** — Registrar evidências locais e revisar diff/privacidade para teste do usuário; sem commit/push até nova solicitação. Depende de T-66.

Se publicação for solicitada posteriormente, separar `docs(sdd): ...`, `fix(api): ...`, `fix(ui): ...` e `test(sdd): ...` conforme mudanças reais. Constituição permanece intacta.

## Evidências locais

[Relatório CHG-05](../../validation/chg05.md): 84 testes aprovados, zero falhas/pulos em 255,99s; seis critérios incrementais cobertos. Versão de referência preservada em artifacts/chg06-before antes da refatoração.
