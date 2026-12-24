# CHG-04 — composição v2 e fluxo contextual em cadeia

Data: 24/12/2026. [Incremento aprovado](../sdd/changes/CHG-04-ordem-paineis-layout-v2.md) pela mensagem explícita “aprovo”, registrada antes do código. RF-32/33/34, CA-32/33/34 e T-55…T-61.

## Resultado comprovado

**78 testes aprovados, zero falhas, zero erros e zero pulos em 232,09s.** São os 68 testes anteriores e dez testes incrementais em `tests/test_chg04.py`, com FastAPI real, SQLite temporário e Chromium. Dois avisos de depreciação de dependências não causaram falhas. Comando:

```powershell
.venv/Scripts/python.exe -m pytest -q -o cache_dir=artifacts/pytest-cache-chg04 --junitxml=artifacts/chg04-acceptance.xml
```

`node --check app/static/app.js` e `git diff --check` também concluídos. As expectativas antigas de posições das colunas e quantidade de placeholders foram substituídas explicitamente pelo CHG-04; as verificações de tema, jornadas e contratos foram conservadas. As verificações que dependem da apresentação agora aguardam o card correspondente, sem bloquear a aplicação até a animação terminar.

## Comportamento entregue

- Ordem visual e DOM: **Simulador → Fluxo → Raio-X**, com Raio-X largo à direita. Ocultar o fluxo redistribui o espaço para os dois painéis restantes; a próxima interação o reabre.
- Fluxo local contém somente App/Ação local/Interface atualizada. HTTP deriva participantes dos eventos da correlação e de resultados explícitos. Fontes não chamadas, pipeline não executado por uso de cache e nós não avaliados ficam ausentes.
- Uma chamada direta no Sicoob não inclui uma API interna Banestes inventada. Selecionar histórico identifica o contexto histórico; uma operação externa selecionada usa seu próprio escopo dentro da correlação.
- Primeiro card imediato; seguintes com intervalo programado de 120ms e entrada visual suave. Requisição, resposta e navegação não aguardam a fila visual. As etapas seguem a sequência observada do trace e a ordem dos nós avaliados, sem afirmar que o efeito mede o tempo de processamento.
- Nova interação cancela a apresentação anterior. Respostas e polls tardios não substituem o fluxo atual. Polling repetido atualiza elementos existentes, sem duplicação ou reinício. Inicialização tardia também respeita uma interação já iniciada pelo apresentador.
- Movimento reduzido elimina espera/transição visual. A apresentação não toma foco, não executa operações financeiras nem cria evidências. Na falha do trace, mostram-se apenas participantes comprovados por request/response, com aviso de rastro indisponível; a existência de métricas em cache não comprova nova Bronze/Silver/Gold.

## Evidências BDD

| Critérios | Verificação |
| --- | --- |
| CHG04-CA-01/02/05 | Teste de ordem DOM, posições/proporções e cinco resoluções; geometria anterior atualizada e validada no CHG-03; navegação de teclado. |
| CHG04-CA-03 | Teste de ocultação com aumento da largura do Raio-X, ausência de reabertura por polling e reabertura na próxima interação. |
| CHG04-CA-04/06 | Regressão completa CHG-01/02/03, JSON real, modais, snapshots, contratos, proxy relativo, fonte inline e privacidade. |
| CHG04-CA-07 | Consultas simples; fontes/pipeline reais; cache; bloqueio por vulnerabilidade sem nós posteriores; alerta de suitability e bloqueio prospectivo; Sicoob direto; histórico externo; trace indisponível. |
| CHG04-CA-08 | Relógio controlado do navegador: card inicial imediato e entradas seguintes em 120ms/240ms. A resposta HTTP é recebida enquanto a fila está pendente. Rerenders no intervalo não reiniciam a cadência. |
| CHG04-CA-09 | Clique rápido substitui cadeia; resposta HTTP retida e liberada depois da nova ação não repinta o fluxo; mesmo teste para poll atrasado; seleção histórica mantém correlação; polling repetido preserva identidade DOM dos cards. |
| CHG04-CA-10 | Movimento reduzido mostra todos os participantes imediatamente; foco preservado; ocultação cancela entradas e permanece respeitada após avanço do relógio. |

## Comparação visual

Inspeção renderizada em **1920×1080, 1585×992, 1440×900, 1280×720 e 390×844**, sem overflow horizontal da página. Alvos em 1585×992:

| Região | Resultado (x, y, largura, altura), px | Alvo aproximado |
| --- | --- | --- |
| Simulador | 20; 78; 368,50; 866 | 20; 78; 369; 866 |
| Fluxo | 400,50; 78; 364,53; 866 | 400; 78; 365; 866 |
| Raio-X | 777,03; 78; 787,97; 866 | 777; 78; 789; 866 |
| Telefone | 58,25; 145; 300; 624 | 58; 145; 300; 624 |

As posições/dimensões estão dentro das tolerâncias aprovadas. A referência v2 orienta composição e tema; os cards não aplicáveis desenhados nela foram removidos conforme solicitação textual posterior do usuário. O espaço do fluxo pode ficar livre quando há poucas etapas, preservando a altura/alinhamento dos painéis. Nas larguras menores, a grade se adapta e o empilhamento mantém a ordem estrutural. Screenshots de trabalho: `artifacts/browser/chg04-layout-*.png` e `chg04-denied.png`, ignorados e com dados sintéticos.

## Privacidade e limites

Somente HTML/CSS/JS e testes de interface foram alterados; regras financeiras, APIs, SQLite, auditoria e notebook não mudaram. Assets continuam inline/no-store e URLs relativas; a fonte licenciada já distribuída permanece a mesma. A Constituição conserva o hash `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`.

`AGENTS.md`, `material-apoio/novo-layout-v2.png`, bancos e artefatos gerados continuam fora do Git. Nenhuma imagem privada foi copiada ou publicada. Validação desta versão realizada **localmente**, incluindo prefixo simulado de proxy; confirmação no Colab real permanece pendente. Os resultados Colab anteriores continuam históricos. Drive real e evidências EV-01…EV-06 permanecem pendentes; não há aceite de áreas inventado.

Para abrir a atualização no Colab: reiniciar a sessão de execução, executar as quatro células principais e conferir o commit obtido na primeira célula; abrir a janela fornecida pela quarta. Se usar túnel público, sua execução é opcional e pode fornecer uma nova URL.

Publicação confirmada em 24/12/2026: push normal de `519e835` até `8ad24ef` em `origin/main`, remoto `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`. Commits separados: especificação `7a50399`, aprovação `ddde25c`, estilo `82f9b17`, funcionalidade `d167176`, testes `3899b85` e evidências `8ad24ef`. O hash remoto de main coincidiu com o local. Este registro adicional é documental e não altera o código testado.
