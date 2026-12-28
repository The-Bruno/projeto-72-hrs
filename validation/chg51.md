# Validação CHG-51 — Otimização do Payload HTML Inline, GZip e HTTP/2 no Cloudflare

- **Data:** 28/12/2026
- **Branch:** `main`
- **Escopo:** [CHG-51](../sdd/changes/CHG-51-otimizacao-payload-html-e-http2-cloudflare.md) (`RF-141`, `RF-142`, `RNF-59`)
- **Aprovação prévia do usuário:** Explícita (`"Aprovado"`) antes da implementação e publicação (`AGENTS.md` §1.4).

## 1. Resultados de otimização de payload (`GET /`)

| Item | Antes | Depois | Redução |
| --- | ---: | ---: | ---: |
| `fundo-app-menina` | `2.203.227 B` (PNG `965×1630`) | `53.585 B` (`fundo-app-menina.jpg`, `450×760`, JPEG q=78) | **41× menor** |
| `logo-app.png` | `489.701 B` (`2172×724`) | `4.021 B` (`420×140`, PNG paleta RGBA) | **122× menor** |
| `logo-sicoob.png` | `144.493 B` (`512×512`) | `3.636 B` (`160×160`, PNG paleta RGBA) | **40× menor** |
| `GET /` bruto | `5.634.462 B` (**5,63 MB**) | `853.607 B` (**853 KB**) | **6,6× menor** |
| `GET /` com `GZipMiddleware` | `5.634.462 B` (sem GZip) | `372.235 B` (**372 KB**) | **15,1× menor** |

## 2. Alterações técnicas validadas

1. **`tools/colab_runtime.py`:** Adicionado `--protocol http2` ao comando do `cloudflared` para evitar travamentos de UDP/QUIC no container do Google Colab.
2. **`app/main.py`:** Habilitado `GZipMiddleware(minimum_size=1000)` **após** `install_capture(app)` (camada mais externa), garantindo que o Raio-X da API capture JSON descomprimido enquanto o cliente/Cloudflare recebe resposta compactada com `Content-Encoding: gzip`.
3. **`app/web/rendering.py`:** Adicionado `@lru_cache(maxsize=1)` em `_build_html()` e suporte a `fundo-app-menina.jpg` (`image/jpeg`), mantendo `Cache-Control: no-store` e 100% dos recursos inline.
4. **`tests/test_colab.py`:** Validados `CA141-01` (`--protocol http2` no comando do `cloudflared`) e `CA142-01` (`GET /` `< 1 MB` bruto, `< 450 KB` gzip, `Content-Encoding: gzip`, `Cache-Control: no-store`, assets inline preservados).

## 3. Evidência de execução da suíte completa (`pytest`)

```powershell
.venv\Scripts\python.exe -m pytest -v
```

- **46 passed, 0 failed, 0 skipped** em **54,27 s** (Python 3.12.14, pytest 8.3.4), incluindo todos os testes Playwright em Chromium real.
- Schema preservado: **22 tabelas**; contratos preservados: **33 caminhos / 35 operações**; Constituição intacta; zero arquivos privados rastreados no Git.
