# CHG-46 — Tela self-service do Painel de Dívidas (Res. BCB nº 601), consentimento Open Finance/SCR e gráficos Chart.js

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (41 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Conectar o banner **`Painel de Dívidas`** da Home (e o acesso via **Menu**) à capacidade corporativa reutilizável criada no `CHG-45`, em um formato ***self-service* sob demanda** dentro do smartphone que atende integralmente aos **Arts. 3º, 4º, 7º e 8º da Resolução BCB nº 601** mantendo o **Fluxo em tempo real** limpo:

1. **Tela principal `Painel de Dívidas` (`GET /api/v1/capacidades/painel-dividas/{id}?consumidor=APP_PF_BANESTES`):**
   - **Resumo Gold:** exibe Dívida Total (com quebra *A vencer* e *Vencido*), **Comprometimento mensal (%)** com barra visual marcando o limiar de **40%**, Parcela mensal total, Capacidade residual (R$) e badge de vulnerabilidade (`BAIXA` / `MODERADA` / `ALTA`).
   - **Alertas de Risco (Art. 7º):** renderiza automaticamente os alertas retornados pela capacidade (`COMPROMETIMENTO_40_PCT`, `OBRIGACOES_VENCIDAS`, `ENDIVIDAMENTO_DESPROPORCIONAL`) com referência ao artigo da norma.
   - **Resumo transparente do pipeline Medallion e auditoria:** exibe contagem `Bronze → Silver (duplicatas removidas) → Gold` e referência à retenção de 5 anos.
2. **Conexão *self-service* sob demanda a Open Finance e SCR (Art. 3º, § 5º):**
   - Exibe o status das 3 fontes (`Banestes ✓`, `Open Finance · Bacen`, `SCR · Bacen`).
   - Fontes externas ainda não autorizadas exibem botão **`Conectar`**, que abre o mesmo modal auditável `#consent-modal`, registra `CONCEDIDA` em `autorizacoes_servicos_externos` e recarrega o Painel disparando `↗ EXTERNO · Open Finance · Bacen` e/ou `↗ EXTERNO · SCR · Bacen` no Fluxo em tempo real.
   - Revogação continua centralizada em **Menu → Autorizações externas** (já listando `OPEN_FINANCE` e `SCR`).
3. **Sub-tela `Detalhamento e filtros` (Art. 4º, § 1º, I–II e § 2º):**
   - Aberta sob demanda sem novas chamadas HTTP redundantes, com selects de filtro por **Instituição** e por **Modalidade**, exibindo para cada obrigação: instituição, tipo (`Operação de crédito`, `Cartão pós-pago`, `Cheque especial`, `Outros créditos`), saldo devedor nominal, vincendo vs. vencido, parcela mensal, parcelas vincendas, data-base/critério de apuração e badge de deduplicação Silver quando aplicável.
4. **Sub-tela `Gráficos de evolução` (Art. 4º, § 1º, III — Chart.js inline):**
   - Dispara **`GET /api/v1/capacidades/painel-dividas/{id}/evolucao?consumidor=APP_PF_BANESTES`** (**1 único bloco** no Fluxo) somente quando o usuário clicar em **`Gráficos de evolução`**.
   - Renderiza dois gráficos interativos usando **Chart.js** já embutido inline:
     - **Evolução da dívida consolidada (R$)** nos últimos 6 meses;
     - **Evolução do comprometimento mensal (%)** nos últimos 6 meses com linha de referência em **40%**.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Telas `Painel de Dívidas`, `Detalhamento e filtros` e `Gráficos de evolução` (Chart.js) em `app/static/js/app.js` e estilos em `app/static/css/style.css`. | Alterações de backend, banco SQLite ou contratos REST (22 tabelas e **29 caminhos / 31 operações** preservados integralmente). |
| Fluxo de consentimento sob demanda para `OPEN_FINANCE` e `SCR` via `#consent-modal` dentro do Painel + item `Painel de Dívidas` no Menu. | Simulador de custos e impacto futuro (`POST .../simular` — `CHG-47`) e contratação das 7 modalidades de crédito. |
| Atualização do subtítulo do banner na Home (removendo "ainda não implementado") e testes Playwright completos. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-126** · Ligar o banner `Painel de Dívidas` da Home e o item `Painel de Dívidas` do Menu à chamada `GET /api/v1/capacidades/painel-dividas/{id}?consumidor=APP_PF_BANESTES`, exibindo KPIs Gold, barra de comprometimento com marca de 40%, alertas de risco (Art. 7º), resumo Bronze/Silver/Gold e status das fontes.
- **RF-127** · Permitir conectar **Open Finance** e **SCR** sob demanda dentro da tela do Painel por meio do modal auditável `#consent-modal` (`POST /api/v1/clientes/{id}/autorizacoes-externas`), recarregando o Painel em seguida para exibir os cards `↗ EXTERNO · Open Finance · Bacen` e `↗ EXTERNO · SCR · Bacen` no Fluxo em tempo real.
- **RF-128** · Oferecer a sub-tela *self-service* **Detalhamento e filtros** com filtros por **Instituição** e **Modalidade** e exibição individualizada de vincendos, vencidos, saldo devedor nominal, parcelas vincendas, critério/data-base e badge de deduplicação Silver.
- **RF-129** · Oferecer a sub-tela *self-service* **Gráficos de evolução** que chama sob demanda `GET /api/v1/capacidades/painel-dividas/{id}/evolucao` e renderiza os 2 gráficos Chart.js (evolução da dívida em R$ e evolução do comprometimento mensal em % com linha de alerta de 40%).
- **RNF-54** · Preservar 22 tabelas SQLite, **29 caminhos / 31 operações** OpenAPI 3.0.3, entrega 100% inline (Chart.js local sem CDN externa), scroll/responsividade dentro do smartphone e Constituição.

## 3. Critérios de aceite (BDD)

1. **CA126-01 — Abertura limpa do Painel (1 bloco interno) e conexão sob demanda a Open Finance + SCR.** Dado Carlos sem autorizações Open Finance/SCR clicando no banner `Painel de Dívidas` na Home; Então o Fluxo mostra 1 bloco (`/api/v1/capacidades/painel-dividas/1`) e a tela exibe `CORE_BANESTES` + botões `Conectar` para Open Finance e SCR. Quando clicar em `Conectar` para **Open Finance** e confirmar no modal, e depois em `Conectar` para **SCR** e confirmar; Então o Fluxo passa a exibir os blocos externos `↗ EXTERNO · Open Finance · Bacen` e `↗ EXTERNO · SCR · Bacen`, o comprometimento sobe para **`50,00%`**, o alerta de **40%** fica visível e o resumo Medallion indica `1 duplicata removida`.
2. **CA128-01 — Detalhamento individual e filtros por instituição e modalidade.** Dado Carlos no Painel consolidado (5 contratos); Quando clicar em **Detalhamento e filtros**; Então lista as 5 obrigações (incluindo `Cheque especial`, `Cartão pós-pago` e badge `Deduplicado` em `SICOOB-FIN-001`), e ao filtrar por Instituição `SICOOB` reduz para 3 itens e por Modalidade `CHEQUE_ESPECIAL` reduz para 1 item.
3. **CA129-01 — Gráficos Chart.js sob demanda.** Dado Carlos no Painel consolidado; Quando clicar em **Gráficos de evolução**; Então o Fluxo dispara apenas 1 bloco (`/api/v1/capacidades/painel-dividas/1/evolucao`) e a tela renderiza os 2 elementos `<canvas>` com gráficos Chart.js ativos (Evolução da Dívida e Comprometimento % com linha de 40%).

## 4. Tarefas ordenadas

- [x] **T-350** — Especificar tela *self-service* do Painel de Dívidas, conexão Open Finance/SCR, detalhamento com filtros e gráficos Chart.js em `CHG-46`, sincronizando documentos-base SDD.
- [x] **T-351** — Obter aprovação explícita do usuário para `CHG-46`.
- [x] **T-352** — Implementar telas `debtPanel`, `debtDetails`, `debtCharts` (Chart.js), consentimento contextual de `OPEN_FINANCE`/`SCR` e estilos em `app/static/js/app.js` e `app/static/css/style.css`.
- [x] **T-353** — Atualizar e adicionar testes Playwright em `tests/test_browser.py`, rodar `pytest` completo (41 aprovados), registrar `validation/chg46.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-46](../../validation/chg46.md).
