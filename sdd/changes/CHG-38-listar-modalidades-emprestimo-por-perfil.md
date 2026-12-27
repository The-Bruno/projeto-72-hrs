# CHG-38 — Listagem visual das modalidades de empréstimo por perfil (somente leitura)

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4), com listagem no padrão visual do Menu. Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Ao clicar em **Empréstimos** na tela inicial (ou no Menu), exibir a lista das **7 modalidades de crédito** disponíveis/indisponíveis para o cliente logado, usando seus **dados profissionais (`tipo_vinculo`)** e seu **saldo FGTS (via API externa simulada da Caixa)** para indicar quais modalidades estão habilitadas e quais estão desabilitadas — **por ora apenas para visualização, sem nenhuma ação de simulação ou contratação**.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Tabela `modalidades_emprestimo` (`CREATE TABLE IF NOT EXISTS`) com as 7 modalidades do Banestes (catálogo enxuto: código, nome, descrição e ordem — sem antecipar taxas ou prazos). | Taxas, prazos, regras de risco, simulação, contratação ou vínculo de `emprestimos` a uma modalidade (serão analisados modalidade por modalidade depois). |
| Endpoint somente leitura `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo`, que consulta `dados-profissionais` e `fgts` (→ Caixa) via HTTP loopback e retorna as 7 modalidades com `elegivel`, `condicao_diferenciada` e `motivo_indisponibilidade`. | Qualquer ação ao clicar em uma modalidade (botões/itens apenas ilustrativos de visualização nesta etapa). |
| Tela **Empréstimos** atualizada com duas seções: **Modalidades de crédito** (habilitadas em destaque e desabilitadas esmaecidas com o motivo) e **Meus contratos** (preservando contratos existentes e `Visualizar parcelas ›`). | Alterações na Constituição (`sdd/01-constitution.md`) ou nas demais telas. |

## 2. Regras de visualização (habilitada × desabilitada)

| Ordem | Código | Nome exibido | Regra de habilitação | Carlos (`CLT_PRIVADO`, FGTS R$ 4.500) | Mariana (`CLT_PUBLICO`, FGTS R$ 18.000) | Pedro (`SERVIDOR_ESTATUTARIO`, sem FGTS) |
| :---: | --- | --- | --- | :---: | :---: | :---: |
| 1 | `CONSIGNADO` | Consignado | `tipo_vinculo` em `CLT_PUBLICO`, `SERVIDOR_ESTATUTARIO`, `APOSENTADO_INSS` | Desabilitada | **Habilitada** *(Condição diferenciada)* | **Habilitada** |
| 2 | `EMPRESTIMO_CLT` | Empréstimo CLT | `tipo_vinculo` em `CLT_PRIVADO`, `CLT_PUBLICO` | **Habilitada** | **Habilitada** *(Condição diferenciada)* | Desabilitada |
| 3 | `CREDITO_PESSOAL` | Crédito Pessoal | Disponível para todos os vínculos ativos | **Habilitada** | **Habilitada** | **Habilitada** |
| 4 | `ANTECIPACAO_CREDITO` | Antecipação de Crédito | Disponível para todos os vínculos ativos | **Habilitada** | **Habilitada** | **Habilitada** |
| 5 | `CREDITO_IMOBILIARIO` | Crédito Imobiliário | Disponível para todos os vínculos ativos | **Habilitada** | **Habilitada** | **Habilitada** |
| 6 | `FINANCIAMENTO_VEICULOS_BENS` | Financiamento de Veículos/Bens | Disponível para todos os vínculos ativos | **Habilitada** | **Habilitada** | **Habilitada** |
| 7 | `SAQUE_FGTS` | Saque FGTS | `possui_fgts = true`, `saque_aniversario_ativo = true` e `saldo_disponivel > 0` | **Habilitada** | **Habilitada** | Desabilitada |

## 3. Requisitos

- **RF-101** · Persistir o catálogo das 7 modalidades em `modalidades_emprestimo` (`CREATE TABLE IF NOT EXISTS`) e expor `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` (isolado por `X-Cliente-ID`, `403` para outro titular), consultando `GET /api/v1/clientes/{id_cliente}/dados-profissionais` e `GET /api/v1/clientes/{id_cliente}/fgts` por HTTP real em loopback.
- **RF-102** · Ao abrir **Empréstimos** (pela Home ou pelo Menu), exibir as 7 modalidades em **lista de linhas no mesmo padrão visual do Menu** (`.menu-row`), diferenciando visualmente as **habilitadas** (linha ativa com chevron `›`, incluindo selo de *Condição diferenciada* para `CLT_PUBLICO` em Consignado e Empréstimo CLT) das **desabilitadas** (`disabled`, esmaecidas, exibindo o motivo curto logo abaixo do nome), **sem executar nenhuma ação de simulação ou contratação**; manter abaixo a seção **Meus contratos** com os contratos e parcelas existentes.
- **RNF-46** · Preservar compatibilidade de abertura de bancos anteriores (criação via `IF NOT EXISTS` + seed idempotente do catálogo), o Fluxo HTTP causal (incluindo a seta até `↗ EXTERNO · Caixa` quando a consulta de modalidades verifica o FGTS), OpenAPI 3.0.3 válido (**19 rotas**) e ausência de erros no console do navegador.

## 4. Impacto técnico

- **Banco (`app/schema.sql`, `app/database.py`):**
  - Nova tabela `modalidades_emprestimo` (`id_modalidade`, `codigo UNIQUE`, `nome`, `descricao`, `ordem_exibicao`, `ativa`) — total de **13 tabelas** no banco novo (`ALL_TABLES`);
  - Seed idempotente das 7 modalidades em `seed()` (e garantido também na abertura de bancos compatíveis existentes caso a tabela esteja vazia, preservando contas/extratos).
- **Backend (`app/main.py`, `app/operations.py`, `app/http.py`):**
  - Nova rota `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` (**19 operações** no OpenAPI);
  - `service(path)` em `app/http.py` mapeia `/modalidades-emprestimo` para `'emprestimos'`, gerando encadeamento causal limpo no Fluxo: `Empréstimos` → `Empréstimos → Clientes` (`dados-profissionais`) e `Empréstimos → Clientes` (`fgts`) → `Clientes → Caixa · FGTS` (`↗ EXTERNO · Caixa`);
  - `Operations.loan_modalities(prof, fgts_data)` calcula `elegivel`, `condicao_diferenciada` e `motivo_indisponibilidade` para as 7 modalidades cadastradas.
- **Frontend (`app/static/js/app.js`, `app/static/css/style.css`):**
  - `actions.loans` passa a buscar `/modalidades-emprestimo` e `/emprestimos`;
  - `screens.loans()` exibe a lista das 7 modalidades em formato de linhas estilo Menu (`.menu-row.modality-row`, habilitadas com `›` e desabilitadas com `disabled` + motivo, sem ação de clique ainda) + seção **Meus contratos**;
  - Estilos limpos em `app/static/css/style.css` estendendo `.menu-row` para acomodar subtítulo/motivo e selo de condição diferenciada.
- **Testes e docs:** atualizar contagem OpenAPI (`18` → `19`), `README.md`, `app/README.md` e adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`.

## 5. Critérios de aceite (BDD)

1. **CA101-01 — Elegibilidade por vínculo e FGTS nos três perfis.** Dados Carlos (`CLT_PRIVADO` + FGTS), Mariana (`CLT_PUBLICO` + FGTS) e Pedro (`SERVIDOR_ESTATUTARIO` sem FGTS); Quando consultar `GET /api/v1/clientes/{id}/modalidades-emprestimo`; Então:
   - Carlos recebe `CONSIGNADO` com `elegivel: false`, e `EMPRESTIMO_CLT` e `SAQUE_FGTS` com `elegivel: true`;
   - Mariana recebe `CONSIGNADO`, `EMPRESTIMO_CLT` e `SAQUE_FGTS` com `elegivel: true`, sendo `CONSIGNADO` e `EMPRESTIMO_CLT` com `condicao_diferenciada: true`;
   - Pedro recebe `CONSIGNADO` com `elegivel: true`, e `EMPRESTIMO_CLT` e `SAQUE_FGTS` com `elegivel: false`.
2. **CA101-02 — Encadeamento HTTP real incluindo Caixa (FGTS) e isolamento `403`.** Dado Carlos (`X-Cliente-ID: 1`); Quando chamar `GET /api/v1/clientes/1/modalidades-emprestimo` com `X-Interacao-ID`; Então o trace registra a chamada raiz `/modalidades-emprestimo` encadeada a `/dados-profissionais` e `/fgts`, e `/fgts` encadeado a `/external/caixa/v1/fgts/1` (`EXTERNA_CAIXA`); consulta de outro titular retorna `HTTP 403`.
3. **CA102-01 — Tela Empréstimos lista modalidades estilo Menu sem função ativa.** Dado cada um dos 3 perfis no navegador; Quando clicar em **Empréstimos** na Home; Então aparecem as 7 modalidades em lista estilo Menu (`.menu-row.modality-row`) com estado visual coerente (desabilitadas com atributo `disabled` e motivo visível; habilitadas ativas com `›`, sem abrir simulação/contratação ao clicar), o card `↗ EXTERNO · Caixa` aparece no Fluxo, e a seção **Meus contratos** continua exibindo os contratos e parcelas existentes (ou vazio para Pedro).

## 6. Tarefas ordenadas

- [x] **T-311** — Definir tabela `modalidades_emprestimo`, regra de elegibilidade visual e encadeamento HTTP; criar `CHG-38` e sincronizar documentos-base SDD.
- [x] **T-312** — Obter aprovação explícita do usuário para `CHG-38`.
- [x] **T-313** — Adicionar `modalidades_emprestimo` em `app/schema.sql`/`app/database.py` e rota `GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo` em `app/operations.py`, `app/http.py` e `app/main.py`.
- [x] **T-314** — Atualizar tela **Empréstimos** e estilos de modalidades habilitadas/desabilitadas em `app/static/js/app.js` e `app/static/css/style.css`, mais `README.md`/`app/README.md`.
- [x] **T-315** — Atualizar/adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (37 aprovados), registrar `validation/chg38.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-38](../../validation/chg38.md).
