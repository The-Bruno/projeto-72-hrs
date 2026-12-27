# CHG-28 — Auditoria obrigatória e atualização Colab

Aprovado pelo usuário em26/12/2026 antes do código, incluindo a substituição pontual de C-05. Implementado e validado localmente. **Publicação bloqueada pelo ambiente; nenhum commit/push novo.**

## O que mudou

Política explícita por procedimento/fundamento, com padrão sem guarda regulatória. Entrada, leituras comuns, ferramentas, reset e Pix com saldo não criam provas de cinco anos automaticamente. Escolhas/revogações, avaliações de oferta/crédito e painel preservam seu conteúdo necessário. A prova de autorização SCR recebe marcos vinculados à consulta efetiva; projeção do prazo não modifica o documento/hash original. Consulta em cache ou referências entre serviços não copiam a mesma prova a cada salto HTTP.

Metadados aditivos no envelope/OpenAPI3.0.3: fundamentos, marco_retencao, retencao_efetiva_ate. Interface oculta badge sem prova identificada e distingue evidência vinculada de criação. Diagramas de login e Pix com saldo deixam de sugerir guarda automática. Uma falha técnica depois de avaliação concluída preserva a decisão real e a prova da avaliação; não a transforma em negativa regulatória fictícia.

Migração6 acrescenta audit_marcos_retencao, índice, unicidade e triggers imutáveis; contratos, saldos, parcelas, recibos, provas, hashes e checksums legados preservados. Classificação de auditoria permanece separada da classificação técnica/exclusão/atomicidade do executor. Constituição alterada apenas em C-05, com o texto aprovado.

Gerador e notebook sincronizados com o repositório/main existentes. Primeira célula exige reinício quando detecta módulos antigos, antes de pull/importar código. SQLite existente é migrado sem reset; quatro células principais, loopback8000, assets inline/no-store e fetch relativo preservados.

## Verificação e evidências

[Resultados consolidados](chg28-results.json): **276 testes distintos aprovados**, sem falhas ou pulos pendentes. Isso é um consolidado de execução integral e rechecagens, não uma alegação de execução integral única sem falhas. As rechecagens substituem os resultados das versões corrigidas; algumas execuções ocorreram em paralelo.

- Integral:275 testes,271 aprovados e4 falhas em expectativas antigas (badge, auditoria de ferramentas, hash de JS e versão máxima da migração).
- Rechecagem inicial:16/27 aprovados; o novo teste de browser não encerrava os cleanups de seu helper, contaminando os testes seguintes. Harness corrigido, sem alterar aplicação para tratar esse erro.
- Rechecagem corrigida:27/27 aprovados, incluindo auditoria, browser e preservação de Fluxo nas ferramentas.
- Diagramas/PDF:12/12 aprovados após atualizar os cenários sem obrigação de prova.
- Contratos/migração/novos testes:16/16 aprovados.
- Rechecagem final de domínio, empréstimos, consentimentos, Pix, governança, atomicidade, transporte e auditoria:66/66 aprovados, incluindo o novo caso de conflito técnico após avaliação concluída. Total consolidado aumenta de275 para276 por esse caso adicional.

As execuções sanitizadas estão nos JSON chg28-*-results.json. Traces brutos, XML e capturas ficam em artifacts/ ignorado; nenhum caminho pessoal de stack trace foi publicado nesses JSON.

[Integridade](chg28-integrity.json):36 fixtures históricas intactas, documentos SDD anteriores ao CHG-28 preservados e C-05 como única seção alterada da Constituição. DDL incremental testado em banco novo e legado, FK, hash, imutabilidade, rollback, replay e reabertura. OpenAPI3.0.3 mantém60 caminhos; overlay incremental acrescenta apenas mudanças aprovadas, sem substituir fixtures históricas. Notebook com células compiláveis e outputs/execution_count limpos. `pip check` e parser PowerShell aprovados; `git diff --check` sem erro de whitespace.

[Medição local](chg28-runtime.json):30 amostras,1 aquecimento, Chromium/HTTP real, sem erros JavaScript. p95 frontend1375,1ms e backend1145ms durante execução concorrente da suíte. Está abaixo do alvo demonstrativo de2s, mas não mede proxy Google nem constitui SLA Colab. [Servidor local observado](chg28-live.json):GET/200, no-store, assets inline e badge condicional presentes. Capturas de entrada sem selo e de escolha salva com selo inspecionadas; fontes e layout preservados.

## Publicação e pendências reais

A tentativa autorizada de preparar os documentos em Git falhou, inclusive na repetição final: `Unable to create .git/index.lock: Permission denied`. As primeiras consultas ao remoto falharam ao conectar github.com:443, mas a consulta final funcionou: origin/main continua em8205ee86bc1ff772a50f5d427b15218fb37a4296, igual ao HEAD local antigo. Não há commit novo nem publicação desta entrega. O bloqueio atual é somente a escrita Git neste perfil; acesso de leitura ao remoto foi recuperado. Não houve tentativa de forçar push ou mudar ACL/permissões do ambiente.

`tools/publish.ps1` foi atualizado para os diretórios atuais: revisão de staged/privacidade, testes sem pulos, geração do notebook, fetch/verificação de divergência, commit SDD separado da implementação, commits por responsabilidade e push normal com confirmação de SHA remoto. Movimentos acoplados de módulos/assets são mantidos juntos para não fabricar commits históricos nem deixar a fábrica apontar para arquivos inexistentes. output/, bancos, material-apoio/, AGENTS.md e ambientes não entram nos grupos. O script teve sintaxe validada; seu caminho de publicação real continua pendente, pois depende de escrita Git permitida no ambiente em que for executado.

Em PowerShell normal, no diretório do projeto, a continuação preparada é:

```powershell
.\tools\publish.ps1 -SkipDependencyInstall
```

O comando revalida a suíte e só publica se os gates passarem; `-SkipDependencyInstall` reutiliza as dependências/Chromium já instalados, sem pular testes. Depois de confirmação do SHA remoto, abrir o [notebook Colab](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb), reiniciar a sessão sem excluir arquivos e Executar tudo. A primeira célula imprime o commit carregado. Não executar esse script enquanto outra tarefa estiver alterando os arquivos do projeto.

**CA80-02 permanece sem aceite de publicação. Colab e Drive reais não foram executados nesta rodada.** T-254 tem verificações técnicas aprovadas e esse aceite remoto pendente; T-255 tem documentação/revisão prontas, mas commits bloqueados; T-256 depende da publicação. EV-01…06 continuam pendentes, sem evidência inventada de conversa com áreas. Esta entrega não certifica conformidade bancária de produção.
