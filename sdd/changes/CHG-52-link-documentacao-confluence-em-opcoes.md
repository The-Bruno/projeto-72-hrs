# CHG-52 — Link opcional para Documentação (Confluence) no menu Opções via variável de ambiente

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (47 testes) e publicado em `origin/main`.**

## 1. Objetivo e escopo

Permitir que o proprietário da demonstração disponibilize, no menu **`Opções`** do Simulador (logo abaixo de `OpenAPI /docs`), um link externo para a documentação privada no **Confluence**, **sem jamais gravar a URL no repositório GitHub público**:

1. **Configuração segura via ambiente (`BANESTES_CONFLUENCE_URL`):**
   - Em `app/web/rendering.py`: ler `os.getenv('BANESTES_CONFLUENCE_URL', '').strip()`, validar que inicia com `https://` (sem espaços nem quebras de linha, bloqueando esquemas inseguros como `javascript:`/`data:`) e aplicar `html.escape(url, quote=True)`.
   - Quando configurada com uma URL `https://` válida, renderizar o item **`Documentação (Confluence)`** (`target="_blank" rel="noopener noreferrer"`) no menu **`Opções`** em `app/templates/index.html`.
   - Quando ausente, vazia ou inválida, omitir o item sem exibir link quebrado.
   - Passar a URL validada como chave do `@lru_cache(maxsize=2)` em `_build_html(confluence_url)` para preservar performance (< 1 ms) e refletir corretamente a configuração ativa.
2. **Suporte prático no Google Colab (`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`):**
   - Na **Célula 3** (inicialização do servidor), adicionar parâmetro opcional `CONFLUENCE_URL = "" #@param {type:"string"}` com fallback automático para **Secrets do Colab** (`google.colab.userdata.get('BANESTES_CONFLUENCE_URL')`, se existir), definindo `os.environ['BANESTES_CONFLUENCE_URL']` antes de iniciar o FastAPI.
   - O controle de acesso (quem pode abrir a página) continua 100% protegido pela autenticação e restrições nativas do Confluence.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Placeholder `{{CONFLUENCE_MENU_ITEM}}` no menu `Opções` (`app/templates/index.html`) e validação/renderização segura em `app/web/rendering.py`. | Gravar qualquer URL privada do Confluence no código-fonte ou no GitHub. |
| Campo opcional `CONFLUENCE_URL` + leitura de Secrets na Célula 3 do notebook (`tools/build_notebook.py` → `colab/simulador_banestes.ipynb`). | Autenticação/login próprio no simulador (controle de acesso permanece nativo no Confluence). |
| Testes unitários validando exibição com URL `https://`, omissão quando ausente e rejeição de esquemas inseguros. | Alterações de banco (22 tabelas), rotas REST (33 caminhos / 35 operações) ou Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-143** · Exibir o item `Documentação (Confluence)` no menu `Opções` (com `target="_blank" rel="noopener noreferrer"`) somente quando `BANESTES_CONFLUENCE_URL` contiver uma URL `https://` válida; omitir o item quando vazia ou inválida.
- **RF-144** · Permitir informar a URL no Google Colab via parâmetro da Célula 3 (`CONFLUENCE_URL`) ou Colab Secrets (`BANESTES_CONFLUENCE_URL`), sem persistir o endereço no repositório Git.
- **RNF-60** · Sanitizar/escapar o atributo `href`, bloquear esquemas não-`https://` (ex.: `javascript:`), manter payload leve (`< 1 MB` bruto / `< 450 KB` gzip), zero vazamento de URL privada no Git, 22 tabelas e 33 caminhos / 35 operações.

## 3. Critérios de aceite (BDD)

1. **CA143-01 — Exibição condicional e sanitização do link Confluence.** Dado `BANESTES_CONFLUENCE_URL` ausente ou com esquema inseguro (`javascript:alert(1)`); Quando solicitar `GET /`; Então o menu `Opções` **não** exibe `Documentação (Confluence)` nem o esquema inseguro. Dado `BANESTES_CONFLUENCE_URL=https://exemplo.atlassian.net/wiki/spaces/DOC/pages/123`; Quando solicitar `GET /`; Então o menu `Opções` exibe `<a href="https://exemplo.atlassian.net/wiki/spaces/DOC/pages/123" target="_blank" rel="noopener noreferrer">` com rótulo `Documentação (Confluence)`.
2. **CA144-01 — Parâmetro opcional e Secrets no notebook Colab.** Quando executar `tools/build_notebook.py`; Então o notebook `colab/simulador_banestes.ipynb` permanece reproduzível (4 células principais + túnel + testes, sem outputs) e a Célula 3 inclui `CONFLUENCE_URL` e leitura opcional de `BANESTES_CONFLUENCE_URL` sem nenhuma URL privada hardcoded.

## 4. Tarefas ordenadas

- [x] **T-377** — Especificar `CHG-52` (link opcional para Confluence via variável de ambiente/Colab Secrets) e sincronizar os documentos-base SDD.
- [x] **T-378** — Obter aprovação explícita do usuário para `CHG-52` e para publicação em `origin/main`.
- [x] **T-379** — Implementar `{{CONFLUENCE_MENU_ITEM}}` em `app/templates/index.html`, validação/cache em `app/web/rendering.py` e suporte a `CONFLUENCE_URL`/Secrets em `tools/build_notebook.py` + `colab/simulador_banestes.ipynb`.
- [x] **T-380** — Adicionar testes para `CA143-01` e `CA144-01`, rodar suíte completa `pytest` (47 aprovados), registrar `validation/chg52.md`, commitar, publicar `git push origin main` e reiniciar servidor local.
