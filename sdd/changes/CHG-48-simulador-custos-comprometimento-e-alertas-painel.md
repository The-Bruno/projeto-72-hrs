# CHG-48 — Simulador de custos, comprometimento futuro e alertas de risco no Painel de Dívidas (Res. BCB nº 601, Arts. 5º–8º)

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (42 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Concluir o **Painel de Dívidas Consolidadas (Resolução BCB nº 601)** entregando o **Simulador de Custos de Contratação de Crédito e Comprometimento da Renda** exigido pelos **Arts. 3º (IV), 5º, 6º, 7º e 8º** — já estruturado como motor reutilizável para as 7 modalidades de crédito nos próximos incrementos:

1. **Endpoint reutilizável `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular`:**
   - Recebe `{codigo_modalidade, valor_solicitado, quantidade_parcelas, consumidor?}` e usa a última posição consolidada Gold do cliente (ou consolida automaticamente com as fontes autorizadas se ainda não houver snapshot).
   - Calcula em centavos/`Decimal` (Tabela Price, zero `float`), aplicando taxas de referência por modalidade (com condição diferenciada automática para `CLT_PUBLICO` em Consignado e Empréstimo CLT) e retorna **todos os 5 incisos do Art. 6º**:
     - **I:** `valor_parcela`, `taxa_juros_mensal`, `total_juros`, `valor_total_pagar`;
     - **II:** `percentual_nova_parcela_pct` (% da renda comprometida pela nova parcela);
     - **III:** `comprometimento_atual_pct` → `comprometimento_projetado_pct` (todas as obrigações + nova parcela);
     - **IV:** `capacidade_mensal_residual` (valor em R$ livre por mês após todas as parcelas);
     - **V:** `evolucao_futura` (projeção de 6 meses futuros comparando cenário atual vs. com o novo crédito).
   - Emite automaticamente os **4 grupos de alertas de risco do Art. 7º**:
     - **I (`SUITABILITY`):** inadequação ao perfil (ex.: vínculo incompatível com Consignado/CLT, ou poupador com alta reserva simulando Crédito Pessoal caro);
     - **II (`AFFORDABILITY`):** capacidade mensal residual abaixo do mínimo existencial (`< R$ 600,00`);
     - **III (`ENDIVIDAMENTO_DESPROPORCIONAL`):** atraso ativo ou vulnerabilidade `ALTA`;
     - **IV (`COMPROMETIMENTO_40_PCT`):** comprometimento projetado `>= 40,00%`.
   - Informa também `recomendacao` (`APROVAVEL` | `ALERTA_SUITABILITY` | `BLOQUEADO_RISCO`) e `parcela_maxima_segura` (limite mensal mantendo comprometimento `< 40%` e mínimo existencial `>= R$ 600,00`).
   - Grava evidência imutável de 5 anos (`acao = 'SIMULACAO_CREDITO'`) em `evidencias_painel_dividas` (Art. 8º).
2. **Ação *self-service* `Simular novo crédito` no smartphone (linguagem amigável ao cliente):**
   - Novo item no final da tela `Painel de Dívidas`: **`Simular novo crédito ›`** (dispara apenas 1 bloco HTTP quando o usuário clicar em **`Simular custos e impacto`**).
   - Exibe os 4 KPIs (parcela, peso da nova parcela %, comprometimento antes → depois e renda mensal livre), alertas automáticos em destaque, **gráfico Chart.js de evolução futura (6 meses — atual vs. projetado + linha 40%)** e **checkbox de ciência formal** (Art. 6º, parágrafo único), sem jargões técnicos na tela do celular.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| DTO `PainelSimulationInput` (`app/models.py`), cálculo Price/projeção/alertas Art. 7º e auditoria 5 anos (`app/operations.py`) e rota `POST /api/v1/capacidades/painel-dividas/{id}/simular` (`app/main.py` — **30 caminhos / 32 operações**). | Efetivação/contratação das 7 modalidades de crédito (próximos incrementos individuais, começando por Saque FGTS). |
| Tela `Simular crédito` no smartphone com gráfico Chart.js de evolução futura e ciência formal (`app/static/js/app.js`, `app/static/css/style.css`). | Novas tabelas SQLite (reaproveita integralmente as 22 tabelas existentes, incluindo `semantic_painel_dividas` e `evidencias_painel_dividas`). |
| Testes BDD (API) e Playwright (navegador) cobrindo os 3 perfis (Carlos, Mariana e Pedro). | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-132** · Expor `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` (isolado por `X-Cliente-ID`) calculando em `Decimal`/centavos parcela, peso percentual da nova parcela, comprometimento consolidado antes→depois, capacidade mensal residual em R$, `parcela_maxima_segura` e série de 6 meses de `evolucao_futura` (Res. BCB nº 601, Art. 6º, I–V).
- **RF-133** · Emitir alertas automáticos conforme Res. BCB nº 601, Art. 7º (I `SUITABILITY`, II `AFFORDABILITY`, III `ENDIVIDAMENTO_DESPROPORCIONAL`, IV `COMPROMETIMENTO_40_PCT` quando `>= 40,00%`), gravando cada simulação na tabela *append-only* `evidencias_painel_dividas` com retenção de 5 anos e `hash_sha256` (Art. 8º).
- **RF-134** · Adicionar a opção *self-service* **`Simular novo crédito`** na tela `Painel de Dívidas`, exibindo os resultados em linguagem amigável ao cliente, gráfico Chart.js de evolução futura (atual vs. com o novo crédito + linha 40%) e checkbox de ciência formal (Art. 6º, parágrafo único).
- **RNF-56** · Preservar 22 tabelas SQLite, OpenAPI 3.0.3 válido (**30 caminhos / 32 operações**), ausência de jargões técnicos no smartphone, precisão exata sem `float` e Constituição intacta.

## 3. Critérios de aceite (BDD)

1. **CA132-01 — Mariana saudável (`10%`) simulando valor moderado vs. valor que ultrapassa 40%.** Dada Mariana (`salário R$ 6.000,00`, comprometimento atual `10,00%` com Open Finance + SCR autorizados); Quando simular `CONSIGNADO` de `R$ 6.000,00` em `12x` (taxa diferenciada `CLT_PUBLICO`); Então retorna `HTTP 200` com `valor_parcela`, `percentual_nova_parcela_pct`, `comprometimento_atual_pct = "10.00"`, `comprometimento_projetado_pct < 25.00`, `alerta_40_pct_projetado = false`, `recomendacao = "APROVAVEL"`, 6 meses em `evolucao_futura` e evidência gravada em `evidencias_painel_dividas` (`acao = 'SIMULACAO_CREDITO'`). Quando simular `CREDITO_PESSOAL` de `R$ 25.000,00` em `12x`; Então `comprometimento_projetado_pct >= 40.00`, dispara alerta `COMPROMETIMENTO_40_PCT` (Art. 7º, IV) e `recomendacao = "BLOQUEADO_RISCO"`.
2. **CA133-01 — Alertas de suitability (Pedro) e vulnerabilidade/40% (Carlos).** Dado Pedro (`SERVIDOR_ESTATUTARIO`, `R$ 50.000,00` em poupança) simulando `CREDITO_PESSOAL` moderado (`R$ 2.000,00` em `12x`); Então dispara alerta `SUITABILITY` (Art. 7º, I). Dado Carlos (`50,00%` já comprometido com Open Finance + SCR) simulando `CREDITO_PESSOAL` de `R$ 1.000,00` em `12x`; Então dispara `COMPROMETIMENTO_40_PCT` e `ENDIVIDAMENTO_DESPROPORCIONAL`, retornando `recomendacao = "BLOQUEADO_RISCO"`.
3. **CA134-01 — Fluxo completo no navegador com gráfico futuro e ciência formal.** Dada Mariana abrindo `Painel de Dívidas → Simular novo crédito`; Quando preencher `R$ 25.000,00` em `12` parcelas de `Crédito Pessoal` e clicar em **`Simular custos e impacto`**; Então o Fluxo mostra 1 bloco (`POST /api/v1/capacidades/painel-dividas/2/simular`), a tela exibe antes→depois, o alerta de **40%**, o gráfico `<canvas id="sim-future-chart">` ativo em Chart.js, o checkbox de ciência formal e nenhum jargão técnico no smartphone.

## 4. Tarefas ordenadas

- [x] **T-358** — Especificar o Simulador de Custos, Projeção Futura e Alertas de Risco (Arts. 5º–8º) em `CHG-48` e sincronizar documentos-base SDD.
- [x] **T-359** — Obter aprovação explícita do usuário para `CHG-48`.
- [x] **T-360** — Implementar `PainelSimulationInput`, cálculo Price/alertas Art. 7º/projeção futura/auditoria 5 anos e rota `POST /api/v1/capacidades/painel-dividas/{id}/simular` em `app/models.py`, `app/operations.py`, `app/http.py` e `app/main.py`.
- [x] **T-361** — Implementar a tela `Simular crédito` com gráfico Chart.js de evolução futura e ciência formal em `app/static/js/app.js`, mais `README.md`/`app/README.md`.
- [x] **T-362** — Adicionar testes BDD e Playwright (`tests/test_acceptance_sdd.py`, `tests/test_browser.py`), rodar `pytest` completo (42 aprovados), registrar `validation/chg48.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-48](../../validation/chg48.md).
