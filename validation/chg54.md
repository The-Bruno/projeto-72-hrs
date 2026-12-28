# Validação CHG-54 — Arquitetura Modular `app/modalidades/` e Guia Confluence para 3 Devs

- **Data:** 28/12/2026
- **Branch:** `main`
- **Escopo:** [CHG-54](../sdd/changes/CHG-54-arquitetura-modular-modalidades-para-devs.md) (`RF-148`, `RF-149`, `RNF-62`)
- **Aprovação prévia do usuário:** Explícita (`"Aprovo."`) antes da codificação e publicação (`AGENTS.md` §1.4).

## 1. Alterações validadas

1. **`app/modalidades/saque_fgts.py`:** Extraída a Modalidade #1 (**Saque FGTS**) completa (`calculate_saque_fgts`, `simulate_saque_fgts`, `contract_saque_fgts` e `build_router` com `/simular` e `/contratar`) como referência real funcionando.
2. **`app/modalidades/__init__.py` + `_template.py` + 6 módulos isolados:** Criados `antecipacao_credito.py`, `emprestimo_clt.py` (Dev 1), `consignado.py`, `credito_pessoal.py` (Dev 2), `financiamento_veiculos.py`, `credito_imobiliario.py` (Dev 3), todos plugados automaticamente via `register_modalidades(...)` em `app/main.py`.
3. **`app/http.py`:** Adicionado `_iter_route_paths()` suportando `_IncludedRouter.original_router.routes` (FastAPI 0.135+), garantindo que todas as rotas registradas via `APIRouter` apareçam corretamente no **Fluxo em tempo real** e no **Raio-X da API** (sem `[ROTA_NAO_CADASTRADA]`).
4. **`docs/guia-devs-modalidades.md`:** Guia estruturado pronto para colar no ChatGPT / publicar como página no Confluence, com divisão dos 3 devs, branches, contrato JSON padrão (`/simular` e `/contratar`), obrigatoriedade do Painel de Dívidas (Res. 601 Art. 5º), regras de ouro e fluxo de PR.
5. **`tests/test_modalidades_modulares.py`:** Novo teste estrutural `test_ca148_ca149_modular_modalidades_and_dev_guide`.

## 2. Evidência de execução da suíte completa (`pytest`)

```powershell
.venv\Scripts\python.exe -m pytest -v
```

- **48 passed, 0 failed, 0 skipped** em **51,14 s** (Python 3.12.14, pytest 8.3.4), mais revalidação imediata de `tests/test_modalidades_modulares.py` após formatação final do guia para Confluence.
- Schema preservado: **22 tabelas** SQLite (`ALL_TABLES`).
- Contratos OpenAPI 3.0.3: **35 caminhos / 37 operações** preservados.
- Constituição (`sdd/01-constitution.md`): **intacta**; zero arquivos privados no Git.
