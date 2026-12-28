# Validação CHG-52 — Link Opcional para Documentação (Confluence) no Menu Opções

- **Data:** 28/12/2026
- **Branch:** `main`
- **Escopo:** [CHG-52](../sdd/changes/CHG-52-link-documentacao-confluence-em-opcoes.md) (`RF-143`, `RF-144`, `RNF-60`)
- **Aprovação prévia do usuário:** Explícita (`"Aprovo."`) antes da codificação e publicação (`AGENTS.md` §1.4).

## 1. Alterações validadas

1. **`app/templates/index.html`:** Adicionado placeholder `{{CONFLUENCE_MENU_ITEM}}` no menu **`Opções`** logo abaixo de `OpenAPI /docs`.
2. **`app/web/rendering.py`:** Adicionada validação `_valid_confluence_url()` exigindo esquema `https://`, `netloc` presente e ausência de espaços/quebras de linha, além de escape HTML (`html.escape(..., quote=True)`), `target="_blank" rel="noopener noreferrer"` e cache `@lru_cache(maxsize=2)` parametrizado pela URL validada.
3. **`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`:** Célula 3 atualizada para ler automaticamente o segredo **`BANESTES_CONFLUENCE_URL`** nos **Secrets do Google Colab (`google.colab.userdata`)** (ou o campo opcional `CONFLUENCE_URL`), sem nunca gravar ou imprimir a URL privada no repositório GitHub.
4. **`tests/test_colab.py`:** Novo teste `test_ca143_ca144_confluence_link_and_colab_secrets` cobrindo omissão quando ausente, rejeição de esquemas inseguros (`javascript:`, `http://`, espaços), renderização escapada com URL `https://` válida e verificação de ausência de URL hardcoded no notebook.

## 2. Evidência de execução da suíte completa (`pytest`)

```powershell
.venv\Scripts\python.exe tools/build_notebook.py; if ($LASTEXITCODE -eq 0) { .venv\Scripts\python.exe -m pytest -v }
```

- **47 passed, 0 failed, 0 skipped** em **51,59 s** (Python 3.12.14, pytest 8.3.4).
- Schema preservado: **22 tabelas**; contratos preservados: **33 caminhos / 35 operações**; Constituição intacta; zero arquivos privados ou URLs do Confluence no Git.
