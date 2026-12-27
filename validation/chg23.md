# CHG-22/23 — Pix com CNPJ, cartão e empréstimo separados

26/12/2026. Aprovados explicitamente pelo usuário por “Sim” antes da implementação. Entrega **local**; T-183…T-210 concluídas. Constituição preservada. A aprovação desses incrementos não se estende ao CHG-24.

## Resultado

**229 testes distintos aprovados no consolidado final; zero pendências de falha, erro ou teste ignorado**, em 679.527s somando a execução integral e a rechecagem. A execução integral terminou com227 aprovados, uma falha de foco no histórico e um erro de espera da Home nos testes CHG-19/21; após aguardar os eventos/telas correspondentes, os15 testes dos dois grupos passaram. Não foi alterado código de aplicação depois da execução integral. [Execução integral original](chg23-integral-results.json); [rechecagem15/15](chg23-recheck-results.json). O consolidado não equivale a uma segunda execução integral toda verde. [Resultados por identificador](chg23-results.json). Comando reproduzível: `.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -t . -v`. O runner local `artifacts/run_validation23.py` executa a mesma descoberta e grava o JSON. HTTP real sobre TCP/Uvicorn, Chromium/Playwright e bancos SQLite temporários; não são requisições financeiras à sessão do usuário.

Execuções intermediárias encontraram expectativas antigas de empréstimo abaixo do mínimo, comparação do placeholder inline, esperas de foco/polling e um caso de arredondamento com poucos centavos. Foram corrigidas as expectativas superadas pelo escopo e a divisão financeira, com rechecagens. O teste de apresentação pendente agora invalida o polling real antes de inserir sua fixture: sem alteração de comportamento de produção. No teste Android do CHG-21, aguardar apenas state.busy não esperava o clique assíncrono de navegação; o teste passou a aguardar a Home antes de iniciar a navegação local. O teste adicional de compatibilidade calcula independentemente o hash dos sete campos legados e verifica replay SALDO/CREDITO, inclusive novo campo null, sem novo efeito. As 180 combinações de centavos/prazos são subcasos de um teste, não 180 testes contabilizados. A contagem final é por ID e não soma reexecuções anteriores.

## Implementado

- CNPJ sintético estável compartilhado por seed/HTML inline, normalização com/sem máscara, destinatário empresarial fictício e confirmação obrigatória. E-mails históricos conservados; textos solicitados removidos sem mudar eficácia/carência.
- Causas por instrumento e autorização Open Finance dentro do Pix, com aceite/recusa, retorno à mesma consulta, expiração e reavaliação reais.
- SALDO, CARTAO e CREDITO são instrumentos distintos. Cartão tem política/limite/cotação/reservas/operação/parcelas próprias; empréstimo continua Crédito pessoal. Sem oitava modalidade de consentimento ou categoria Cartões ilustrativa no Menu.
- Cartão 1…12x, cálculo Price/centavos, soma exata, faturas futuras e total financiado consumindo limite. Avaliação atual/prospectiva e reservas compartilhadas impedem concorrência ultrapassar capacidade; Sicoob invalida aprovação antiga.
- Saga persistida Pix/Cartões/Motor/Operações com reservas, compensação somente por ausência comprovada, recuperação após timeout/reinício e HTTP202 pendente. Perda de resposta antes/depois do commit, reload e repetição preservam um Pix. SALDO/CREDITO preservam a impressão digital legada.
- Exposições de Cartões chegam ao Painel por HTTP, na fonte CORE_BANESTES; permanecem três fontes Bronze, Silver deduplicada e Gold compartilhado. Reserva observada/dívida não conta duas vezes. Projeções mensais de Operações filtram a instituição correspondente.
- OpenAPI3.0.3 validado com60 caminhos, 17 novos; módulos possuem tabelas próprias. Cenários/PDF e documentação de regras foram atualizados; o Fluxo mostra chamadas HTTP reais capturadas com seus IDs/pais.

## Rastreabilidade BDD

| Critério aprovado | Evidência automatizada principal |
| --- | --- |
| CA65-01 CNPJ/confirmar | test_ca65_01_cnpj_catalog_and_confirmation; browser CHG-23 |
| CA65-02 banco/compatibilidade | test_ca65_02_migration_preserves_old_data_and_reopen; test_legacy_pix_fingerprint_and_replay_remain_compatible |
| CA65-03 textos/carência | test_ca65_03_removed_text_and_reference_time; testes históricos de carência |
| CA66-01 consentimento contextual | test_ca66_01_contextual_consent_and_expiry; test_ca66_ui_refuse_then_accept_and_expired_query |
| CA66-02 motivos/bloqueios | test_ca66_02_concrete_causes_and_technical_failure; test_ca67_02_card_independent_of_loan_and_minimum |
| CA66-03 empréstimo verdadeiro | test_ca66_03_and_ca67_04_personal_loan_is_not_card |
| CA66-04 Fluxo/inline | test_ca66_04_and_ca68_08_real_http_parentage_and_inline; regressão browser/proxy |
| CA67-01 três formas | test_ca67_01_three_distinct_instruments; test_ca67_ca68_ui_three_forms_card_payment_and_parcels |
| CA67-02 consentimentos independentes | test_ca67_02_card_independent_of_loan_and_minimum |
| CA67-03 operação/parcelas | test_ca67_03_card_consumes_total_no_balance_or_loan; browser de pagamento/parcelas |
| CA67-04 empréstimo/mínimo | test_ca66_03_and_ca67_04_personal_loan_is_not_card; teste do mínimo |
| CA67-05 limite/custos | test_ca67_05_total_with_interest_can_exceed_limit; test_rounding_and_invoice_dates_all_card_terms |
| CA68-01 risco/prospectiva | test_ca68_01_sicoob_revokes_old_card_approval; test_debtor_and_saver_card_prospective_risk; test_changed_card_policy_invalidates_quote |
| CA68-02 replay/conta/consulta | test_ca68_02_replay_account_and_query_exclusivity; compatibilidade legada; browser de perda de rede |
| CA68-03 concorrência | test_ca68_03_concurrent_loan_card_capacity; test_two_card_queries_cannot_exceed_single_limit |
| CA68-04 compensação | test_ca68_04_definite_failure_releases_both_reserves; test_resume_without_payment_cancels_after_revocation |
| CA68-05 incerteza/recuperação | test_ca68_05_lost_response_restart_reconciles_once; test_pending_key_conflict_and_uncertainty_preserves_reserves; test_ca68_ui_pending_survives_browser_reload; test_browser_network_loss_before_and_after_payment |
| CA68-06 Medallion/Gold | test_ca68_06_gold_shared_and_reserve_not_double_counted; test_card_partial_confirmation_not_double_counted_in_risk |
| CA68-07 migração/owners/auditoria | test_ca68_07_old_schema_migration_rollback_audit_and_new_session; testes de ownership/DDL/append-only históricos |
| CA68-08 apresentação/Colab | test_ca68_responsive_fonts_and_new_screens; test_card_diagram_matches_quote_and_payment_tcp; suites browser/inline/proxy/notebook históricas |

Os testes incrementais estão em `tests/test_chg22_23.py` e `tests/test_chg23_browser.py`; a execução integral também cobre domínio, sete modalidades, decisões HTTP, auditoria/retencão, contratos, ferramentas, PDF, UI e regressões anteriores.

## Dados existentes e integridade

Migrações versionadas2…5: catálogo; oito tabelas novas/Pix; reconstrução Silver/linhagem; correção aditiva final do CNPJ. A versão2 intermediária já aplicada pelo reload conserva checksum/SQL; versão5 corrige só a chave do mesmo destinatário. Não apagar o banco nem reescrever histórico de migrações.

[Conferência do SQLite local e backup anterior à correção](chg23-runtime-migration.json): versões1…5, três sessões,104 evidências e seus hashes preservados, nenhum reset, checksums anteriores conservados e foreign_key_check sem violações. O backup anterior contém versões1…4 e as mesmas104 evidências. Pagamentos históricos nesse banco eram zero; o teste de migração usa dados financeiros/Silver/linhagem não vazios e falha deliberada para provar preservação e rollback, sem se apoiar em tabelas vazias.

[Conferência de integridade](chg23-integrity.json):25 fixtures históricas intactas e14 arquivos protegidos comparados. DDL da versão1, CSS, imagens/fontes, notebook e Constituição têm hashes preservados. Novos contratos/DDL/assets são overlays incrementais com validação dos hashes anteriores, sem substituir fixtures históricas. Manifesto de ownership evolui de27 para35 tabelas de domínio/infraestrutura, além de sqlite_sequence.

`AGENTS.md`, `material-apoio/` e SQLite runtime continuam ignorados pelo Git. Nenhuma captura privada ou dado pessoal real foi incorporado. `node --check app/static/js/app.js` e `pip check` passaram; a stack instalada permanece fixada. O guia oficial FastAPI instalado orientou a preservação dos contratos/clientes durante a evolução.

## Revisão visual e documentação

Sete viewports novos para cartão (1920×1080,1600×900,1366×768,1280×800,1024×768,768×1024,390×844), além das suites responsivas históricas. Fontes comparadas ao baseline; CSS inalterado. Captura `artifacts/browser/chg23-card-quote-1920.png` inspecionada: cotação/limite/parcelas e Fluxo completos, com rolagem interna para conteúdo longo. Não houve redução de fonte.

`output/pdf/fluxogramas-cenarios.pdf`:79 páginas A3 paisagem,13 cenários, catálogo CENARIOS-2; SC-10 ocupa44…64 e inclui empréstimo, cartão, recuperação e compensação. Todas as páginas rasterizadas foram inspecionadas em oito folhas de contato; páginas44,55,64 também em resolução ampliada, sem corte/sobreposição. Testes verificam texto, caixas, fonte mínima11pt, formato e paridade das sequências HTTP de empréstimo/cartão. Os diagramas são projeções didáticas, não chamadas realizadas.

[Guia das jornadas, contratos e recuperação](../docs/pix-instrumentos.md). API e página do servidor local na porta8000 responderam200, com no-store/recursos inline, CNPJ e rotas de cartão presentes. Abrir `http://127.0.0.1:8000` e recarregar com Ctrl+F5; usar Mariana e Pix R$1.000 para exercitar as três opções.

## Limites da entrega

Não executado no Colab/Drive/túnel público real nesta rodada; notebook/proxy/inline foram validados localmente. Monitores físicos de24/20 polegadas aguardam teste do usuário. Taxas/limites/CNPJ/fontes/pagamentos são sintéticos; IOF, tarifas, seguros e CET integral não foram modelados. Retenção é lógica append-only de cinco anos no protótipo, sem equivaler a armazenamento WORM operacional ou certificação regulatória. Evidência de conversa com áreas continua exigida pela governança, sem fabricar aprovação de áreas pelos testes.

Um processo/worker e uma porta, SQLite compartilhado com ownership lógico; não é implantação bancária distribuída. Sem commit/push ou publicação; esta versão chegará ao clone Colab após publicação autorizada em outra rodada. CHG-24 é a próxima proposta SDD e não altera esta implementação.
