# CHG-23 — Pix com cartão parcelado e empréstimo separados

Data: 26/12/2026 · Estado: **aprovado explicitamente por “Sim” em 26/12/2026; implementado e validado localmente**.

Escolha explícita do usuário: **“Cartão parcelado e empréstimo, separados”**. Depende do CHG-22 para CNPJ, remoção dos textos e consentimento contextual. Aprovação explícita “Sim” recebida para os artefatos CHG-22/23 antes da implementação.

## 1. Objetivo e fronteiras

Oferecer três meios distintos no Pix: **Saldo da conta**, **Cartão de crédito — à vista ou parcelado** e **Empréstimo para pagar o Pix**. Cartão deve consumir limite e gerar operações/parcelas próprias; empréstimo continua criando contrato e parcelas de crédito pessoal. Não reintroduzir a categoria Cartões no Menu removida pelo CHG-21.

Diagnóstico anterior à implementação: havia apenas SALDO/CREDITO, sendo CREDITO empréstimo pessoal; não existiam cartão, fatura, limite ou parcela de cartão. A implementação nova permanece no monólito modular/SQLite, com APIs HTTP reais entre owners. Não introduzir múltiplos processos/bancos nem acesso SQL às tabelas de outro módulo.

## 2. RF-67 / CA-67 — Produtos distintos e apresentação

- SALDO usa saldo da conta. Empréstimo usa CREDITO_PESSOAL e o contrato atual, mantendo forma_pagamento=CREDITO por compatibilidade técnica. Cartão usa forma_pagamento=CARTAO e simulação própria, sem contrato_credito falso.
- Preservar sete checkboxes de modalidades de empréstimo e o checkbox específico Pix. Empréstimo no Pix exige modalidade Crédito pessoal + Pix; cartão no Pix exige opt-in Pix eficaz e autorização de fontes/risco, sem depender do checkbox Crédito pessoal. Recusar opt-in Pix impede sugerir ambos. Esta é política configurada do protótipo, sem afirmar que toda instituição adota o mesmo fluxo.
- Estender a avaliação de consentimento com finalidade CARTAO_PIX e modalidade nula nesse contexto, sem adicionar um oitavo checkbox ou modificar o Product público das sete modalidades. Preservar as finalidades/chamadas existentes. A autorização de fontes continua explícita.
- O backend retorna apenas os meios permitidos, com causas separadas por instrumento quando ausentes. SALDO permanece. Não liberar automaticamente crédito por perfil Bom Pagador nem simular aprovação apenas porque há limite no cartão.
- O valor do Pix já confirmado participa da elegibilidade. Empréstimo abaixo do mínimo vigente de CREDITO_PESSOAL não deve ser oferecido como se pudesse ser contratado; explicar o motivo sem alterar silenciosamente o mínimo do produto. Cartão usa seu próprio mínimo de R$0,01 e suas próprias regras.
- Tela de formas mostra, quando permitido: saldo disponível; limite disponível do cartão e acesso à simulação/parcelamento; empréstimo com simulação de prazo. Não apresentar juros/parcela estáticos antes da cotação.
- No cartão, escolher entre 1 e 12 parcelas; mostrar valor do Pix, prazo, parcela, taxa, juros e total a financiar, limite antes/depois e impacto da nova parcela. Confirmar exige aceite explícito. Em uma parcela, taxa demonstrativa zero; em 2…12, taxa demonstrativa parametrizada de 2% a.m. pelo método Price. Não afirmar CET completo; sem tarifas/IOF/seguros modelados nesta etapa.
- Cálculo em Decimal/centavos, com arredondamento e ajuste da última parcela para soma exata. Limite é comprometido pelo total financiado, incluindo os juros demonstrativos, e não somente pelo valor enviado. Política e versão são persistidas com a simulação.
- Após sucesso: comprovante Pix real do simulador e acesso às parcelas do instrumento usado. No cartão, mostrar parcelas por competência de fatura futura, operação e limite resultante; não mostrar botões ilustrativos de pagar fatura, alterar limite ou comprar em estabelecimento.

## 3. Modelo e defaults fictícios

Novo módulo **cartoes**: routers, schemas, serviços, clients, repositories/seed e documentação. Só ele lê/escreve suas tabelas. Motor mantém reservas de capacidade; Pix mantém a coordenação; Operações Bancárias mantém o registro do pagamento.

Seeds de um cartão ativo por conta/sessão, sem PAN/CVV ou dados reais: ACC-01 limite R$1.000, ACC-02 R$6.000, ACC-03 R$10.000; sem operações/consumo inicial. Esses limites não significam aprovação: Carlos permanece sujeito ao bloqueio por vulnerabilidade. Alias e final de quatro dígitos são fictícios. Política inicial CARTAO-PIX-DEMO-1: taxa 0 em 1x, 0,02 a.m. em 2…12x; simulação válida por 600s, primeiro fechamento dia5/vencimento dia10, ambos configuráveis em 1…28 para evitar datas inválidas. Primeiro vencimento corresponde à primeira fatura ainda aberta, nunca a data vencida.

O [DDL aprovado](CHG-23-cartao-pix-ddl.sql) define oito tabelas novas: cartoes_politicas_pix, cartoes_credito, cartoes_simulacoes_pix, cartoes_reservas_pix, cartoes_operacoes_pix, cartoes_parcelas_pix, motor_reservas_capacidade e pix_financiamentos_fluxos. Inclui reconstrução controlada de pix_transacoes para admitir CARTAO sem contrato de empréstimo, mantendo a restrição de um Pix por consulta.

Migration versionada após a atualização do catálogo CHG-22: backup e transação administrativa, contagem/valores/FKs conferidos, rollback em falha, dados históricos e hashes de auditoria intactos. Não alterar checksums nem o SQL de migrações já aplicadas. Criar cartões para sessões existentes sem reset e sem duplicação; novas sessões recebem seus próprios cartões. Comparar o DDL completo contra baseline + evolução aprovada, sem regravar fixtures históricas.

## 4. RF-68 / CA-68 — Efetivação, capacidade e integridade

### 4.1 Limite e avaliação prospectiva

Simulação não consome limite nem paga Pix. Confirmação revalida consulta, conta, consentimentos, política, simulação, fontes, capacidade e limite. Simulação aprovada pode ser recusada na confirmação se o estado mudou. Limite total − operações confirmadas − reservas ativas = disponível, sem saldo negativo.

Motor reusa funções puras de vulnerabilidade/prospectiva, com endpoint específico para cartão, sem encaminhar cartão ao produto Crédito pessoal. Considerar parcelas consolidadas + nova parcela + compromissos reservados ainda não refletidos no Gold. Preservar 35%, mínimo existencial e condições de atraso da política atual. Recusa de simulação é avaliação HTTP200 com aprovada=false/resultado NEGADO, conforme padrão existente; tentativa de efetivação inapta responde422, falta de autorização403, conflito/expiração409 e dependência indisponível503.

Reservas de capacidade ficam no Motor, são atômicas por conta e participam das confirmações de empréstimos Banestes e cartões. Seu valor não é somado novamente quando a dívida canônica já aparece no Gold. Reserva efetivada mantém vínculo com a dívida até observação da versão correspondente do Gold, evitando janela em que dinheiro já efetivado desapareça do risco. Reservas sem efeito só são liberadas por cancelamento comprovado/expiração segura; incerteza de resultado não libera capacidade.

### 4.2 Coordenação por APIs e recuperação

Pix coordena uma saga persistida, sem manter uma transação SQLite aberta durante HTTP:

1. Validar consulta confirmada e obter contextos/autorização/avaliação reais.
2. Reservar capacidade no Motor e limite no Cartões, com chaves vinculadas à consulta/simulação/conta. Cartões reserva limite em transação própria com comparação de versão.
3. Solicitar a Operações Bancárias a efetivação Pix com comprovantes internos válidos. Operações registra exatamente um Pix, sem débito de saldo e sem contrato de empréstimo no caso CARTAO.
4. Confirmar a reserva no Cartões a partir do resultado comprovado: criar operação/parcelas uma vez; reserva passa a consumo confirmado, sem somar ambos no disponível.
5. Efetivar reserva de capacidade com identificador canônico, atualizar revisão dos dados e concluir a saga/comprovante.

Falha definitiva antes de qualquer pagamento: cancelar reservas de limite e capacidade, registrando evidências. Timeout ou resposta perdida após solicitar pagamento: consultar resultado por consulta/idempotência; não presumir falha, não liberar limite e não reenviar como novo pagamento. Marcar PENDENTE_CONCILIACAO, manter reservas e permitir recuperação idempotente após reiniciar o servidor.

Resposta202 indica operação pendente, nunca Pix confirmado nem recusa definitiva. Mostrar ação funcional Verificar conclusão, que reconcilia o mesmo comando. Se o pagamento já ocorreu, concluir cartão/parcelas sem novo Pix; se comprovadamente não ocorreu e a operação for cancelada, liberar reservas. Não liberar por relógio uma reserva cujo resultado financeiro ainda seja desconhecido. Após confirmação definitiva, replay devolve o mesmo comprovante201. Payload diferente com mesma chave continua409.

Concorrência entre saldo/empréstimo/cartão na mesma consulta nunca produz dois pagamentos. Concorrência de operações distintas na mesma conta não pode superar limite/capacidade pela soma de confirmações. Regras e interfaces de Sicoob permanecem próprias; dívida externa que chega durante uma simulação invalida sua aprovação antiga.

## 5. Medallion, Camada Semântica e rastreabilidade

- Painel consulta exposições de Cartões por HTTP, além do contexto de empréstimos de Operações. Ambos integram a fonte lógica CORE_BANESTES; permanecem as três fontes Bronze CORE_BANESTES/OPEN_FINANCE/SCR_BACEN. Não ler tabelas de Cartões diretamente no pipeline.
- Cada operação de cartão confirmada é uma dívida canônica CARTAO_PIX:<operacao_id>, com saldo financiado restante e parcelas por competência. Silver normaliza/deduplica e Gold incorpora dívida/parcela/renda/exposição sem duplicar operação, limite ou reserva. Limite total/disponível não é dívida. Campos adicionais de natureza/instrumento são documentados sem reinterpretar históricos existentes.
- Reservas incertas aparecem separadamente no contexto de capacidade, sem serem apresentadas como dívida liquidamente confirmada. Motor soma somente reservas ainda não representadas nas dívidas canônicas do snapshot Gold.
- Cartão financiado altera a capacidade das próximas ofertas/empréstimos e do próprio Pix. Mariana pode perder elegibilidade após cartão ou Sicoob; Pedro continua sujeito à prospectiva. Dashboard/consumidores corporativos recebem a mesma métrica, não um total calculado à parte no frontend.
- Evidências append-only de simular/reservar/confirmar/cancelar/reconciliar, com correlação, pais HTTP, versão, hash e guarda lógica de cinco anos. Persistir os comprovantes necessários sem PAN/CVV. Inspeção e histórico não reexecutam transações.
- Fluxo mostra APIs reais entre Pix, Cartões, Consentimentos, Motor, Painel e Operações, incluindo recuperação/compensação quando ocorrerem. Manter prefixos CHG-20, cadência, fontes e responsividade; não criar card para cálculo local ou etapa não executada.

## 6. Contratos REST implementados após aprovação

Todos usam o envelope existente, conta/sessão/correlação e validação Pydantic extra=forbid. Rotas internas exigem callers permitidos e comprovantes internos existentes; o App não pode autorizar reservas por parâmetros livres.

| Método e caminho novo | Acesso / dados principais |
| --- | --- |
| GET /api/v1/cartoes/{conta_id}/contexto | Interno Pix/Cartões/Motor: cartão fictício/status, política, limite total/usado/reservado/disponível e versão; sem PAN/CVV. |
| GET /api/v1/cartoes/regras/pix | Consulta técnica: política versionada, taxas/prazos/arredondamento e premissas demo. |
| POST /api/v1/cartoes/pix/simular | App da conta: consulta_id, valor_brl, prazo_meses; serviço confirma vínculo/valor da consulta, retorna simulacao_cartao_id, aprovada/resultado/motivos, cotação, antes/depois, limite e expiração. |
| GET /api/v1/cartoes/pix/simulacoes/{simulacao_cartao_id}/contexto | Interno Pix: simulação e comprovante correspondente, com conta/consulta/versões. |
| POST /api/v1/cartoes/pix/reservas | Interno Pix: simulação, reserva de capacidade e contextos comprovados; retorna reserva_id/estado/valor reservado. |
| GET /api/v1/cartoes/pix/reservas/{reserva_id} | Interno Pix: estado para recuperação; nunca avança a operação por leitura. |
| POST /api/v1/cartoes/pix/reservas/{reserva_id}/confirmar | Interno Pix com pagamento comprovado: operação/parcelas/limite; idempotente. |
| POST /api/v1/cartoes/pix/reservas/{reserva_id}/cancelar | Interno Pix com ausência definitiva de efeito: cancela/libera; não cancela compra confirmada. |
| GET /api/v1/cartoes/{conta_id}/operacoes-pix | App da conta: operações/competências/limite resultante. |
| GET /api/v1/cartoes/operacoes-pix/{operacao_cartao_id}/parcelas | App da conta: cronograma de parcelas e agrupamento por fatura futura. |
| GET /api/v1/cartoes/{conta_id}/exposicoes | Interno Painel: dívidas confirmadas canônicas, competências e revisão; reservas separadas. |
| POST /api/v1/motor/avaliacoes/cartao-pix | Interno Cartões/Pix: contextos comprovados de conta/fontes/autorização/cartão e cotação; árvore/prospectiva separada de empréstimo. |
| POST /api/v1/motor/capacidade/reservas | Interno Empréstimos/Cartões/Pix: revalida capacidade e reserva parcela atomicamente por conta; retorna comprovante/versão. |
| POST /api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/efetivar | Interno responsável: comprovante de efeito e identificador canônico, sem liberar capacidade antes de Gold observá-la. |
| POST /api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/cancelar | Interno responsável: prova de ausência definitiva de efeito. |
| GET /api/v1/operacoes/pix/consultas/{consulta_id}/resultado | Interno Pix: prova do resultado existente ou ausência definitiva, sem novo pagamento. |
| POST /api/v1/pix/{consulta_id}/reconciliar | App da conta ou recuperação autorizada: comando original, estado persistido, idempotência e comprovante201 ou pendente202. |

Formas de pagamento adiciona CARTAO, com limite/política e causas por instrumento; mantém SALDO/CREDITO para consumidores existentes. PixPayment aceita simulacao_cartao_id somente em CARTAO; simulacao_id de empréstimo somente em CREDITO; SALDO rejeita ambos. O valor e o cartão são conferidos na simulação/contexto, nunca aceitos como autorização do frontend. Resultados de cartão têm contrato_id=null e operacao_cartao_id/reserva_cartao_id próprios; não fingir um contrato_credito.

Operações /pix/efetivar recebe forma CARTAO e comprovante da reserva, sem incluir o cartão no ramo else de empréstimo. Consentimentos /avaliar documenta finalidade CARTAO_PIX; rotas de simulação/contratação de empréstimos mantêm seus enums/campos. APIs de capacidade e consumidores ganham campos de natureza/identificador canônico e reservas separados. Atualizar exemplos, /docs, regras e cenários/PDF pertinentes com os novos ramos.

## 7. BDD — Dado / Quando / Então

1. **CA67-01 — Três opções.** Dado Mariana com opt-ins eficazes, fontes e capacidade, quando confirmar CNPJ/valor elegível, então mostrar SALDO, CARTAO e CREDITO distintos; selecionar cartão não entra no formulário de empréstimo pessoal.
2. **CA67-02 — Autorizações independentes.** Dado Pix autorizado e Crédito pessoal recusado, quando avaliar, então cartão pode aparecer se elegível e empréstimo fica ausente com causa; com Pix recusado/carência ativa, não sugerir nenhum dos dois. Falta de fontes usa o fluxo CHG-22 sem autorização automática.
3. **CA67-03 — Cartão real.** Dado simulação de cartão aprovada, quando confirmar em 1x ou parcelado, então consumir o total financiado do limite, registrar Pix/operacao_cartao/parcelas uma vez, manter saldo e não criar contrato de empréstimo; parcelas futuras e soma exata consultáveis.
4. **CA67-04 — Empréstimo real.** Dado simulação de empréstimo aprovada, quando confirmar, então criar contrato/parcelas de Crédito pessoal e Pix, sem consumir limite do cartão. Valor abaixo do mínimo não é oferecido como empréstimo contratável.
5. **CA67-05 — Limite/custos.** Dado limite que cobre principal mas não total parcelado, quando simular/confirmar, então recusar sem pagamento/consumo; cotação em centavos, última parcela ajustada e limite antes/depois correspondem à política versionada.
6. **CA68-01 — Risco atual/prospectivo.** Dado Carlos vulnerável, Pedro com valor elevado ou Mariana após Sicoob/cartão, quando avaliar/confirmar, então respeitar opt-ins, 35%, residual e fontes; limites altos de cartão não contornam a avaliação.
7. **CA68-02 — Replay/conta/consulta.** Dado duplo clique, replay, troca de conta ou tentativa de duas formas na mesma consulta, quando efetivar, então produzir no máximo um Pix e um financiamento do instrumento correto, sem cruzar contas; payload divergente é409.
8. **CA68-03 — Concorrência.** Dado empréstimo e cartão concorrentes na mesma conta, quando reservar/confirmar, então limite e parcela agregada não ultrapassam a capacidade por decisões baseadas no mesmo snapshot; Gold e reservas não contam a mesma dívida duas vezes.
9. **CA68-04 — Falha definitiva.** Dado reserva existente e erro comprovado antes de pagar, quando compensar, então liberar limite/capacidade e preservar evidências, sem Pix/parcelas falsos.
10. **CA68-05 — Resultado desconhecido.** Dado timeout após possível pagamento, quando recuperar inclusive após reiniciar, então manter reservas enquanto incerto, reconciliar por resultado comprovado e concluir uma única operação sem reenviar dinheiro ou cancelar dívida efetiva.
11. **CA68-06 — Medallion compartilhado.** Dado Pix no cartão confirmado, quando Painel/App/Risco/CRM consultarem, então refletir a dívida canônica uma vez em Bronze/Silver/Gold; limite e reserva não viram dívida duplicada e decisões seguintes usam os mesmos dados.
12. **CA68-07 — Migração/ownership/auditoria.** Dado SQLite antigo com dados/evidências, quando migrar/reabrir/criar nova sessão, então preservar históricos/checksums/valores, criar cartões próprios uma vez, manter FKs/ownership e trilhas append-only de cinco anos; falha de migração faz rollback.
13. **CA68-08 — Apresentação/Colab.** Dado desktop/tablet/celular, quando simular/pagar/consultar parcelas/recuperar, então manter fontes, inline/no-store/proxy, Fluxo real com pais/IDs/status e inspeção sem replay, sem reintroduzir categorias ilustrativas.

## 8. Tarefas

- [x] **T-191** — Registrar a escolha explícita de duas opções e inventariar ausência de cartão/limite no modelo atual.
- [x] **T-192** — Especificar CHG-23, DDL, APIs, BDD, matriz de owners/dependências e sincronizar documentos-base antes do código.
- [x] **T-193** — Receber aprovação explícita do plano CHG-22/23 antes da implementação.
- [x] **T-194** — Executar CHG-22 e preservar baseline, backups, contratos/DDL/fixtures para a expansão financeira.
- [x] **T-195** — Implementar migração versionada e seeds de cartões/política sem reset de bancos existentes.
- [x] **T-196** — Criar módulo Cartões com schemas, cálculo/cotação, repositórios, contextos e consultas próprias.
- [x] **T-197** — Separar autorização CARTAO_PIX e avaliação de cartão no Motor, preservando as sete modalidades e contratos legados.
- [x] **T-198** — Implementar reservas atômicas de capacidade para financiamentos Banestes, vínculos canônicos e tratamento de Gold desatualizado.
- [x] **T-199** — Implementar reserva/confirmar/cancelar limite e parcelas de cartão idempotentes com contextos comprovados.
- [x] **T-200** — Evoluir Pix/Operações para três formas e comprovantes corretos, preservando exclusividade de consulta e saldo/contrato no instrumento correto.
- [x] **T-201** — Implementar saga persistida, resultado por consulta e recuperação pós-timeout/reinício sem duplo efeito.
- [x] **T-202** — Integrar exposições Cartões por HTTP a CORE_BANESTES/Medallion/Gold, reservas separadas e invalidação/revisão.
- [x] **T-203** — Implementar UI de cartão/parcelamento e consultas/resultado, empréstimo separado e causas por instrumento, sem categoria Cartões no Menu.
- [x] **T-204** — Atualizar OpenAPI/exemplos/docs/owners, regras e diagramas/PDF dos cenários pertinentes.
- [x] **T-205** — Validar treze BDD, cálculos/risco/consentimento/limite, integridade, falhas, concorrência e recuperação.
- [x] **T-206** — Validar migração antiga, rollback, restart, sessões, append-only e contratos incrementais/fixtures históricas.
- [x] **T-207** — Validar jornadas browser, Fluxo/Request/Response, fontes/responsividade e proxy inline/Colab notebook.
- [x] **T-208** — Executar regressão financeira completa e rechecagens justificadas; registrar resultados sem dupla contagem.
- [x] **T-209** — Sincronizar artefatos-base, guias, evidências e limites reais; preservar Constituição/privacidade.
- [x] **T-210** — Entregar localmente, sem commit/push/publicação nesta rodada.

Dependência: CHG-22 aprovado/concluído → migração/modelos → reservas/serviços → saga/Medallion/UI → contratos/cenários → BDD/regressão → entrega. Implementação, migrações e validação integral/rechecagem concluídas após aprovação explícita; sem publicação.


Refinamento técnico CHG-23 aprovado: migração 4 reconstrói Silver e sua linhagem, preservando todas as linhas, para remover o vínculo exclusivo ao catálogo de empréstimos. Cartão mantém produto/natureza CARTAO_PIX, sem criar uma oitava modalidade de ofertas. A versão 1 e os seus checksums permanecem intactos. As versões 2/3 cuidam do catálogo CNPJ e das oito tabelas/cartão.


## Encerramento local

229 testes distintos aprovados no consolidado de execução integral e rechecagem, sem pendências de falha/erro/ignorado. T-183…T-210 concluídas em conjunto nos CHGs22/23. [Relatório, BDD, migrações, capturas e limites](../../validation/chg23.md); [guia para testar](../../docs/pix-instrumentos.md). Constituição, fontes, imagens e fixtures históricas preservadas. A versão5 corrige o catálogo preservando o checksum da versão2 já aplicada; bancos novos e existentes convergem sem reset. SALDO/CREDITO mantêm os sete campos canônicos de idempotência anteriores: o campo opcional de cartão null não muda a impressão digital nem causa novo efeito. CHG-24 permanece proposta separada.
