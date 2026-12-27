# CHG-22 — CNPJ fictício no Pix e clareza das opções de crédito

Data: 26/12/2026 · Estado: **aprovado explicitamente por “Sim” em 26/12/2026; implementado e validado localmente**.

Solicitação: substituir a chave Pix preenchida por um CNPJ aleatório fictício, remover a lista de e-mails de exemplo e a frase de carência abreviada, e explicar por que Bom Pagador com ofertas autorizadas vê apenas saldo no Pix.

## Diagnóstico reproduzido

O GET /api/v1/pix/{consulta_id}/formas-pagamento sempre oferece SALDO. CREDITO depende de autorização da modalidade CREDITO_PESSOAL, opt-in específico de ofertas no Pix, eficácia/carência, consentimento das fontes simuladas e avaliação do motor. Ser Bom Pagador ou marcar apenas ofertas não satisfaz todas essas condições no código atual.

Em SQLite temporário/HTTP real, com Bom Pagador e ambos os opt-ins habilitados:

| Condição | Formas retornadas |
| --- | --- |
| Sem consentimento Open Finance | SALDO |
| Com consentimento Open Finance, modo demonstração | SALDO e CREDITO |
| Modo referência, antes da eficácia de 24h | SALDO |

Evidência: `artifacts/pix-chg22-diagnosis.json`; script local `artifacts/diagnose_pix_chg22.py`. Não é uma inspeção da sessão específica do usuário. No diagnóstico anterior à implementação, o código perdia os motivos detalhados da autorização quando ela é recusada, retornando uma frase genérica; a tela ignorava credito_omitido_motivo. O acesso direto ao Pix não encaminha à autorização das fontes, tornando a ausência de crédito pouco clara.

Outro achado: o rótulo “Cartão de crédito / limite no Pix” é impreciso. Essa opção executa startLoan(CREDITO_PESSOAL, true), simula um empréstimo e o contrata para financiar o Pix. Não há modelo separado de cartão, limite disponível/consumido, fatura ou parcelas de cartão.

## RF-65 / CA-65 — Chave CNPJ e textos do Pix

1. Usar como padrão uma chave CNPJ numérica sintética, gerada para o catálogo fictício da demonstração e cadastrada no SQLite. “Aleatório” significa criado para a demo, sem dado empresarial obtido de fonte real; não gerar um valor diferente a cada renderização que o backend desconheça.
2. Centralizar a chave padrão para seed e HTML/JS inline, evitando divergência entre campo preenchido e destinatário cadastrado. Aceitar CNPJ com e sem máscara, normalizando somente esse formato; conservar as chaves fictícias existentes para compatibilidade de consumidores/testes. CNPJ não cadastrado continua sendo recusado, sem fabricar recebedor.
3. Mostrar recebedor empresarial fictício e documento coerente/mascarado na confirmação; exigir confirmação explícita antes de qualquer forma de pagamento, como hoje. Sem consulta a DICT/banco/registro externo real.
4. Garantir funcionamento em banco novo e SQLite existente por atualização aditiva/idempotente do catálogo, sem resetar sessão, consentimentos, contratos, auditoria ou histórico. O bootstrap atual só roda seed_globals na primeira criação; alterar apenas o seed inicial não atende esse requisito.
5. Remover da tela o texto “Exemplos fictícios: destino.demo@example.invalid e amigo.demo@example.invalid.”. Atualizar o erro de chave inexistente para não mandar consultar exemplos que deixaram de aparecer.
6. Remover a frase “Demonstração: carência de referência de 24h abreviada para 0h.” tanto em Preferências quanto em Forma de pagamento. Conservar os dados de carência/modo nos contratos e documentação técnica e a lógica vigente. Não substituir a frase por outro aviso de implementação na interface.

## RF-66 / CA-66 — Crédito no Pix com motivo e acesso ao consentimento

1. Conservar SALDO e o comportamento financeiro vigente; não liberar crédito automaticamente por perfil ou opt-in. Pix continua restrito ao contexto confirmado e atual da conta/sessão.
2. Propagar e mostrar uma causa concreta quando crédito for omitido: preferência/modalidade não autorizada, carência ainda ativa, consentimento de fontes ausente/recusado/revogado, dados indisponíveis ou negativa de capacidade/adequação. Não apresentar falha de dependência como negativa financeira definitiva.
3. Preservar credito_omitido_motivo e acrescentar identificação estruturada opcional de causa para a UI, sem decidir ações por busca de palavras no texto. Sem renomear/remover os campos existentes nem alterar SALDO/CREDITO nesta etapa.
4. Quando os opt-ins estiverem eficazes e faltar consentimento de fontes, oferecer uma ação neutra **Autorizar consulta para avaliação**. Ela abre o consentimento existente de Open Finance, explica as fontes simuladas e exige aceite explícito. Não é uma oferta de crédito nem consulta fontes antes do aceite.
5. Após aceitar, voltar às formas da mesma consulta Pix e reavaliar via APIs reais; ao recusar, voltar com SALDO e o motivo. Tratar consulta expirada sem reutilizar confirmação antiga ou executar pagamento. Não obrigar o usuário a descobrir que precisa abrir o Painel de Dívidas para destravar essa avaliação.
6. Para o crédito que já existe, usar o rótulo verdadeiro **Empréstimo para pagar o Pix**, com simulação, escolha de prazo, parcelas/custos, aceites e avaliação prospectiva antes de confirmar. Manter a revalidação no pagamento e o valor integral ao recebedor.
7. Registrar as chamadas dessa jornada no Fluxo, com API chamando API, títulos CHG-20, pais/IDs e status reais; sem cards fictícios ou replay ao inspecionar Request/Response/histórico. Manter fontes, responsividade, recursos inline/no-store e URLs relativas para Colab.

**Decisão explícita recebida:** “Cartão parcelado e empréstimo, separados”. Este CHG cobre a base do Pix e a correção do fluxo existente; o cartão independente está especificado no [CHG-23](CHG-23-pix-cartao-e-emprestimo-separados.md). A escolha do produto não substitui a aprovação dos artefatos antes do código. Não criar dois botões que executem o mesmo empréstimo.

## Plano técnico e impacto

Refinamento de execução: o servidor local com reload aplicou a versão intermediária2 enquanto o catálogo era editado. Preservar seu checksum original e o SQL histórico; a migração5 atualiza a chave sintética para a versão final com dígitos verificadores, sem mudar o destinatario_id, a sessão, consultas ou evidências. Não reescrever schema_migrations nem resetar o banco. Bancos novos percorrem as mesmas versões, com o mesmo resultado final.

- Preservar baseline/fixtures; definir catálogo sintético central do Pix e atualização aditiva de dados pelo owner Pix/bootstrap administrativo. Não gerar CNPJ na UI sem cadastro correspondente. Reabrir banco antigo deve adicionar a chave uma única vez, mantendo os dados e a versão/checksum dos schemas históricos.
- Normalizar entrada de CNPJ e adaptar exemplos/descrições técnicas pertinentes. Não remover os destinatários de e-mail existentes nem a confirmação obrigatória. Não transformar validação de CNPJ sintético em prova de chave real.
- Ajustar retorno de formas e avaliação de autorização para preservar motivos estruturados de governança/eficácia/fontes. Atualizar documentação OpenAPI e contratos somente nos campos aditivos aprovados; comparar o restante integralmente com a baseline.
- Reutilizar as APIs/serviços existentes de consentimentos, Pix, motor e empréstimos. O retorno do consentimento no contexto Pix precisa de um destino explícito, sem redirecionar indevidamente para o Painel ou perder a consulta confirmada. Refusa, expiração e troca de conta cancelam o contexto apropriado.
- Retirar as duas frases nos locais inventariados e corrigir rótulo/motivos/ação de consentimento. Ajustar apenas a geometria necessária, sem reduzir fontes ou reintroduzir funções ilustrativas do CHG-21.
- Não criar um módulo de cartões/faturas, limite fictício sem persistência ou outro tipo de financiamento neste CHG. Sem alteração da política de risco, carência, retenção ou Constituição; sem nova dependência, acesso externo real ou publicação.

## BDD — Dado / Quando / Então

1. **CA65-01 — CNPJ padrão.** Dado banco novo ou já existente, quando abrir Pix e consultar o CNPJ padrão com/sem máscara, então resolver o mesmo recebedor empresarial fictício, exigir confirmação e não duplicar catálogo; chave inexistente continua recusada sem referência aos e-mails de exemplo.
2. **CA65-02 — Compatibilidade e persistência.** Dado banco com consentimentos/contratos/evidências, quando atualizar/reabrir, então adicionar a chave sem reset/perda/duplicação e preservar as chaves de e-mail existentes e o contrato de confirmação do destinatário.
3. **CA65-03 — Textos e regra.** Dado Preferências e Forma de pagamento, quando renderizar, então não mostrar as frases removidas; modo/carência permanecem no JSON e a espera do modo referência continua eficaz, sem antecipar crédito.
4. **CA66-01 — Autorização no contexto Pix.** Dado Bom Pagador com os dois opt-ins eficazes e sem Open Finance, quando confirmar recebedor, então mostrar SALDO, motivo claro e ação neutra de autorização; após aceitar e reavaliar, mostrar empréstimo se aprovado, sem pagamento automático. Ao recusar, manter SALDO; expiração exige nova confirmação.
5. **CA66-02 — Causas e bloqueios.** Dado ausência de opt-in, modalidade recusada, carência ativa, vulnerabilidade alta ou fonte indisponível, quando consultar formas, então apresentar a causa correta, não oferecer financiamento indevido nem tratar erro técnico como reprovação definitiva. Revogação após exibir crédito é revalidada antes de efetivar.
6. **CA66-03 — Empréstimo real.** Dado Bom Pagador autorizado e elegível, quando escolher Empréstimo para pagar o Pix, simular prazo, aceitar condições e confirmar, então criar contrato/parcelas, aplicar a prospectiva e pagar uma única vez o valor integral ao recebedor, sem fingir usar limite de cartão.
7. **CA66-04 — Fluxo e apresentação.** Dado a jornada Pix e retorno do consentimento em desktop/tablet/celular e sob prefixo proxy local, quando operar/inspecionar, então refletir apenas chamadas reais/pais/status, preservar fontes e Request/Response/histórico, sem replay, sobreposição ou recurso externo novo.

## Tarefas

- [x] **T-183** — Inspecionar Pix/consentimentos/seeds e reproduzir três cenários HTTP em banco temporário; registrar CHG-22 e sincronizar documentos-base antes do código.
- [x] **T-184** — Receber aprovação explícita do CHG-22; registrar a escolha separada de cartão versus empréstimo sem confundir com aprovação de modelos ainda não especificados.
- [x] **T-185** — Implementar chave CNPJ/catálogo compartilhado, normalização e atualização aditiva para bancos existentes com preservação de dados.
- [x] **T-186** — Remover frases solicitadas e corrigir texto de erro/rótulo de financiamento sem alterar carência ou risco.
- [x] **T-187** — Implementar causas estruturadas e ação/retorno do consentimento no Pix, com recusa/expiração e reavaliação reais.
- [x] **T-188** — Validar sete BDD e regressão Pix/ofertas/crédito/consentimentos/fontes/auditoria, banco reaberto e jornadas no navegador.
- [x] **T-189** — Registrar overlays/manifests incrementais e comparar contratos/DDL/Constituição; inspecionar capturas e responsividade.
- [x] **T-190** — Sincronizar resultados SDD, evidências e limites para entrega local.

Dependências: T-183 → T-184 → T-185/T-186/T-187 → T-188 → T-189 → T-190. Implementado e validado localmente após aprovação explícita. Sem commit/push nesta rodada.


## Encerramento local

229 testes distintos aprovados no consolidado de execução integral e rechecagem, sem pendências de falha/erro/ignorado. T-183…T-210 concluídas em conjunto nos CHGs22/23. [Relatório, BDD, migrações, capturas e limites](../../validation/chg23.md); [guia para testar](../../docs/pix-instrumentos.md). Constituição, fontes, imagens e fixtures históricas preservadas. A versão5 corrige o catálogo preservando o checksum da versão2 já aplicada; bancos novos e existentes convergem sem reset. SALDO/CREDITO mantêm os sete campos canônicos de idempotência anteriores: o campo opcional de cartão null não muda a impressão digital nem causa novo efeito. CHG-24 permanece proposta separada.
