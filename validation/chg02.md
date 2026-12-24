# CHG-02 — documentação contextual e JSON ampliado

Data: 24/12/2026. Aprovação explícita do usuário: “Sim, aprovo”.

## Implementação

- Caminho do endpoint abre documentação da operação por método/template, incluindo requisições históricas e fontes simuladas. Matching prioriza rotas literais e conserva query como contexto.
- OpenAPI 3.0.3 enriquecido para as 29 operações, com finalidade, regras implementadas, cabeçalhos, tags e identificadores estáveis. Metadados `x-demo` distinguem origem, regras, etapas de dados e auditoria. Schemas continuam derivados dos DTOs reais.
- Visualizador documental mostra parâmetros, corpo esperado, respostas e regras, com atalho relativo à operação no Swagger. Resultado desta chamada vem da resposta selecionada; o visualizador não repete a operação.
- Ampliar Request/Response abre dialog quase em tela inteira, com contexto e JSON integral. Linhas longas quebram visualmente e documentos maiores que o viewport têm rolagem vertical. O snapshot aberto não muda quando chega uma nova resposta.
- Teclado, contenção/restauração de foco e fechamento por Escape ou botão. Conteúdo de JSON/schema permanece inerte. Nenhuma migração de banco ou alteração da Constituição.

## Verificação executada

Comando: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --junitxml=artifacts/acceptance-chg02.xml`.

**63 aprovados, zero falhas e zero pulos, em 161,06 segundos.** Inclui 54 testes anteriores e nove novos testes que cobrem os dez critérios CHG02-CA-01…10. Dois avisos de depreciação de dependências não impediram a execução.

Após a regressão, o cenário CHG02-CA-01/03 foi reforçado para consultar decisões reais de Carlos negada por vulnerabilidade (403) e Mariana aprovada (200), com consentimentos válidos e versões verificadas no modal. Reexecução dirigida: **1 aprovado em 7,53 segundos**; nenhum código de aplicação mudou após a regressão completa.

Novos testes: `tests/test_chg02.py`. Verificam documentação POST sem reexecução/evidência; templates/query/rotas literais; fontes externas via histórico; regras e snapshot de resultado; falha de schema e repetição; link de operação; Request sem corpo; JSON com 800 itens e último campo íntegro; snapshot após outra chamada; foco/teclado; conteúdo malicioso inerte e referência recursiva; URLs sob prefixo de proxy; schema OpenAPI válido com metadados e IDs únicos.

Inspeção renderizada: 1920×1080, 1440×900, 1280×720 e 390×844, incluindo modal JSON sem transbordamento horizontal, fechamento alcançável e conteúdo preservado. Capturas da demo sintética ficam em `artifacts/browser/` e `artifacts/presentation/`, ignorados pelo Git. `node --check app/static/app.js` passou.

O teste com prefixo usa servidor real e encaminhamento no navegador; **não equivale a executar este incremento no Colab real**. A validação Colab anterior, com 54 testes, permanece registrada separadamente em [colab.md](colab.md). Para verificar o CHG-02 no Colab, atualizar o checkout para a revisão publicada, reiniciar somente o servidor controladamente e conferir endpoint/documentação/JSON pelo proxy.

## Apresentação solicitada

O usuário também solicitou apresentação para gestores de Negócios e Tecnologia contando a construção do sistema. A entrega tem 16 slides, capturas somente da demo fictícia, diagramas/tabelas editáveis e notas de apresentação com fontes. Cobre problema/jornadas, SDD, assistência por IA com aprovação humana, perfis, cenário Sicoob, arquitetura, Medallion, motor, auditoria, Raio-X, Colab, testes e decisões pendentes das áreas.

O serviço de apresentações em Spaces criou um documento, mas sua preparação para edição/inspeção foi rejeitada pelo serviço; não houve slides salvos nele. Foi usado o fallback PowerPoint local previsto na skill de Apresentações. Fontes dos números: Spec, implementação e relatórios de validação. Os 63 testes são locais; os 54 e p95 de 578ms são da versão base no Colab, sem atribuir SLA ou aceite regulatório. Validação no PowerPoint nativo não é declarada.

Arquivo local final: `artifacts/deliverables/simulador-banestes-gestores-final.pptx`, ignorado pelo Git. Revisão visual dos 16 slides, com correções de encaixe no diagrama de arquitetura e título do quadro de documentação. Validador local aprovou estrutura, layout, pontuação semântica de títulos, família Arial e reimportação. O arquivo mantém seis tabelas nativas, diagramas editáveis e 16 notas contendo orientações e fontes; a aritmética e o escopo das medidas foram conferidos contra Spec e relatório Colab. Recibo técnico privado em `artifacts/presentation/validation-final.json`.

Pendências de negócio anteriores continuam: execução Drive real e evidências EV-01…EV-06. Nenhuma conversa ou aprovação de área foi fabricada.

## Publicação

Push normal confirmado para `origin/main` em 24/12/2026, remoto autorizado `jorgyan-lab/desafio-72-hrs-v2`. Commits separados: `2c77c39` SDD/aprovação, `a609342` API documental, `e2ecb98` UI, `c6d2ac4` testes e `d8e8735` resultados. Nenhum arquivo de `material-apoio/`, AGENTS, banco ou captura foi versionado. A apresentação final é um arquivo local separado, não um arquivo publicado nesse remoto.
