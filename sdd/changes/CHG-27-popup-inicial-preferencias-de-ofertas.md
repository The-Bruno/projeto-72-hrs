# CHG-27 — Aviso inicial de preferências em popup adiável

Data: 26/12/2026 · Estado: **aprovado explicitamente por “Sim”; implementado e validado localmente**.

## 1. Objetivo e diagnóstico

Substituir a abertura obrigatória da tela completa de Preferências de Ofertas no primeiro acesso por um popup breve dentro do smartphone. Permitir continuar para as escolhas ou adiar e usar a Home. Se o usuário adiar e tentar iniciar crédito no Banestes enquanto as preferências iniciais continuarem pendentes, reapresentar o popup antes de prosseguir.

Hoje `app/modules/entrada.py` retorna `preferencias_pendentes` quando a versão das preferências é zero. `actions.enter` em `app/static/js/app.js` então chama diretamente `openPreferences()`. `startLoan()` encaminha as sete modalidades à autorização de fontes/formulário de simulação. O formulário de preferências tem sete checkboxes de modalidades, o checkbox Pix e salvamento explícito/versionado. A Home do CHG-26 possui acesso direto às preferências.

Reutilizar essa pendência e os contratos existentes. **Adiar não é autorizar nem recusar: a versão continua zero até salvar escolhas.** Preferências já salvas, inclusive recusa de todas, não são uma pendência inicial. O aviso fala de receber ofertas; não redefinir as regras atuais de crédito solicitado voluntariamente nem transformar consentimento de marketing em aprovação financeira.

## 2. RF-76 / CA-76 — Popup no primeiro acesso

1. Após entrada bem-sucedida no Banestes com preferências pendentes, mostrar Home ao fundo e popup branco dentro da área do smartphone, com fundo local suavemente escurecido. Não cobrir o Fluxo/Raio-X ou simular um alerta nativo do navegador.
2. Título curto **Preferências de Ofertas** e mensagem exatamente solicitada:

   > Em atendimento às Resoluções BCB 602 e 603, para receber ofertas de crédito é necessário autorizar, selecionando o que deseja receber.

3. Duas ações visíveis: **Continuar** e **Ver depois**. Continuar fecha o aviso e abre a tela existente de preferências para selecionar e salvar escolhas; não marca checkboxes, não salva e não autoriza por si só. Ver depois fecha o aviso e mantém a Home utilizável.
4. Oferecer fechamento por ×, Escape e Voltar do smartphone, equivalente a Ver depois. Não depender de clique fora do popup. Home/Multitarefa/Sair/troca de conta ou reset encerram o aviso/contexto, sem reaparecimento tardio sobre outra tela/app.
5. Entrada com preferências já salvas vai diretamente à Home. Não exibir o aviso na carga anônima do login ou apenas ao trocar de tela local. Com versão zero, uma nova entrada na conta pode voltar a informar a pendência; o adiamento não cria uma dispensa permanente.

## 3. RF-77 / CA-77 — Reapresentação na tentativa de crédito

1. Dado o adiamento e pendência inicial, ao selecionar uma das seis modalidades na Home, Saque FGTS no Menu ou outra entrada já existente para iniciar modalidade, reapresentar o mesmo popup. Não iniciar consultas de fontes, simulação ou contratação enquanto o aviso dessa tentativa estiver aberto.
2. Ver depois/×/Escape/Voltar cancela essa tentativa local e mantém a tela de origem utilizável, sem continuar crédito em segundo plano. Continuar abre as preferências. Após salvar, manter a confirmação existente com orientação **Início → Preferências de Ofertas** e retorno ao início; o usuário pode selecionar novamente o produto. Não disparar simulação/contratação automaticamente após salvar.
3. Aplica-se ao onboarding pendente (`versao == 0`), não à mera ausência de algum checkbox em escolhas já salvas. Salvar todas desmarcadas continua válido e resolve a pendência; ofertas/instrumentos Pix permanecem sujeitos aos opt-ins aplicáveis. As avaliações de crédito voluntário e capacidade mantêm os contratos atuais.
4. Pix com saldo, saldo da conta, Painel de Dívidas, Opções/Histórico e demais acessos permitidos não passam a exigir aceite de ofertas. Acesso direto ao atalho Preferências abre o formulário. Uma eventual tentativa de iniciar financiamento Pix deve respeitar a mesma pendência, sem criar opção de financiamento que a API não tenha oferecido. Não modificar o onboarding do app Sicoob.
5. Vincular estado do aviso à conta/sessão e confirmar pendência pelos dados atuais disponíveis; não usar uma flag global de autorização nem considerar um fechamento como decisão salva. Erro de consulta/salvamento ou conflito de versão conserva escolhas/pendência conforme resposta da API e permite tentar novamente.

## 4. RNF-32 — Acessibilidade, fontes e isolamento

Popup contido no aparelho, sem reduzir fonte para caber. Conteúdo rolável somente quando necessário em alturas menores; título, mensagem e duas ações acessíveis. Sem interação acidental com a tela ao fundo. Nome/semântica de diálogo, foco inicial previsível, Tab/Shift+Tab contidos e retorno a controle visível de origem ao fechar; ao continuar, foco na tela de preferências. Não roubar foco das ferramentas externas ao smartphone.

Preservar Home 4×2/FAB/FGTS e altura adaptativa de JSON do CHG-26, Flow causal, popup de histórico, navegação Android, tipografia e paletas. Aviso local não gera endpoint/card de Fluxo ou evidência regulatória fictícios. Consultar/salvar preferências continua mostrando somente HTTP realmente executado. Descartar resposta tardia de conta/sessão anterior antes de abrir diálogo ou navegar.

Manter CSS/JS/recursos inline, no-store e fetch relativo para Colab. Sem dependência ou publicação novas. Constituição e materiais privados intactos.

## 5. Plano técnico após aprovação

1. Preservar baseline/capturas e inventariar testes que entram diretamente no formulário inicial. Registrar o popup como estado local do smartphone, separado das ferramentas do apresentador.
2. Reutilizar `preferencias_pendentes` da entrada e a versão retornada pela API de preferências. Mostrar Home + aviso quando pendente; Continuar reutiliza `openPreferences()`, Ver depois/fechamento apenas adia.
3. Guardar as entradas de crédito compartilhadas, incluindo `startLoan`, para reapresentar o aviso com contexto válido antes de iniciar a jornada. Preservar formulário/contratos/fontes e não confundir uma pendência inicial com uma recusa salva. Manter Pix com saldo e demais acessos independentes.
4. Implementar foco/fechamento e limpeza por Android, troca de conta, logout, reset e respostas tardias. Evitar avisos duplicados ou avanço assíncrono após cancelamento. Preservar a tela de confirmação/retorno ao início após salvamento explícito.
5. Atualizar ajudas/cenários vigentes afetados e expectativas de testes de onboarding, mantendo fixtures históricas. Validar oito BDD, jornadas bancárias e regressão afetada de preferências/Pix/crédito/fluxo/histórico/teclado/inline.
6. Sincronizar evidências/tarefas e entregar localmente com limites reais, sem commit/push/publicação nesta rodada.

Arquivos previstos: `app/templates/index.html` se necessário para estrutura local, `app/static/js/app.js`, `app/static/css/style.css`, testes/manifests e documentação/descrições de jornada pertinentes. Backend só deve ser alterado se surgir uma necessidade contratual não atendida; nesse caso registrar o impacto antes da mudança. O diagnóstico atual não exige nova API ou migração.

## 6. Contratos, dados e rastreabilidade

Sem nova rota, status, campo de envelope, tabela, migração ou regra de decisão financeira. Reutilizar POST `/api/v1/sessao/entrar` e GET/PUT `/api/v1/consentimentos/ofertas/{conta_id}`, com versão/concorrência e auditoria existentes. OpenAPI 3.0.3/60 caminhos preservado. O fechamento do aviso não faz PUT, não gera versão de consentimento nem autorização implícita.

O popup é orientação de interface; a autorização efetiva continua nas APIs. Recusar ofertas salvando checkboxes desmarcados não transforma uma simulação voluntária em HTTP 403. Não remover verificação de opt-in de ofertas/Pix, consentimento de fontes, risco/pro-forma, auditoria ou idempotência. Não alterar Constituição nem afirmar, por causa do novo popup, uma obrigação universal de aceitar ofertas para obter crédito.

## 7. BDD — Dado / Quando / Então

1. **CA76-01 — Primeiro acesso.** Dado login anônimo e conta sem preferências salvas, quando entrar com sucesso, então mostrar Home com popup local, título, mensagem exata, Continuar e Ver depois; não abrir diretamente o formulário nem exibir aviso antes da entrada.
2. **CA76-02 — Continuar sem autorização implícita.** Dado o aviso, quando clicar Continuar, então abrir o formulário existente com escolhas explícitas, sem PUT/aceite automático; somente Salvar cria versão/evidência e exibe confirmação.
3. **CA76-03 — Adiamento.** Dado o aviso inicial, quando fechar por Ver depois/×/Escape/Voltar, então usar a Home normalmente, conservar versão zero e não criar consentimento, crédito, chamada/card ou auditoria pelo fechamento.
4. **CA77-01 — Tentativa após adiar.** Dada pendência adiada, quando iniciar qualquer uma das sete modalidades, então reapresentar o aviso antes das fontes/simulação; novo adiamento cancela a tentativa sem avanço em segundo plano. Continuar permite configurar as escolhas e retornar ao início.
5. **CA77-02 — Escolha salva e recusa válida.** Dadas preferências salvas com autorizações ou todas desmarcadas, quando entrar ou iniciar crédito voluntário, então não tratar a escolha como pendência; ofertas/Pix e risco conservam suas próprias verificações. Acesso direto ao atalho de preferências continua funcional.
6. **CA77-03 — Acessos independentes.** Dado adiamento, quando usar Pix com saldo, Painel de Dívidas, navegação Android ou Opções/Histórico, então manter as jornadas permitidas e não exigir aceite de ofertas; Sicoob preservado. Nenhum aviso duplica ou altera o Fluxo HTTP capturado.
7. **CA76/77-04 — Contexto e falhas.** Dado aviso/consulta em curso, quando trocar conta/sessão, sair, resetar, alternar apps ou receber erro/resposta tardia, então não exibir aviso/continuar jornada de contexto antigo; pendência persiste até salvamento válido e falha pode ser retomada.
8. **CA76/77-05 — Layout e teclado.** Dados viewports 1920×1080, 1366×768, 1024×768, 768×1024 e 390×844 e área de smartphone reduzida, quando abrir/fechar/continuar pelo teclado e mouse, então manter diálogo dentro do aparelho, fontes, mensagem/ações acessíveis, foco coerente, fundo local inerte e proxy inline/no-store.

## 8. Tarefas e aprovação

- [x] **T-238** — Inspecionar onboarding/crédito e criar CHG-27/documentos-base antes do código.
- [x] **T-239** — Receber aprovação explícita do CHG-27, conforme AGENTS.md §1.4.
- [x] **T-240** — Preservar baseline/capturas e inventariar consumidores/testes do onboarding.
- [x] **T-241** — Criar popup inicial com mensagem/ações e adiamento sem consentimento implícito.
- [x] **T-242** — Reapresentar em crédito pendente, preservando recusa salva e acessos independentes.
- [x] **T-243** — Tratar foco, Android, limpeza de contexto, falhas e respostas tardias.
- [x] **T-244** — Validar oito BDD e regressão afetada, fontes/teclado/contratos/inline.
- [x] **T-245** — Sincronizar SDD, evidências/manifests e verificar integridade/privacidade.
- [x] **T-246** — Entregar localmente com limites reais, sem publicação nesta rodada.

Dependência: T-238 → aprovação T-239 → baseline T-240 → implementação T-241/242/243 → validação T-244 → evidências/entrega T-245/246. Aprovação registrada antes do código; execução local concluída e validada.

## Resultado local

89 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os oito BDD novos; sem pendências de falha, erro ou pulo. [Relatório dos BDD, capturas e limites](../../validation/chg27.md). Popup local com Continuar/Ver depois e fechamento por ×/Escape/Voltar; início das modalidades reapresenta enquanto a versão é zero. Salvar recusa resolve a pendência. Contexto/foco/erros/tardios e acessos independentes validados. T-238…T-246 concluídas; sem alterações de backend/SQLite/Constituição ou publicação.
