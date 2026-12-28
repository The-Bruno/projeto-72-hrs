# CHG-49 — Modalidade #1: Saque FGTS (Simular com Painel de Dívidas, Bloqueio na Caixa e Contratação)

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (44 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Implementar a primeira modalidade de crédito completa de ponta a ponta (**#1 mais fácil — Saque FGTS: Antecipação do Saque-Aniversário**), já integrada à capacidade reutilizável do **Painel de Dívidas (Res. BCB nº 601, Art. 5º)** e à **API Externa simulada da Caixa (`↗ EXTERNO · Caixa`)**:

1. **Evolução aditiva do banco (`emprestimos.codigo_modalidade`):**
   - Adicionar coluna aditiva `codigo_modalidade TEXT NOT NULL DEFAULT 'CREDITO_PESSOAL'` em `emprestimos` (com migração segura `ALTER TABLE` em `Database.ensure_columns`, mantendo 22 tabelas sem perda de dados).
   - Exibir o nome amigável da modalidade em **Meus contratos** (`Saque FGTS`, `Crédito Pessoal`, etc.).
2. **Novo endpoint externo simulado da Caixa (`POST /external/caixa/v1/fgts/{id_cliente}/bloquear`):**
   - Sinalizado no Fluxo como **`↗ EXTERNO · Caixa`**.
   - Valida `saque_aniversario_ativo = 1` e `saldo_disponivel >= valor_bloqueio`, deduz `valor_bloqueio` de `saldos_fgts.saldo_disponivel` atomicamente e devolve o saldo disponível restante e código de trava.
3. **Simulação integrada (`POST /api/v1/clientes/{id_cliente}/saque-fgts/simular`):**
   - Encadeia via HTTP loopback real:
     1. `GET /api/v1/clientes/{id}/fgts` → **`GET /external/caixa/v1/fgts/{id}` (`↗ EXTERNO · Caixa`)** *(respeitando consentimento `CAIXA_FGTS` ativo — `403` se revogado)*;
     2. **`POST /api/v1/capacidades/painel-dividas/{id}/simular`** (`consumidor = "MOTOR_CREDITO_FGTS"` — cumpre o Art. 5º da Res. 601 e evidencia a capacidade reutilizável no Fluxo em tempo real!).
   - Calcula em centavos/`Decimal` (taxa `1,79% a.m.`, prazo de `1` a `3` parcelas anuais descontadas do saldo FGTS sem debitar a conta corrente) o `valor_total_bloqueio_fgts`, o cronograma anual e o saldo FGTS restante estimado.
   - Bloqueia com `HTTP 422` (`SALDO_FGTS_INSUFICIENTE`) se `valor_total_bloqueio_fgts > saldo_disponivel`, informando `valor_liquido_maximo` disponível para aquele prazo.
   - Para perfis vulneráveis com FGTS elegível (ex.: Carlos Devedor), mantém os alertas de risco do Painel de Dívidas visíveis (transparência Art. 7º) permitindo contratação garantida pelo próprio saldo FGTS até o limite disponível.
4. **Contratação efetiva (`POST /api/v1/clientes/{id_cliente}/saque-fgts/contratar`):**
   - Exige `ciente_condicoes: true` (ciência formal — Res. 601, Art. 6º, parágrafo único) e conta de destino ativa do titular.
   - Revalida FGTS via Caixa + simula no Painel de Dívidas + dispara **`POST /external/caixa/v1/fgts/{id}/bloquear` (`↗ EXTERNO · Caixa`)**.
   - Em transação SQLite atômica: cria contrato em `emprestimos` (`codigo_modalidade = 'SAQUE_FGTS'`, `status_emprestimo = 'APROVADO'`), grava `1..3` parcelas anuais em `parcelas_emprestimo`, credita `valor_solicitado` na conta (`saldo_atual += valor_solicitado`) e lança `EMPRESTIMO_CREDITO` no extrato (`transacoes`).
5. **Jornada completa na tela `Empréstimos → Saque FGTS` (linguagem amigável ao cliente):**
   - Formulário de simulação (valor desejado + 1 a 3 anos antecipados) → resumo da simulação + cronograma anual + alertas do Painel + checkbox de ciência formal → botão **`Contratar Saque FGTS`** → tela de sucesso com novo saldo da conta, novo saldo disponível FGTS e atalhos **`Visualizar parcelas`** e **`Ver extrato`**.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Coluna aditiva `emprestimos.codigo_modalidade` (migração segura; 22 tabelas preservadas). | Contratação das demais 6 modalidades (Antecipação 13º/IR, CLT, Consignado, Pessoal, Veículos/Bens, Imobiliário — etapas individuais seguintes). |
| 3 novas rotas REST (**33 caminhos / 35 operações** OpenAPI 3.0.3): `saque-fgts/simular`, `saque-fgts/contratar` e `/external/caixa/v1/fgts/{id}/bloquear`. | Quitação/pagamento antecipado de parcelas do Saque FGTS. |
| Fluxo completo no smartphone (`Empréstimos → Saque FGTS` e rótulo de modalidade em `Meus contratos`), sem jargões técnicos no celular. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-135** · Adicionar `codigo_modalidade` em `emprestimos` (com migração aditiva segura para bancos anteriores) e expor o endpoint externo simulado `POST /external/caixa/v1/fgts/{id_cliente}/bloquear` (`↗ EXTERNO · Caixa`), reduzindo `saldos_fgts.saldo_disponivel` atomicamente.
- **RF-136** · Expor `POST /api/v1/clientes/{id_cliente}/saque-fgts/simular` encadeando para `/fgts` (→ Caixa) e `/capacidades/painel-dividas/{id}/simular` (`consumidor = "MOTOR_CREDITO_FGTS"`), validando consentimento `CAIXA_FGTS` (`403`), elegibilidade (`422 FGTS_INELEGIVEL`) e suficiência de saldo FGTS (`422 SALDO_FGTS_INSUFICIENTE` com `valor_liquido_maximo`).
- **RF-137** · Expor `POST /api/v1/clientes/{id_cliente}/saque-fgts/contratar` exigindo `ciente_condicoes: true`, conta ativa do titular, bloqueio na Caixa (`POST /external/caixa/v1/fgts/{id}/bloquear`), gravação atômica de contrato (`SAQUE_FGTS`) + parcelas anuais + crédito `EMPRESTIMO_CREDITO` no extrato/saldo (`HTTP 201`).
- **RF-138** · Integrar simulação, ciência formal, contratação, confirmação com visualização de parcelas/extrato e rótulo `Saque FGTS` em **Meus contratos** na UI do smartphone (sem jargões técnicos).
- **RNF-57** · Preservar 22 tabelas SQLite, OpenAPI 3.0.3 válido (**33 caminhos / 35 operações**), precisão exata em centavos/`Decimal`, rastreabilidade causal completa no Fluxo em tempo real e Constituição intacta.

## 3. Critérios de aceite (BDD)

1. **CA136-01 — Simulação Saque FGTS encadeada com Caixa e Painel de Dívidas, mais bloqueios de autorização e saldo.** Dado Carlos sem autorização `CAIXA_FGTS`; Quando chamar `POST /api/v1/clientes/1/saque-fgts/simular`; Então retorna `HTTP 403` sem chamar a Caixa. Após autorizar `CAIXA_FGTS`, quando simular `R$ 1.000,00` em `2` anos; Então retorna `HTTP 200` com cronograma de 2 parcelas anuais, `valor_total_bloqueio_fgts <= 4500.00`, e o trace mostra `/saque-fgts/simular`, `/fgts`, `/external/caixa/v1/fgts/1` (`↗ EXTERNO · Caixa`) e `/capacidades/painel-dividas/1/simular`. Quando simular `R$ 4.500,00` em `3` anos (juros fazem o bloqueio superar o saldo disponível); Então retorna `HTTP 422` (`SALDO_FGTS_INSUFICIENTE`). Para Pedro (sem FGTS), retorna `HTTP 422` (`FGTS_INELEGIVEL`).
2. **CA137-01 — Contratação efetiva bloqueia saldo na Caixa, cria contrato/parcelas e credita conta atomicamente.** Dado Carlos com `CAIXA_FGTS` autorizado; Quando contratar `R$ 1.000,00` em `2` anos com `ciente_condicoes: true` para a conta `1`; Então retorna `HTTP 201`, o trace inclui `POST /external/caixa/v1/fgts/1/bloquear` (`↗ EXTERNO · Caixa`), o saldo da conta `1` sobe de `R$ 1.000,00` para `R$ 2.000,00` com lançamento `EMPRESTIMO_CREDITO` no extrato, o `saldo_disponivel` na Caixa diminui pelo `valor_total_bloqueio_fgts`, e `GET /api/v1/clientes/1/emprestimos` lista o novo contrato `SAQUE_FGTS` (`APROVADO`) com 2 parcelas anuais `PENDENTE`. Sem `ciente_condicoes: true`, retorna `HTTP 422`.
3. **CA138-01 — Jornada completa Saque FGTS no navegador.** Dado Carlos no navegador acessando **Empréstimos → Saque FGTS** (autorizando Caixa); Quando simular `R$ 1.000,00` em `2` anos, marcar a ciência formal e clicar em **`Contratar Saque FGTS`**; Então exibe **Saque FGTS contratado** com saldo `R$ 2.000,00`, o Fluxo destaca `↗ EXTERNO · Caixa` (incluindo `/bloquear`), clicar em **`Visualizar parcelas`** exibe 2 parcelas anuais `Pendente`, e em **Meus contratos** o contrato aparece como `Saque FGTS`.

## 4. Tarefas ordenadas

- [x] **T-363** — Especificar simulação, bloqueio externo na Caixa, contratação atômica e jornada UI do **Saque FGTS** em `CHG-49`, sincronizando documentos-base SDD.
- [x] **T-364** — Obter aprovação explícita do usuário para `CHG-49`.
- [x] **T-365** — Adicionar coluna aditiva `codigo_modalidade` em `emprestimos` (`app/schema.sql`, `app/database.py`), DTOs (`app/models.py`), sanitização (`app/http.py`) e regras/rotas (`app/operations.py`, `app/main.py`).
- [x] **T-366** — Implementar simulação, ciência formal, contratação, confirmação e rótulo de modalidade em **Meus contratos** em `app/static/js/app.js`, mais `README.md`/`app/README.md`.
- [x] **T-367** — Adicionar testes BDD e Playwright (`tests/test_acceptance_sdd.py`, `tests/test_browser.py`), rodar `pytest` completo (44 aprovados), registrar `validation/chg49.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-49](../../validation/chg49.md).
