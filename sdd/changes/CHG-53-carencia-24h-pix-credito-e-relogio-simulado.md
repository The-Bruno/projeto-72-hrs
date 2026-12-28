# CHG-53 — Bloqueio real da carência de 24h no Crédito no Pix (Res. 603) e Relógio Simulado (+24h)

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (47 testes) e publicado em `origin/main`.**

## 1. Objetivo e escopo

Concluir **100% da Resolução BCB nº 603** impondo na prática a **janela obrigatória de carência de 24 horas** após a autorização de **Ofertas de crédito no Pix (`CREDITO_NO_PIX`)**, acompanhada de um controle de **Relógio Simulado** no menu **`Opções`** que avança a data exibida na barra superior do smartphone (`01/07/2027` → `02/07/2027`):

1. **Relógio Simulado da Demo (backend em memória, zerado no reset):**
   - Data/hora base fixa na entrada em vigor das resoluções: `2027-07-01T09:41:00Z` (`data_referencia = "2027-07-01"`, `offset_horas = 0`).
   - Novas rotas técnicas (isentas de poluir o Fluxo bancário, assim como `/api/v1/demo/reset`):
     - `GET /api/v1/demo/relogio` → retorna `{data_referencia, agora_simulado, offset_horas}`;
     - `POST /api/v1/demo/relogio/avancar` (`{"horas": 24}`) → avança o relógio simulado (`1 <= horas <= 720`) e retorna o novo estado.
   - `POST /api/v1/demo/reset` zera `offset_horas = 0`, retornando a data para `2027-07-01`.
2. **Bloqueio efetivo da carência de 24h (Res. BCB nº 603):**
   - Ao autorizar `CREDITO_NO_PIX` em `POST /api/v1/clientes/{id}/preferencias-ofertas`, o campo `carencia_ate` passa a ser calculado sobre o relógio simulado (`agora_simulado + 24h`, ex.: `2027-07-02T09:41:00Z`), mantendo o registro *append-only* de 5 anos e `hash_sha256` intactos.
   - `GET /api/v1/clientes/{id}/preferencias-ofertas` e `POST /api/v1/pix/consultas` passam a retornar também `credito_no_pix_em_carencia` (`bool`), `credito_no_pix_liberado` (`bool`), `carencia_ate` (`str | None`) e a `data_referencia` atual do relógio simulado.
   - Em `POST /api/v1/pix/transferencias` com `forma_pagamento = "CARTAO_CREDITO"`:
     - Sem consentimento `CREDITO_NO_PIX` → mantém `HTTP 403 CREDITO_NO_PIX_NAO_AUTORIZADO`;
     - Com consentimento `CREDITO_NO_PIX` mas `agora_simulado < carencia_ate` → retorna **`HTTP 403 CARENCIA_24H_ATIVA`** com mensagem amigável indicando a data de liberação;
     - Quando `agora_simulado >= carencia_ate` → efetiva normalmente com desconto no limite do cartão e crédito na conta destino.
3. **Experiência no Smartphone e menu `Opções`:**
   - Adicionar botão **`Avançar +24h (Res. 603)`** no menu **`Opções`** (fora da tela do smartphone, preservando a fidelidade visual do app bancário real).
   - Ao clicar em **`Avançar +24h (Res. 603)`**: atualiza imediatamente **`#phone-date`** na barra de notificações (`01/07/2027` → `02/07/2027`), exibe aviso discreto com a nova data e, caso o usuário esteja na tela de confirmação do Pix ou em Preferências de Ofertas, atualiza a tela na hora liberando o cartão.
   - Na tela de confirmação do Pix (`recipient`), quando o cliente autorizou `CREDITO_NO_PIX` mas ainda está na carência de 24h, exibir aviso amigável ao cliente (*"Cartão de crédito no Pix em carência de 24h — liberado a partir de DD/MM/AAAA"*) mantendo apenas **Saldo da conta** selecionável até o prazo vencer.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Relógio simulado (`GET /api/v1/demo/relogio`, `POST /api/v1/demo/relogio/avancar`) e reset para `2027-07-01`. | Alterações de schema SQLite (22 tabelas preservadas). |
| Bloqueio `HTTP 403 CARENCIA_24H_ATIVA` no Pix com cartão durante a carência de 24h e liberação após `+24h`. | Disparo de ofertas ativas da Res. 602 ou novas modalidades de crédito (`Antecipação 13º/IR` em diante). |
| Botão `Avançar +24h (Res. 603)` em `Opções`, atualização ao vivo de `#phone-date` e aviso amigável na tela Pix. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-145** · Disponibilizar relógio simulado da demonstração com base em `2027-07-01T09:41:00Z`, rotas `GET /api/v1/demo/relogio` e `POST /api/v1/demo/relogio/avancar` (`horas` entre `1` e `720`) e restauração automática para `2027-07-01` em `POST /api/v1/demo/reset`.
- **RF-146** · Calcular `carencia_ate` de `CREDITO_NO_PIX` a partir do relógio simulado (`+24h`), bloquear `POST /api/v1/pix/transferencias` com `forma_pagamento="CARTAO_CREDITO"` retornando `HTTP 403 CARENCIA_24H_ATIVA` enquanto `agora_simulado < carencia_ate`, e liberar automaticamente quando `agora_simulado >= carencia_ate`.
- **RF-147** · Adicionar `Avançar +24h (Res. 603)` no menu `Opções` atualizando a data na barra superior do smartphone (`#phone-date`), exibindo aviso claro de carência na tela de Pix antes de 24h e liberando a opção de cartão imediatamente após avançar 24h.
- **RNF-61** · Preservar as 22 tabelas SQLite, o registro *append-only* de 5 anos em `consentimentos_ofertas`, a linguagem amigável no smartphone, o payload leve (`< 1 MB` / `< 450 KB` gzip) e a Constituição intacta; atualizar o inventário OpenAPI 3.0.3 para **35 caminhos / 37 operações**.

## 3. Critérios de aceite (BDD)

1. **CA145-01 — Relógio simulado e reset.** Dado o servidor iniciado em `2027-07-01`; Quando chamar `POST /api/v1/demo/relogio/avancar` com `{"horas": 24}`; Então `GET /api/v1/demo/relogio` retorna `data_referencia == "2027-07-02"` e `offset_horas == 24`; Quando chamar `POST /api/v1/demo/reset`; Então retorna para `data_referencia == "2027-07-01"` e `offset_horas == 0`.
2. **CA146-01 — Bloqueio real da carência de 24h no Pix com cartão e liberação após +24h.** Dado Mariana (cartão ativo `R$ 4.000,00`) autorizando `CREDITO_NO_PIX` em `01/07/2027`; Quando tentar `POST /api/v1/pix/transferencias` com `forma_pagamento: "CARTAO_CREDITO"` ainda em `01/07/2027`; Então o servidor recusa com `HTTP 403 CARENCIA_24H_ATIVA` sem alterar saldo nem limite; Quando avançar `+24h` (`02/07/2027`) e repetir o Pix com cartão; Então efetiva `HTTP 201` descontando o limite do cartão e creditando o destinatário.
3. **CA147-01 — Atualização da data na barra do celular e fluxo E2E no Chromium.** Dado Mariana no navegador após autorizar `CREDITO_NO_PIX` em `01/07/2027`; Quando abrir a tela de confirmação do Pix; Então vê aviso de carência de 24h até `02/07/2027` sem poder marcar o cartão; Quando clicar em `Opções → Avançar +24h (Res. 603)`; Então `#phone-date` muda para `02/07/2027`, a opção **Cartão de crédito** fica habilitada e o Pix é concluído com sucesso; após `Resetar Demo`, `#phone-date` volta para `01/07/2027`.

## 4. Tarefas ordenadas

- [x] **T-381** — Especificar `CHG-53` (carência real de 24h no Pix + relógio simulado `+24h` com atualização da data na barra do celular) e sincronizar os documentos-base SDD.
- [x] **T-382** — Obter aprovação explícita do usuário para `CHG-53` e autorização para publicação em `origin/main`.
- [x] **T-383** — Implementar relógio simulado e trava `CARENCIA_24H_ATIVA` em `app/models.py`, `app/operations.py`, `app/main.py` e `app/http.py`.
- [x] **T-384** — Implementar `Avançar +24h (Res. 603)` em `app/templates/index.html`, atualização de `#phone-date` e aviso/liberação na tela Pix em `app/static/js/app.js`.
- [x] **T-385** — Atualizar/adicionar testes BDD e Playwright, rodar suíte completa `pytest` (47 aprovados), registrar `validation/chg53.md`, commitar, publicar `origin/main` e reiniciar servidor local.
