# Evidências de execução — 24/12/2026


## CHG-04 — layout v2 e fluxo contextual validados localmente

Simulador → Fluxo central → Raio-X largo à direita. Somente cards participantes, cadeia de 120ms, cancelamento de interações antigas, histórico e movimento reduzido. **78 testes aprovados, zero falhas/pulos em 232,09s**, incluindo dez testes incrementais e regressão dos CHG-01/02/03. Cinco resoluções inspecionadas, geometria e teclado verificados. [Relatório CHG-04](chg04.md). Confirmação desta versão no Colab real permanece pendente; as execuções Colab abaixo são históricas. Constituição e contratos financeiros preservados.

## CHG-03 — redesign aprovado e validado localmente

Cabeçalho azul Banestes, três painéis e timeline vertical implementados conforme a nova referência privada. **68 testes aprovados, zero falhas/pulos em 157,28s**, incluindo regressão CHG-01/02 e cinco testes incrementais. Geometria comparada em 1585×992 e renderizações inspecionadas em cinco resoluções. Fonte e ícones embutidos para Colab. [Relatório CHG-03](chg03.md). Confirmação desta versão no Colab real continua pendente; os testes Colab históricos abaixo são da base anterior. A Constituição está intacta.

## CHG-02 — atualização local aprovada

Endpoint clicável com documentação contextual e regras, além de Request/Response ampliados, implementados após aprovação explícita do usuário. Regressão completa: **63 testes aprovados, zero falhas/pulos**. OpenAPI 3.0.3 validado; teclado, snapshots históricos, conteúdo inerte e quatro resoluções verificados. [Relatório CHG-02](chg02.md). A execução deste incremento no Colab real permanece pendente; os 54 testes Colab registrados abaixo pertencem à versão base. A Constituição não foi alterada.

## Atualização da implementação e validação integrada

O bloqueio do perfil padrão foi resolvido por **execução elevada aprovada no aplicativo**, sem mudar a política global. O perfil continua `workspace-write`, com entradas explícitas de leitura para `.git`, rede restrita e `approvals_reviewer=auto_review`. O teste padrão retornou acesso negado em `.git` e falha de DNS; a mesma verificação elevada comprovou escrita e acesso ao repositório. PyPI, jsDelivr e os downloads oficiais do Chromium funcionaram nessa execução.

O alias `python` do Windows apontava para a Microsoft Store. Foi usado o Python 3.12.14 incluído no Codex para criar `.venv`, sem alterar a instalação do usuário. FastAPI 0.115.6, Pydantic 2.10.4, Uvicorn 0.34.0, httpx 0.28.1, pytest 8.3.4, openapi-spec-validator 0.7.2, Playwright 1.49.1 e Chromium 131 foram instalados. Manifesto completo em [environment.txt](environment.txt).

Correções sobre o trabalho existente:

- Schemas monetários e mapas de preferências compatíveis com OpenAPI 3.0.3, verificados com o validador real; números continuam estritos, finitos e limitados a centavos.
- Navegação após consentimento Open Finance e retorno ao início sem reabrir consentimento já respondido; nomes acessíveis de Pix e Empréstimos.
- Seleção do histórico atualiza a correlação do fluxograma; painel de blocos com rolagem própria para preservar proporções.
- Testes de navegador aguardam o estado HTTP/renderizado e liberam servidor, navegador e diretório temporário mesmo após falha.
- Suíte ampliada para 54 testes: 43 de domínio/DTO/HTTP/governança e 11 de Chromium. Inclui sete modalidades × três perfis, preferências ausentes/desabilitadas/habilitadas/revogadas, falha de auditoria com rollback, Pix negado sem débito, ciência de Pedro, crédito/parcelas e mudança externa com bloqueio dinâmico.

Comando de aceitação: `.venv/Scripts/python -m pytest -q --junitxml=artifacts/acceptance.xml`. A publicação exige **54 aprovados, zero falhas e zero pulos**; `tools/publish.ps1` interrompe antes dos commits/push se houver falha ou pulo. O único aviso observado é uma depreciação interna Starlette/AnyIO, sem falha funcional.

Inspeção HTTP/Chromium: login, Home, preferências, Menu, Pix, Painel/Chart.js, ofertas, histórico externo, crédito, parcelas, Sicoob e reset. Responsividade em 1920×1080, 1440×900, 1280×720 e 390×844; JSON com HTML permanece inerte. As imagens de trabalho em `artifacts/` contêm apenas a demo sintética e ficam ignoradas. A composição mantém quadro macOS, telefone Android, seta curva, Raio-X e cards de stack; o fluxograma acrescenta uma coluna rolável à referência original. Aceite de UX/EV-06 permanece pendente.

Medição local reproduzível: `.venv/Scripts/python tools/validate_runtime.py`, 30 simulações após uma de aquecimento, HTTP localhost/Uvicorn + Chromium, Windows 11/Python 3.12.14. **p95 frontend 38,2 ms; backend 19 ms; zero erros JavaScript**. Amostras em [runtime-local.json](runtime-local.json). Isso não mede o proxy Google nem representa SLA Colab. A célula opcional de testes do notebook também executa essa medição no kernel.

Publicação: remoto autorizado `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`, branch `main`, push normal sem força. SDD, banco, API, interface, Colab e testes possuem grupos de commits separados; o commit inicial `e86045a1ba3cbe9cfbdb84a8820a5326c6ed9e74` foi confrontado com `refs/heads/main` e coincidiu. `AGENTS.md`, `material-apoio/`, bancos e artefatos de teste permanecem ignorados e são recusados pelo script se aparecerem no staging.

Colab real: quatro células principais executadas no Google Compute Engine, commit inicial `e86045a`; abertura pelo proxy confirmou login/preferências, Painel com R$9.000/10%, Sicoob com R$24.000 e atualização única para R$33.000/43,33%/ALTA. Swagger renderizou OAS 3.0 no mesmo proxy. A célula opcional executou sem exceções; seu stdout herdado não ficou visível no notebook, por isso foi corrigida para capturar e imprimir os resultados. Atualização final confirmada: revisão `eee16cd` executada no Colab/Python 3.13.18, 54 testes aprovados em 77,74s. Trinta simulações pelo proxy real: p95 frontend 578ms/backend 27ms; kernel localhost 77,9ms/31ms. Relatório completo em [colab.md](colab.md). Pendências de aceite: persistência Drive real e EV-01…EV-06. Não há aprovação de áreas inventada; o aceite final de negócio permanece condicionado às seis evidências.

## CHG-01 aprovado — fluxo em todas as interações

Aprovação explícita em 24/12/2026. Coluna visível desde o login; captura de navegação, controles e escolhas locais sem fabricar HTTP ou evidências; chamadas internas/externas e histórico mantêm trace/correlação real. Ocultação manual é respeitada até a próxima interação; polling técnico não reabre o painel. Regressão completa: **54 aprovados, zero falhas/pulos**, incluindo seis critérios incrementais distribuídos nos testes de navegação, APIs/histórico e responsividade. Screenshots em `artifacts/browser/` e `artifacts/runtime/`, ignorados.

## Histórico anterior à liberação do aplicativo

As seções abaixo preservam a primeira rodada de validação, quando rede e Git ainda estavam bloqueados. Seus números e bloqueios são históricos; o estado corrente está na atualização acima.

## Resultado local comprovado

- Banco SQLite do SDD implementado com 27 tabelas, seeds sintéticos e proteção append-only.
- `python -m unittest discover -s tests -q`: 44 testes descobertos, **23 aprovados e 21 pulados explicitamente por dependências ausentes**. Testes pulados não significam critérios aceitos.
- Domínio: três perfis e sete produtos, opt-in/revogação, dedupe/linhagem, métricas Gold, fronteiras de risco, pro-forma, cronograma, contratação, mudança externa e bloqueio de simulação anterior, hash/calendário/triggers, reset e backup consistente.
- DTOs: valores monetários estritos, campos extras rejeitados, confirmação explícita e identificadores sintéticos.
- `node --check app/static/app.js`: sintaxe válida.
- Python: AST de todos os módulos e de seis células de código do notebook válida (quatro principais e duas opcionais).
- `tools/inspect_static.cjs`: 11 telas renderizadas no Chrome com fixtures sintéticas produzidas pelo domínio; larguras 1920/1440/1280/390; sem erros JavaScript ou transbordamento horizontal. JSON com HTML permaneceu texto inerte. Essa inspeção **não executa o backend HTTP**.
- Inspeção visual local de login, Home e Painel realizada; screenshots de trabalho ficam em `artifacts/`, ignorado pelo Git.
- `git check-ignore`: AGENTS.md, material-apoio e artefatos privados permanecem excluídos. Somente os cinco ativos de imagem autorizados integram `app/static/`.

Runtime local de teste: Python 3.12 do ambiente já instalado, SQLite nativo, Pydantic 2.14.3 disponível localmente e Chrome com Playwright Node existente. O ambiente completo fixado em requirements ainda não foi instalado; compatibilidade com todas as versões fixadas não foi declarada validada.

## Bloqueios observados

1. O perfil da tarefa declara `.git` como somente leitura: `git add` falha ao criar `.git/index.lock`; configurar origin também retorna Permission denied.
2. Rede de processos bloqueada: conexões curl a PyPI/Python.org falharam; pip não conseguiu obter a versão fixada de FastAPI. Não há FastAPI/httpx/uvicorn/pytest no Python local utilizado.
3. Portanto **não houve commit, configuração do remoto nem push**. Git está inicializado em main, sem commits. Todos os arquivos de implementação estão locais e não versionados.

## Ainda exigido para concluir a tarefa

- Liberar execução Git e acesso de instalação no perfil do ambiente, mantendo os arquivos pessoais ignorados.
- Criar primeiro o commit SDD e depois os commits atômicos de implementação; `tools/publish.ps1` contém a sequência revisável, valida privacidade e só tenta push depois dos testes.
- Instalar requirements/Chart.js/Chromium e executar os 21 testes HTTP/browser integrados preparados em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, corrigindo qualquer falha real.
- Validar OpenAPI 3.0.3 com validador, falhas de auditoria, carência Pix e concorrência no servidor real.
- Executar o notebook no Colab real, incluindo proxy/docs, instalação das versões, backup/restore no Drive e medida p95. A inspeção de sintaxe não comprova execução Colab.
- Fazer push normal para `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`, branch main, e conferir o commit remoto; sem force push.
- Obter evidências reais EV-01…EV-06. Essas aprovações continuam pendentes e não foram inventadas.

O protótipo local está preparado, mas **a entrega completa solicitada ainda não está concluída** enquanto esses gates permanecerem abertos.
