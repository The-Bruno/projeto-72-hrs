# Validação do CHG-35 — Simplificação do versionamento e schema extensível

- **Data:** 27/12/2026
- **Branch local:** `feat/chg32-remover-saque-deposito` (`main` intacta em `11676ef`)
- **Aprovação:** explícita pelo usuário antes da codificação (`AGENTS.md` §1.4).

## Verificações executadas

1. **Suíte automatizada completa (`.venv/Scripts/python.exe -m pytest -v`):**
   - **Resultado:** **32 passed**, 0 failed, 0 skipped (23,79s).
   - **Cobertura principal do CHG-35:**
     - `test_ca82_02_incompatible_database_is_not_destroyed`: valida que bancos incompatíveis (`legacy`) continuam sendo recusados sem destruição/alteração e que bancos compatíveis com tabelas adicionais (`modulo_futuro_601`) são abertos normalmente preservando dados existentes (`CA95-01` e `CA95-02`);
     - `test_ca88_01_inline_assets_and_notebook_contract`: confirma `GET /api/v1/saude` retornando `{"status": "ok", "versao": "1.0"}` e ausência de `BASICO_1` no notebook (`CA95-03` e `CA95-04`);
     - `test_colab.py` (4 testes): confirma caminhos limpos `/content/simulador.db` e `MyDrive/SimuladorBanestes/simulador.db`, proteção contra backups incompatíveis e geração determinística de `colab/simulador_banestes.ipynb`.
2. **Contratos, schema e Constituição:** 15 rotas REST OpenAPI 3.0.3, 10 tabelas-base com `IF NOT EXISTS` e `sdd/01-constitution.md` preservados.
3. **Limites:** validação e commits locais na branch isolada; sem `push` para `origin/main` até autorização explícita.
