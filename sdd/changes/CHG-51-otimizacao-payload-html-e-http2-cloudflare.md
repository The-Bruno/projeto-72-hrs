# CHG-51 — Otimização do payload HTML inline, GZip e protocolo HTTP/2 no túnel Cloudflare

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (46 testes) e publicado em `origin/main`.**

## 1. Diagnóstico do problema em produção (Cloudflare Quick Tunnel)

Ao testar `https://<subdominio>.trycloudflare.com` a partir do Google Colab:
- `GET /docs` (955 bytes) respondeu `200 OK` em `0,39 s`;
- `GET /api/v1/saude` (250 bytes) respondeu `200 OK` em `0,40 s`;
- `GET /openapi.json` (58 KB) respondeu `200 OK` em `0,72 s`;
- `GET /` entrou em **timeout (`15 s`, `0 bytes` recebidos)**.

Duas causas combinadas explicam o travamento:
1. **Payload HTML de 5,63 MB sem compressão em `GET /`:**
   - `app/static/img/fundo-app-menina.png` (`965×1630` RGB, sem transparência) ocupa **2,20 MB** raw (**2,94 MB** em base64);
   - `app/static/img/logo-app.png` (`2172×724` RGBA) ocupa **490 KB** raw, sofre **dupla codificação base64** dentro do SVG (`870 KB`) e é inserido **2 vezes** no HTML (**1,74 MB**);
   - `app/static/img/logo-sicoob.png` (`512×512`) ocupa **144 KB**;
   - O servidor FastAPI envia `GET /` **sem `GZipMiddleware`** e remonta/lê todos os arquivos do disco a cada requisição.
2. **Protocolo padrão QUIC (UDP) do `cloudflared` no Google Colab:**
   - Em containers do Colab, bursts grandes sobre QUIC/UDP frequentemente travam na entrega de respostas acima de 1 MB. Forçar **`--protocol http2`** (TCP) elimina a queda de pacotes.

## 2. Escopo da correção

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Adicionar **`--protocol http2`** em `iniciar_tunel_cloudflare` (`tools/colab_runtime.py`). | Alterações em banco SQLite (22 tabelas) ou contratos REST (33 caminhos / 35 operações). |
| Adicionar **`GZipMiddleware(minimum_size=1000)`** em `app/main.py`. | Novas modalidades de crédito (`Antecipação 13º/IR` em diante). |
| Otimizar dimensões/compressão das imagens estáticas para uso web/mobile (`fundo-app-menina.jpg` derivado otimizado em `render_page` ou redimensionamento limpo dos assets mantendo visual fiel + `logo-app.png` `450×150` + `logo-sicoob.png` `192×192`, mantendo `data:image/png;base64,` para os PNGs) e adicionar cache em memória (`@lru_cache`) em `app/web/rendering.py` (reduzindo `GET /` de **5,63 MB** para **< 1 MB** bruto / **< 400 KB** gzip). | Alterações na Constituição (`sdd/01-constitution.md`). |
| Testes automatizados garantindo tamanho enxuto de `GET /` (< 1 MB), compressão GZip (`Content-Encoding: gzip`), `--protocol http2` no `cloudflared` e preservação de todos os 45 testes existentes. | Execução de novas telas bancárias. |

## 3. Requisitos

- **RF-141** · Iniciar o túnel `cloudflared` em `tools/colab_runtime.py` com `--protocol http2` para evitar travamento de UDP/QUIC no ambiente Google Colab.
- **RF-142** · Habilitar `GZipMiddleware(minimum_size=1000)` no FastAPI (`app/main.py`), otimizar os assets pesados (`fundo-app-menina`, `logo-app.png`, `logo-sicoob.png`) mantendo nitidez visual em telas Retina e aplicar cache em memória em `render_page()` (`app/web/rendering.py`), mantendo `Cache-Control: no-store` e recursos 100% inline.
- **RNF-59** · Garantir que `GET /` retorne menos de `1.000.000` bytes sem compressão e menos de `450.000` bytes com `Accept-Encoding: gzip`, preservando `data:font/ttf;base64,`, `data:image/png;base64,`, zero arquivos privados no Git, 22 tabelas e 33 caminhos / 35 operações.

## 4. Critérios de aceite (BDD)

1. **CA141-01 — Túnel Cloudflare em HTTP/2.** Dado um `launcher` simulado em `iniciar_tunel_cloudflare`; Quando iniciado; Então o comando passado ao processo inclui `'--protocol', 'http2'` além de `'--url', 'http://127.0.0.1:8000'` e captura a URL `trycloudflare.com`.
2. **CA142-01 — `GET /` leve, comprimido com GZip e 100% inline.** Quando um cliente solicita `GET /` com `Accept-Encoding: gzip`; Então o servidor responde `200 OK` com `Cache-Control: no-store`, `Content-Encoding: gzip`, payload bruto `< 1 MB` e comprimido `< 450 KB`, mantendo fontes, Chart.js e imagens inline (incluindo `data:image/png;base64,`) e todas as telas renderizando corretamente no Chromium.

## 5. Tarefas ordenadas

- [x] **T-373** — Diagnosticar timeout de `GET /` via Cloudflare e especificar `CHG-51` sincronizando documentos-base SDD.
- [x] **T-374** — Obter aprovação explícita do usuário para `CHG-51` e para publicar a correção em `origin/main`.
- [x] **T-375** — Adicionar `--protocol http2` em `tools/colab_runtime.py`, habilitar `GZipMiddleware` em `app/main.py`, otimizar as 3 imagens pesadas e cachear `render_page()` em `app/web/rendering.py`.
- [x] **T-376** — Adicionar testes para `CA141-01` e `CA142-01`, rodar suíte completa `pytest` (46 aprovados), registrar `validation/chg51.md`, commitar e publicar `git push origin main`.
