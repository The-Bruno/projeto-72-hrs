# CHG-29 — Execução Colab em quatro células simples

**Aprovado explicitamente pelo usuário por “Aprovo”, em 27/12/2026, antes da implementação.**

## Objetivo

Atender a “Então, faça”: adaptar a sequência didática analisada para este repositório, tornando a execução fácil de ler e explicar. O usuário aprovou a direção da simplificação; este documento formaliza os detalhes para o gate SDD. A referência foi lida localmente; nenhum conteúdo privado ou arquivo de material-apoio será copiado para o Git.

O notebook atual já tem quatro células principais, mas mistura inicialização com configuração e diagnósticos extensos. A melhoria é de clareza, organização e quantidade de código visível. Não basta alterar os títulos mantendo a mesma complexidade. O usuário confirmou que a correção anterior de dependências funcionou no Colab; preservá-la.

## RF-81 — Sequência didática

Manter `colab/simulador_banestes.ipynb` e seu gerador sincronizados. Apresentar exatamente quatro células de código obrigatórias, numeradas e com comentários curtos em português:

| Célula | O que o usuário lê e executa | Resultado esperado |
| --- | --- | --- |
| 1 — Baixar e preparar | Clonar `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git` na primeira execução ou atualizar main; instalar requirements.txt; verificar dependências do simulador; preparar Chart.js | Código disponível e dependências prontas; commit carregado identificado |
| 2 — Configurar o banco | Definir o caminho local do SQLite e o modo demonstrativo; deixar Drive claramente opcional | Caminho configurado sem reset; criação/migração ocorre ao criar a aplicação na célula seguinte |
| 3 — Iniciar o servidor | Importar `create_app` de `app.main`, criar a aplicação, iniciar Uvicorn em thread na porta8000 e verificar prontidão por HTTP | Mensagem de sucesso somente após saúde HTTP200 do servidor iniciado |
| 4 — Abrir o simulador | Executar `output.serve_kernel_port_as_window(8000)` | Link/janela nativa do Colab |

Evitar impressões redundantes e sequências difíceis de seguir. Preservar as etapas essenciais visíveis no notebook; um eventual auxiliar pequeno deve ter nome explicativo e reduzir repetição real, sem esconder toda a execução em um comando opaco. Não adicionar dependências para simplificar o notebook.

## RNF-34 — Atualização e preservação

- Sem `rm -rf`, reset_database, exclusão automática, reclonagem obrigatória ou reset financeiro. Banco fora da pasta clonada; criação, seeds e migrações usam a factory existente.
- Antes de atualizar código numa sessão que já carregou a aplicação, interromper com orientação para Reiniciar sessão e Executar tudo. Não reutilizar módulos antigos como se fossem a versão nova.
- Atualizar por fast-forward; conflito ou falha Git deve interromper com saída útil, sem apagar alterações locais. Instalação/download também não podem falhar e anunciar sucesso.
- Manter a validação corrigida: conflitos globais visíveis, bloqueio por incompatibilidade na árvore do simulador. Reutilizar requirements/constraints e tools/check_colab_dependencies.py; não voltar ao bloqueio indiferenciado por pip check global.
- Não criar servidor duplicado ao repetir a célula3. Não aceitar apenas uma resposta de qualquer processo na porta8000 como comprovação de que a aplicação pretendida iniciou. Falha de bind/startup deve ser distinguida de sucesso.
- Verificação de prontidão com espera limitada; não usar sleep fixo como única comprovação. Chamadas internas continuam em TCP loopback8000, um worker.
- Preservar backup SQLite local/Drive existente: restaurar apenas na ausência do banco local, pelo mecanismo SQLite; não sobrescrever banco local usado. Drive permanece desativado por padrão e explicitamente opcional.
- Cloudflare e testes ficam em seção opcional, desativados por padrão, com comentários válidos e instruções curtas. Suíte usa requirements-test.txt e pytest; túnel não é necessário para a janela nativa.
- Manter Python>=3.11, CSS/JS/imagens/fontes inline, fetch relativo e no-store. Reexecução/atualização não muda REST, regras, evidências ou dados bancários.

## Impacto técnico, contratos e dados

Alterar somente o gerador/notebook, documentação de execução e testes de preparação pertinentes. Helpers pontuais de execução podem ser ajustados se necessários aos requisitos acima; nenhum refatoramento dos serviços bancários faz parte deste CHG. Preservar caminho e link públicos do notebook. Não há nova rota, mudança de envelope/status, DDL, migração, alteração de constraints ou da Constituição. Permanecem os contratos /api/v1/saude, / e /docs já existentes.

## BDD — Dado / Quando / Então

1. **CA81-01 — Primeira execução.** Dado um runtime sem repositório/banco, quando executar as quatro células na ordem, então clonar main, instalar/preparar, configurar banco, criar/migrar as três contas e iniciar o servidor antes de abrir a interface.
2. **CA81-02 — Atualização.** Dado um clone e banco existentes, quando reiniciar a sessão e executar tudo, então atualizar por fast-forward e preservar contratos, parcelas, evidências e hashes do SQLite sem reset.
3. **CA81-03 — Código carregado.** Dada sessão com módulos da aplicação já carregados, quando executar a célula1, então orientar reinício antes de pull/importar novos módulos; não anunciar atualização concluída.
4. **CA81-04 — Falha de preparação.** Dados falha Git/pip/download ou conflito real da árvore do simulador, quando preparar, então interromper com detalhes; dado conflito somente global externo, mostrar aviso e continuar após validação da árvore.
5. **CA81-05 — Repetição e porta.** Dado servidor da sessão já ativo, quando repetir a célula3, então não iniciar outro; dada porta ocupada por outro servidor ou falha de inicialização, não anunciar sucesso ao receber HTTP200 do processo errado.
6. **CA81-06 — Drive opcional.** Dado Drive desligado, quando executar tudo, então não solicitar montagem; dado Drive habilitado com backup e sem SQLite local, restaurar via SQLite; dado SQLite local existente, não sobrescrevê-lo.
7. **CA81-07 — Clareza e sincronismo.** Dado notebook gerado, quando inspecionar, então encontrar quatro células obrigatórias numeradas, comentários em português, opções separadas, outputs limpos e menos linhas de código nas quatro células principais que na versão anterior; regenerar não altera o artefato. Auxiliares não escondem as quatro etapas completas.
8. **CA81-08 — Interface e opcionais.** Dado servidor pronto, quando abrir pela célula4, então servir interface inline/no-store e preservar HTTP interno; quando opcionais estiverem desligados, não instalar testes nem iniciar túnel. Simulações locais de execução devem ser identificadas como locais, sem alegar teste real do proxy Google.

## Tarefas e gate

- [x] **T-257** — Inspecionar referência e notebook atual; criar CHG-29 e sincronizar documentos-base antes do código.
- [x] **T-258** — Obter aprovação explícita do CHG-29.
- [x] **T-259** — Preservar baseline e simplificar gerador/notebook em quatro células conforme RF-81/RNF-34.
- [x] **T-260** — Organizar Drive/túnel/testes opcionais e atualizar instruções de execução, preservando os mecanismos existentes.
- [x] **T-261** — Validar os oito BDD e regressões de dependências, factory, SQLite persistido, inline e HTTP entre serviços.
- [x] **T-262** — Comparar legibilidade/linhas com baseline e sincronismo determinístico do gerador; registrar resultados e limitações reais.
- [ ] **T-263** — Revisar privacidade/diff e versionar SDD separado da implementação em Conventional Commits.
- [ ] **T-264** — Publicar main, verificar SHA remoto e entregar o mesmo link Colab atualizado; informar qualquer bloqueio real.

Ordem: T-257 → aprovação T-258 → T-259/260 → T-261/262 → T-263/264. Implementado após aprovação: quatro células59→42 linhas;61 testes aprovados, sem falhas/erros/pulos. [Evidências e limites](../../validation/chg29.md). Banco e serviços bancários preservados. Publicação bloqueada por escrita negada de index.lock; nenhum commit/push novo, nem execução desta versão no Colab real pelo agente.
