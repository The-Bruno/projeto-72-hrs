# Validação CHG-50 — Publicação no Google Colab e Túnel Público Cloudflare

- **Data:** 28/12/2026
- **Branch:** `main`
- **Escopo:** [CHG-50](../sdd/changes/CHG-50-publicacao-colab-e-tunel-cloudflare.md) (`RF-139`, `RF-140`, `RNF-58`)
- **Aprovação prévia do usuário:** Explícita (`"Aprovado."`) antes da implementação e da publicação remota (`AGENTS.md` §1.4).

## 1. Alterações validadas

1. **`tools/colab_runtime.py`:** Adicionada função `iniciar_tunel_cloudflare(porta=8000, timeout=30, ...)` com download automático do binário Linux amd64 `cloudflared` (quando ausente), inicialização do túnel rápido `trycloudflare.com`, captura determinística da URL pública via regex em thread daemon (que continua drenando `stdout/stderr` evitando travamento de pipe durante a apresentação) e erro descritivo `RuntimeError` caso o túnel encerre sem URL.
2. **`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`:** Notebook regenerado deterministicamente em UTF-8 sem outputs gravados, mantendo as **4 células principais** (`CÉLULA 1` a `CÉLULA 4`), adicionando comentários claros sobre os módulos entregues (`CHG-30` a `CHG-49`) e atualizando a **Célula 5 (`TUNEL_PUBLICO = True` por padrão)** para usar `iniciar_tunel_cloudflare` e imprimir a URL pública do simulador e de `/docs`.
3. **`tests/test_colab.py`:** Novo teste unitário `test_ca139_cloudflare_tunnel_url_capture_and_error` cobrindo captura de URL válida, drenagem em segundo plano e tratamento de falha/encerramento sem URL, além de asserção do uso de `iniciar_tunel_cloudflare` na Célula 5.

## 2. Evidência de execução da suíte completa (`pytest`)

Comando executado após regeneração do notebook:

```powershell
.venv\Scripts\python.exe tools/build_notebook.py; if ($LASTEXITCODE -eq 0) { .venv\Scripts\python.exe -m pytest -v }
```

Resultado:
- **45 passed, 0 failed, 0 skipped** em **56,16 s** (Python 3.12.14, pytest 8.3.4).
- Inclui todos os testes BDD de backend (`tests/test_acceptance_sdd.py`), UI real em Chromium Playwright (`tests/test_browser.py`), cenários dos 3 perfis (`tests/test_chg31.py`) e contratos de Colab + Cloudflare (`tests/test_colab.py`).
- Schema preservado: **22 tabelas** SQLite (`ALL_TABLES`).
- Contratos preservados: **33 caminhos / 35 operações** OpenAPI 3.0.3.
- Constituição (`sdd/01-constitution.md`): **intacta**.

## 3. Auditoria de privacidade e publicação

- Verificado via `git ls-files` que **zero** arquivos privados (`material-apoio/`, `AGENTS.md`, `*.db`, `tmp*`) estão rastreados no Git.
- Publicação na branch `main` de `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git` com verificação de SHA remoto via `git ls-remote origin refs/heads/main`.
- **Link direto do Google Colab:**
  `https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb`

## 4. Limites conhecidos

- A execução real do binário `cloudflared` dentro da VM Linux do Google Colab ocorre no momento em que o usuário abre o notebook no navegador Chrome logado e executa **Ambiente de execução → Executar tudo**.
- URLs gratuitas `trycloudflare.com` permanecem ativas apenas enquanto a aba do Google Colab estiver aberta e em execução.
