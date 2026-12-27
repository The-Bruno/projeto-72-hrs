# Atualização FastAPI — CHG-17

Stack fixada: FastAPI0.168.5, Starlette1.11.2, HTTPX2 2.18.2, AnyIO4.16.0, Pydantic2.10.4 e Uvicorn0.34.0. Python3.11 ou superior; validação local realizada com Python3.12. Os demais pacotes da aplicação e validação são limitados por `constraints.txt`. Os comandos instalam somente as dependências pedidas nos requisitos.

## Instalar e executar

Encerre o servidor antes de atualizar seu ambiente. No PowerShell, na raiz:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
```

Para criar um ambiente novo, use antes `python -m venv .venv`. No Linux, o interpretador correspondente é `.venv/bin/python`. Nenhuma migração de SQLite é necessária. O servidor mantém uma porta e um worker para atender o navegador e as APIs internas em TCP real.

O notebook instala os mesmos requisitos, verifica Python/dependências e imprime as versões. Reinicie o runtime antes de carregar versões novas já importadas. CSS/JS/imagens permanecem inline/no-store e os fetches do navegador relativos ao proxy.

## Skill da versão instalada

O FastAPI atualizado inclui a skill oficial e seu guia. No Windows:

```text
.venv/Lib/site-packages/fastapi/.agents/skills/fastapi/SKILL.md
.venv/Lib/site-packages/fastapi/.agents/skills/fastapi/references/upgrading.md
```

Para descobrir o caminho de forma portátil:

```powershell
.\.venv\Scripts\python.exe -c "import fastapi; from pathlib import Path; print(Path(fastapi.__file__).parent / '.agents/skills/fastapi')"
```

A instalação do link gerenciado é uma operação separada da atualização da biblioteca. O comando oficial é:

```powershell
uvx library-skills install --skill fastapi --yes
```

O gerenciador deve examinar o ambiente atualizado. Pastas protegidas/permissões de links podem impedir a instalação em `.agents/skills`; não altere ACLs automaticamente. Mesmo nesse caso, o guia continua disponível no pacote instalado. Estado verificado e limites desta execução constam em `validation/chg17.md`.

## Decisões da revisão

- Inspeção de rotas usa `iter_route_contexts` para caminhos efetivos/prefixos; inventário documental continua pelo OpenAPI3.0.3.
- Query migra para Annotated preservando obrigatoriedade/defaults/limites.
- Transporte e fixtures próprios usam HTTPX2, inclusive seus tipos de erro. Timeout, loopback, recibos e idempotência permanecem. Não há alias global de HTTPX.
- Factory/lifespan/Uvicorn são mantidos para Colab, middleware e isolamento dos testes. SQLite nativo/owners e renderização inline atendem às escolhas explícitas do projeto.
- Respostas financeiras preservam a representação congelada e seus headers; a atualização não reescreve dados/evidências antigas nem muda o motor de crédito.
- A dependência básica de OpenTelemetry não configura exportador/coletor externo.

O OpenAPI permanece 3.0.3 com 43 paths. A comparação anterior/posterior identificou apenas `ctx` e `input`, opcionais no schema genérico `ValidationError`. O novo FastAPI exige `Content-Type: application/json` para corpos JSON: uma requisição sem esse header passa a receber 422 no envelope de validação do aplicativo. Os clientes do simulador e do transporte já enviam o header correto.

## Verificar e retornar

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Compare o OpenAPI e confirme as jornadas de consentimento, empréstimos, Pix, Sicoob e documentação. Versões, execução completa, diferenças de schema e limitações estão em `validation/chg17.md`.

Para retornar, encerre o servidor e restaure o conjunto anterior de código/requisitos e ambiente a partir da referência preservada. Nesta execução local, os arquivos anteriores e o inventário estão em `artifacts/chg17-before/`. Não execute reset destrutivo do Git nem remova evidências. Um banco fictício existente não precisa ser reinicializado durante a atualização.
