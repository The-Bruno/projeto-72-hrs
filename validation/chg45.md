# Validação local — CHG-45 (Capacidade reutilizável do Painel de Dívidas, Open Finance, SCR e Medallion)

- **Data:** 27/12/2026
- **Branch:** `main` (local, sem publicação remota)
- **Comando:** `.venv\Scripts\python.exe -m pytest -v`
- **Resultado:** **40 passed, 0 failed, 0 skipped** (49.08s)

## Cobertura dos critérios de aceite

| Critério | Teste automatizado | Evidência |
| --- | --- | --- |
| CA122-01 | `tests/test_acceptance_sdd.py::test_ca122_ca125_painel_dividas_medallion_dedup_filters_evolution_and_audit` | Sem autorização `OPEN_FINANCE`/`SCR`, o Painel executa em 1 chamada interna (`CORE_BANESTES`) sem invocar `/external/*`; após conceder ambos em `/autorizacoes-externas`, encadeia 3 blocos causais com tags `Open Finance · Bacen` e `SCR · Bacen`. |
| CA123-01 | `test_ca122_ca125_...` | Para Carlos: 6 registros ingeridos na Bronze (`datalake_bronze_raw`), 1 duplicata (`SICOOB-FIN-001`) removida na Silver (`datalake_silver_dividas`, mantendo `12000.00` do Open Finance), Gold (`semantic_painel_dividas`) consolidando `parcela_mensal_consolidada = "2000.00"`, `comprometimento_renda_pct = "50.00"`, `alerta_40_pct = true`, `flag_vulnerabilidade = "ALTA"`, cobrindo `CHEQUE_ESPECIAL`, `CARTAO_POS_PAGO` e `OPERACAO_CREDITO`, com filtros `?instituicao=` e `?modalidade=`. |
| CA123-02 | `test_ca122_ca125_...` | Mariana (`10.00%`, `BAIXA`, 1 duplicata removida) e Pedro (`4.00%`, `BAIXA`, 1 duplicata removida). |
| CA124-01 / CA125-01 | `test_ca122_ca125_...` | `GET /api/v1/capacidades/painel-dividas/1/evolucao` retorna 6 competências com referência `40.00%` em 1 bloco quando Gold já existe; `evidencias_painel_dividas` grava provas com retenção de 5 anos e `hash_sha256`, e triggers bloqueiam `UPDATE`/`DELETE`. |
| RNF-53 | `test_ca82_01_ten_tables_and_closed_routes` + suíte completa (40 testes) | OpenAPI 3.0.3 válido com **29 caminhos / 31 operações**, **22 tabelas** no SQLite, precisão exata em centavos/bps (`Decimal`) e Constituição intacta. |
