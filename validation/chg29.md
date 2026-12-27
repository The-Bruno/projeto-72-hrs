# CHG-29 — Quatro células simples no Colab

Aprovado por “Aprovo”, em27/12/2026 antes do código. Implementado localmente em tools/build_notebook.py e colab/simulador_banestes.ipynb, com auxiliares específicos de banco/prontidão em tools/colab_runtime.py. A execução principal continua explícita: baixar/preparar, configurar banco, criar aplicação/iniciar servidor e abrir interface.

## Clareza e preservação

Quatro células principais: **59→42 linhas**, redução de28,8%, incluindo comentários e sem linhas vazias antes/depois. Por célula:20/17/19/3 →20/7/11/4. Essa métrica considera apenas o código visível nas quatro células, não uma redução no tamanho total do projeto. A leitura conserva a factory, configuração Uvicorn, criação da thread e janela Colab. Auxiliares isolam backup/restauração e espera de prontidão; não encapsulam toda a execução.

O banco continua fora do clone, com criação/migração pela factory existente. Não há exclusão de pastas ou reset automático. Drive tem opção explícita na célula2, desligada por padrão; restaura via SQLite somente na ausência do arquivo local. Arquivo temporário é fechado antes da troca, inclusive no Windows. As células opcionais de túnel e testes estão comentadas e desabilitadas por padrão.

A célula1 preserva instalação fixada, verificador da árvore de dependências, Chart.js, atualização fast-forward e bloqueio antes de atualizar módulos já carregados. Prontidão exige Uvicorn iniciado, thread viva e saúde HTTP200; não aceita200 de um processo alheio na porta. Prazo excedido solicita encerramento do servidor.

## Testes executados

Comando: `python -m pytest -q -p no:cacheprovider tests/test_chg29.py tests/test_colab_dependencies.py tests/test_chg28.py tests/test_acceptance_sdd.py tests/test_chg17.py -k "not UpdatedBrowser and not AuditBrowser" --junitxml=artifacts/chg29-regression.xml`.

**61 aprovados, zero falhas/erros/pulos, em78,47s.** Dois testes de navegador foram excluídos explicitamente desta regressão: não houve mudança de interface. A suíte integral não foi reexecutada nesta rodada. Primeira execução dos nove testes novos teve oito aprovações e uma falha no teste por usar nomes de tabelas inexistentes; corrigidos para contratos_credito/parcelas_credito e rechecados na regressão acima, sem alterar a aplicação para satisfazer o teste.

| Critério | Evidência executada |
| --- | --- |
| CA81-01 | Clone/instalação simulados com comandos inspecionados; execução real das células2/3 em SQLite temporário e Uvicorn/TCP, três contas presentes |
| CA81-02 | Fast-forward simulado; contratação HTTP real seguida de reabertura pela factory conserva contas, contratos, parcelas, provas/hashes e migrações |
| CA81-03 | Código carregado impede qualquer comando Git/pip, antes da atualização |
| CA81-04 | Falhas simuladas de clone/pull/pip/verificador/vendor interrompem antes do sucesso; testes existentes de árvore cobrem conflitos globais e internos |
| CA81-05 | Célula3 repetida mantém a mesma thread; porta ocupada por servidor HTTP200 falha no bind e não anuncia sucesso; timeout é limitado |
| CA81-06 | Montagem Google simulada, backup/restauração SQLite reais; Drive desligado não monta, e banco local modificado prevalece sobre backup |
| CA81-07 | Quatro células numeradas, opcionais separados, sintaxe compilável, outputs limpos, redução59→42 e geração determinística |
| CA81-08 | GET/real confirma inline/no-store e endereço interno configurado; janela Google simulada recebe porta8000; opcionais desativados não iniciam processos |

`python tools/check_colab_dependencies.py` verificou41 pacotes locais compatíveis. `git diff --check` passou. Nenhuma alteração em app/, requirements.txt, constraints.txt ou Constituição; sem mudança de REST, DDL, regras bancárias ou auditoria. Arquivos privados seguem ignorados e não rastreados. Fixtures históricas mantidas; fixture nova registra somente hash/contagens do notebook anterior.

## Publicação e limites

A tentativa de preparar SDD em Git falhou com `Unable to create .git/index.lock: Permission denied`. Sem commit/push novo desta entrega. A consulta de github.com:443 também falhou nesta rodada. O script de publicação inclui o auxiliar novo, separa commits SDD/Colab/testes/documentação e conserva gates completos, revisão de privacidade, fast-forward e confirmação do SHA remoto.

Para continuar no PowerShell do usuário, dentro do projeto: `.\tools\publish.ps1 -SkipDependencyInstall`. O script revalida a suíte integral antes do push. Depois de confirmar a publicação, abrir o [mesmo notebook Colab](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb), reiniciar a sessão e Executar tudo.

Esta versão nova não foi executada no Colab real pelo agente. Proxy Google, montagem/autorização Drive e túnel público não foram validados ao vivo. O sucesso informado pelo usuário antes do CHG-29 refere-se à correção anterior de dependências, não a este notebook simplificado. T-257…262 concluídas localmente; T-263/264 permanecem pendentes por publicação bloqueada neste perfil.
