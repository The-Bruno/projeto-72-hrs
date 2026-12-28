# CHG-50 — Publicação no Google Colab com túnel público Cloudflare (URL capturada) e comentários explicativos

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (45 testes) e pronto para publicação na branch `main` (`origin/main`).**

## 1. Objetivo e escopo

Preparar e publicar na branch remota `origin/main` a versão atual completa do **Simulador Banestes (CHG-30 a CHG-49)** para execução imediata no **Google Colab** com compartilhamento via **Cloudflare Tunnel (`trycloudflare.com`)**:

1. **Helper confiável de túnel Cloudflare (`tools/colab_runtime.py`):**
   - Criar `iniciar_tunel_cloudflare(porta=8000, timeout=30)`: baixa `/content/cloudflared` (Linux amd64) se ausente, inicia o túnel rápido para `http://127.0.0.1:8000`, lê a saída linha a linha até capturar a URL `https://<subdominio>.trycloudflare.com`, mantém uma *daemon thread* drenando a saída (evitando travamento de buffer durante a reunião) e imprime com destaque a URL pública do simulador e a URL `/docs`.
2. **Notebook enxuto e bem comentado (`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`):**
   - Preserva a estrutura didática de **4 células principais** (`CÉLULA 1` baixar/instalar, `CÉLULA 2` configurar SQLite/Drive, `CÉLULA 3` iniciar/verificar FastAPI, `CÉLULA 4` abrir no Colab) + **Célula 5 (Túnel público Cloudflare)** com `TUNEL_PUBLICO = True` por padrão (desligável via checkbox `#@param`) + **Célula 6 (Testes opcionais)** desligada por padrão.
   - Atualiza o texto introdutório e os comentários explicativos das células refletindo os módulos já entregues (Painel de Dívidas Res. 601 com Open Finance/SCR/Medallion/Gráficos/Simulador 40%, Preferências de Ofertas Res. 602/603, Pix com Cartão Condicional e Saque FGTS com bloqueio na Caixa).
3. **Auditoria de privacidade e publicação remota (`git push origin main`):**
   - Confirmar antes do `push` que nenhum arquivo privado (`material-apoio/`, `AGENTS.md`, `*.db`, `tmp*`) está versionado.
   - Publicar `main` em `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git` e entregar o link direto de abertura no Google Colab.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Função `iniciar_tunel_cloudflare` em `tools/colab_runtime.py` + testes unitários em `tests/test_colab.py`. | Alterações de backend bancário, banco SQLite (22 tabelas) ou contratos REST (33 caminhos / 35 operações). |
| Atualização de `tools/build_notebook.py` e regeneração determinística de `colab/simulador_banestes.ipynb`. | Novas modalidades de crédito (`Antecipação 13º/IR` em diante). |
| Publicação (`git push origin main`) após auditoria de privacidade e aprovação da suíte completa de testes. | Alterações na Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-139** · Disponibilizar `iniciar_tunel_cloudflare(porta=8000, timeout=30)` em `tools/colab_runtime.py` capturando de forma determinística a URL `https://*.trycloudflare.com`, exibindo-a diretamente na saída da célula e drenando continuamente o processo em segundo plano sem bloquear o kernel.
- **RF-140** · Atualizar `colab/simulador_banestes.ipynb` (via `tools/build_notebook.py`) com pipeline enxuto (4 células principais + túnel Cloudflare pronto + testes opcionais) e comentários claros para apresentação, e publicar `main` em `origin/main` após verificação de privacidade e testes.
- **RNF-58** · Manter reprodutibilidade determinística do notebook (UTF-8, sem outputs gravados), zero vazamento de arquivos privados no Git, 22 tabelas, 33 caminhos / 35 operações e Constituição intacta.

## 3. Critérios de aceite (BDD)

1. **CA139-01 — Captura confiável da URL Cloudflare.** Dado um processo simulado emitindo logs de inicialização contendo `https://demo-banestes-123.trycloudflare.com`; Quando executar `iniciar_tunel_cloudflare`; Então retorna `(processo, "https://demo-banestes-123.trycloudflare.com")` sem bloquear e com thread de drenagem ativa; se o processo encerrar sem URL, levanta `RuntimeError` descritivo.
2. **CA140-01 — Notebook reproduzível, 4 células principais + túnel Cloudflare e publicação limpa em `origin/main`.** Quando executar `tools/build_notebook.py`; Então gera `colab/simulador_banestes.ipynb` válido (6 células de código, 4 principais `CÉLULA 1..4`, sem outputs, usando `iniciar_tunel_cloudflare`), todos os testes `pytest` passam, zero arquivos privados estão rastreados no Git e `git push origin main` atualiza o remoto com o SHA final confirmado.

## 4. Tarefas ordenadas

- [x] **T-368** — Auditar privacidade do Git e especificar `CHG-50` (Colab + túnel Cloudflare confiável + publicação), sincronizando documentos-base SDD.
- [x] **T-369** — Obter aprovação explícita do usuário para `CHG-50` e para a publicação em `origin/main`.
- [x] **T-370** — Implementar `iniciar_tunel_cloudflare` em `tools/colab_runtime.py`, atualizar `tools/build_notebook.py` e regenerar `colab/simulador_banestes.ipynb`.
- [x] **T-371** — Adicionar teste unitário em `tests/test_colab.py`, rodar suíte completa `pytest` (45 aprovados), registrar `validation/chg50.md` e commitar localmente.
- [x] **T-372** — Publicar `git push origin main`, verificar SHA remoto e entregar o link direto do Google Colab + passo a passo rápido para a reunião.
