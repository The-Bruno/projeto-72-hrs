# Simulador Banestes • Raio-X da API

CHG-29: o [notebook Colab](colab/simulador_banestes.ipynb) tem quatro células numeradas e comentadas: **baixar/preparar → configurar banco → iniciar/verificar servidor → abrir simulador**. O código das quatro células passou de59 para42 linhas. Para atualizar uma sessão usada, selecione **Reiniciar sessão** e depois **Executar tudo**, sem excluir arquivos. O SQLite é criado/migrado automaticamente ao iniciar a aplicação; dados existentes são preservados. Drive é uma opção na célula2; link público e testes ficam em células opcionais desligadas por padrão. O estado de validação/publicação está em [validation/chg29.md](validation/chg29.md).

Correção da célula 1 do Colab: o diagnóstico global de `pip check` fica visível, e `tools/check_colab_dependencies.py` valida os requisitos fixados e as dependências ativas do simulador. Conflitos externos geram aviso; incompatibilidades da aplicação impedem continuar com identificação do requisito. A instalação sozinha não comprova compatibilidade. [Validação local e limites](validation/colab-dependencies.md).

CHG-28: [auditoria regulatória por procedimento](docs/auditoria-regulatoria.md), sem guarda automática de acessos/leituras comuns. Migração6 preserva documentos, hashes e dados financeiros, acrescentando marcos de retenção da autorização SCR. No Colab, reinicie a sessão sem excluir arquivos e execute as quatro células; a primeira imprime o commit carregado. A publicação da versão atual será confirmada pelo SHA remoto no relatório de validação, não apenas pela existência do link abaixo.

CHG-27 implementado localmente: no primeiro acesso, **Continuar** no popup abre as preferências; **Ver depois**, ×, Escape ou Voltar deixam usar a Home. Iniciar crédito com escolhas ainda pendentes reapresenta o aviso. Continuar não autoriza automaticamente; salvar todas desmarcadas resolve a etapa e conserva as regras próprias de ofertas/Pix. 89 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os oito BDD novos; sem pendências de falha, erro ou pulo. [Evidências e limites](validation/chg27.md). Atualize com Ctrl+F5.

CHG-26 implementado localmente: **oito atalhos na Home em duas linhas de quatro**, Menu azul no canto inferior direito do smartphone e somente Saque FGTS dentro dele. Painel de Dívidas mantém o banner. Request/Response dividem a altura quando extensos; JSON curto libera espaço ao outro. Fontes preservadas. 103 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os dez BDD novos; sem pendências de falha, erro ou pulo. [Evidências e limites](validation/chg26.md). Atualize com Ctrl+F5.

CHG-25 implementado localmente: **Opções → Histórico da sessão** abre o popup com contador e consulta das chamadas sem reexecutá-las. O bloco antigo abaixo do Response foi removido. 244 testes distintos aprovados no consolidado integral/rechecagem, incluindo os cinco BDD novos; sem pendências de falha, erro ou pulo. [Evidências e limites](validation/chg25.md). Atualize a página local com Ctrl+F5.

CHG-24 implementado localmente: dobra verde no “b” da marca e setas do Fluxo somente entre APIs com relação real pai→filho. Chamadas independentes ficam separadas; ramificações preservam o chamador. Fontes e dimensões dos cards mantidas. **124 testes aprovados na regressão afetada**; [evidências e limites](validation/chg24.md). Atualize a página com Ctrl+F5.

Protótipo com dados 100% fictícios para apresentação das jornadas relacionadas às Resoluções BCB 601, 602 e 603.

[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb)

Abra o notebook e selecione **Ambiente de execução → Executar tudo**. As quatro células principais obtêm o repositório, instalam dependências, inicializam SQLite, sobem FastAPI e abrem a janela. É necessário autorizar a execução do notebook no Google. Persistência no Drive é opcional e exige autorização Google quando habilitada.

Para carregar uma atualização em um notebook já aberto: reinicie a sessão de execução do Colab e execute novamente as quatro células principais, na ordem. A primeira célula atualiza `main` com `git pull --ff-only` e imprime o commit obtido; a quarta abre a página. Reiniciar evita conservar módulos Python e servidor de uma versão anterior. Selecione novamente a persistência Drive se a utilizar. Um túnel público, quando habilitado, precisa ser iniciado novamente e pode gerar outra URL.

O redesign CHG-03 usa cabeçalho azul Banestes, três painéis e fluxo vertical. CSS, JavaScript, SVG, imagens autorizadas e a fonte Nunito ficam embutidos no HTML; o navegador não precisa baixar fontes ou assets adicionais para renderizar a interface.

O CHG-12 mantém a ordem **Simulador → Fluxo em tempo real → Raio-X da API** e mostra somente chamadas HTTP reais da interação: quem chamou quem, método/endpoint, status e duração. Não há cards de navegação local, auditoria, Medallion ou nós de regra; os detalhes continuam no JSON/documentação. Cada tentativa possui identidade e pai, inclusive chamadas repetidas. A revelação de 120ms é apenas visual, com suporte a movimento reduzido. Ferramentas e inspeções preservam o Fluxo.

O CHG-10 restaurou a legibilidade após o redimensionamento anterior. O CHG-18 preserva essas fontes e adapta apenas alturas/espaços: em áreas úteis a partir de 1366×740px, os três painéis cabem sem rolagem da página. O smartphone mantém 300px de largura e adapta sua altura entre 480px e 624px. Em larguras de 851–1365px, o Raio-X passa à linha seguinte; até 850px, as três colunas ficam empilhadas. Telas menores permitem rolagem vertical para preservar acesso. JSON e Fluxo extensos mantêm rolagem interna, com ampliação e histórico em popup. Ferramentas e inspeções preservam a interação atual do simulador. A alteração é local; atualize a página para carregar o CSS novo.

O CHG-19 mostra Request e Response independentemente, somente quando a chamada selecionada tiver o respectivo corpo capturado. Na abertura e após reset concluído, ambos ficam ocultos; GET sem corpo exibe apenas Response quando houver retorno. JSON vazio explicitamente transmitido continua em uma linha e pode ser ampliado integralmente. O Fluxo segue a referência aprovada com cards alinhados, origem → destino, badge azul do método, endpoint e badges separados de status HTTP e tempo. As fontes, a cadência de 120ms, o histórico sem replay e as chamadas reais permanecem preservados. Alteração local em HTML/CSS/JS; recarregue a página com Ctrl+F5.

O CHG-20 simplifica os títulos: chamadas iniciadas pelo Banestes mostram somente o destino, como Consentimentos; chamadas entre serviços mantêm Entrada → Consentimentos. A contratação no segundo aplicativo explicita App Sicoob → Fontes Externas · Simuladas. A identificação vem do evento capturado e permanece estável após trocar de tela.

O CHG-21 remove funções ilustrativas: Transferir/Pagar/Recarga, favoritos, Conta Global e categorias sem jornada no menu, além de BToken/Menu de acesso do login. O sino e a tela Notificações também saem da interface. Permanecem Pix, saldo, dívidas, preferências, empréstimos, Sicoob e disparadores de ofertas com mensagem de resultado. Menu circular e Pix compartilham uma faixa sem cobrir o Painel de Dívidas; fontes preservadas. APIs e dados de ofertas/notificações continuam disponíveis tecnicamente.

O CHG-11 alinha as camadas de empréstimos e distingue avaliação HTTP de aprovação financeira: simular responde 200 com resultado explícito mesmo quando NEGADO; efetivação recusada por risco/capacidade responde 422. Consentimentos e ofertas mantêm seus contratos específicos. Nove achados corrigidos e 123 testes distintos aprovados no consolidado final; [detalhes e limites](validation/chg11.md). Alterações locais ainda não publicadas no GitHub/Colab.

O CHG-12 está implementado e validado localmente:143 testes distintos aprovados, incluindo20 BDD novos, execução integral e29 rechecagens finais. O ensaio de30 simulações mediu p95 de389,1ms no navegador, sem erros JS. [Evidências e limites](validation/chg12.md). Mudanças ainda não publicadas no GitHub/Colab. [CHG-13](sdd/changes/CHG-13-fluxogramas-cenarios-pdf-paisagem.md) propõe a próxima opção de Ferramentas com cenários/PDF paisagem e aguarda aprovação antes de código.

## Pix com instrumentos separados — CHG-22/23

Alterações aprovadas, implementadas e validadas localmente: **229 testes distintos aprovados no consolidado integral/rechecagem**, sem pendências de falha/erro/pulo; [evidências e limites](validation/chg23.md). CNPJ sintético preenchido no Pix, destinatário confirmado e motivos separados para opções ausentes. **Cartão de crédito — à vista ou parcelado** usa limite/operação/fatura próprios; **Empréstimo para pagar o Pix** cria contrato de Crédito pessoal. O cartão depende do opt-in Pix eficaz, fontes e capacidade; empréstimo também exige autorização da modalidade. Valor R$50 não oferece empréstimo abaixo do mínimo R$100, mas permite avaliação do cartão.

Se faltar autorização das fontes, **Autorizar consulta para avaliação** permite autorizar/recusar sem sair da consulta. Resultado202 não significa Pix concluído: **Verificar conclusão** recupera a mesma operação e mantém reservas enquanto houver incerteza. O estado financeiro é persistido no SQLite, sem depender da memória do servidor.

[Guia de teste, contratos e recuperação](docs/pix-instrumentos.md). O cenário **Pix com cartão ou empréstimo**, em Ferramentas, inclui ambos os ramos e PDF A3 paisagem. As migrações atualizam SQLite existente sem reset; fontes/CSS/recursos inline e notebook permanecem. Reinicie o servidor e use Ctrl+F5 para carregar a versão local; publicação no GitHub/Colab não faz parte desta rodada.

## Execução local

Requer Python 3.11 ou superior, Git e rede para instalar dependências:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools/fetch_vendor.py
.venv\Scripts\python -m uvicorn app.main:create_app --factory --port 8000
```

Acesse http://localhost:8000 e http://localhost:8000/docs. No Linux/Colab, use os executáveis equivalentes em `.venv/bin/`. A aplicação usa `runtime/simulador.db` por padrão; `BANESTES_DB_PATH` e `BANESTES_BACKUP_PATH` configuram banco local e backup persistente.

O CHG-17 atualiza FastAPI para 0.168.5, Starlette para 1.11.2 e o cliente interno para HTTPX2 2.18.2. As versões transitivas estão fixadas em `constraints.txt`, utilizado pelos requisitos. **174 testes aprovados na regressão integral**, com os 11 BDD novos também aprovados após atualizar a `.venv` local. Consulte o [guia de atualização e da skill](docs/atualizacao-fastapi.md) e as [evidências e limites](validation/chg17.md). A factory, a porta única, SQLite e o comando local permanecem disponíveis.

Para desenvolver com o ambiente já instalado no Windows:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
```

A organização está descrita em [app/README.md](app/README.md): módulos por serviço em `app/modules/`, cada um com contratos, coordenação, clientes HTTP e repository proprietário; infraestrutura em `app/infrastructure/`. Não há Core transversal. Um FastAPI, um SQLite e uma porta atendem tanto a interface quanto as dependências TCP reais em loopback. Fontes bancárias continuam simuladas.

O padrão interno é `http://127.0.0.1:8000`. Para outra porta no Windows, configure `$env:BANESTES_INTERNAL_BASE_URL='http://127.0.0.1:8001'` e inicie o Uvicorn com `--port 8001`. Use um worker. O proxy Colab/túnel só transporta o acesso do navegador; não é o destino das chamadas entre serviços.

Após esta reorganização de módulos, encerre uma vez o servidor antigo com Ctrl+C e inicie com o comando acima; depois atualize a página. Alterações em Python usam reload; HTML/CSS/JS são relidos ao abrir/atualizar a página. Abrir ou recarregar o login não gera evidência regulatória; consultas técnicas de contas/regras também não. Os controles do Raio-X aguardam uma ação do apresentador.

## Roteiro de apresentação

A coluna **Fluxo em tempo real** permanece visível e acompanha a interação atual do smartphone Banestes/Sicoob, botões Android e disparadores de ofertas. Navegação e escolhas de formulário sem HTTP deixam o Fluxo neutro e sem cards; ações de API exibem as chamadas realmente iniciadas pelo transporte. Ferramentas, JSON, documentação e histórico não substituem essa interação; selecionar uma chamada passada mostra seu snapshot apenas no Raio-X, sem reexecutar a operação. Resetar Demo pede confirmação e, quando confirmado, deixa o Fluxo em espera pela primeira interação da nova sessão.

1. Login: Trocar → Mariana → Entrar. No aviso inicial, selecione Continuar e salve as preferências escolhidas, incluindo Crédito pessoal e crédito no Pix para mostrar esse ramo. Ver depois permite acessar a Home; iniciar crédito com as escolhas ainda pendentes reapresenta o aviso.
2. Painel de Dívidas: autorize OF/SCR simulados. Observe as APIs de fontes no Fluxo e Bronze → Silver → Gold no JSON, com dois contratos únicos, parcela R$600 e comprometimento 10%.
3. Dispare uma oferta permitida e uma modalidade recusada. Compare notificação, HTTP 200/403 e árvore.
4. Início → Crédito pessoal: simule R$1.000/12 meses, aceite as condições e contrate; consulte parcelas.
5. Multitarefa → Sicoob: contrate R$24.000/12 meses a 0% fictício. Volte ao Banestes; a nova dívida aparece uma vez e bloqueia dinheiro novo. Uma simulação anterior também é reavaliada ao contratar.
6. Troque para Carlos e mostre a avaliação HTTP 200 com resultado NEGADO por vulnerabilidade. Não há contratação; recusas financeiras de efetivação usam 422. Pedro recebe alerta de adequação em Crédito pessoal; R$100.000/12 meses demonstra recusa prospectiva e parcela máxima segura R$2.480.
7. Mostre destinatário antes do pagamento Pix, saldo sempre listado e crédito somente com autorização/avaliação. Ferramentas abre auditoria, regras, catálogo, docs e reset preservando histórico.

## Testes

```powershell
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python -m pytest -q
```

Os testes de domínio também podem executar sem dependências externas:

```powershell
python -m unittest tests.test_domain -v
```

O relatório em [validation/README.md](validation/README.md) distingue verificações executadas, testes preparados e validações que dependem do ambiente. Não considerar testes pulados como aprovação de critérios. CI em `.github/workflows/acceptance.yml` instala dependências e executa a suíte após push.

## Limites e governança

Não acessa APIs bancárias reais nem movimenta dinheiro. Limiares 30%/35%/R$600/30 dias são política demonstrativa parametrizada, não um teto legal universal. Carência Pix de referência 24h é abreviada para 0h no modo DEMONSTRACAO, explicitamente sinalizado; modo REFERENCIA preserva 24h.

Auditoria SQLite é append-only por triggers, com SHA-256 e retenção lógica de cinco anos. A persistência física depende de backup/infraestrutura: Colab efêmero não equivale a armazenamento WORM. Renegociação/portabilidade são orientações, sem contratação implementada. Taxas e cronogramas são fictícios, sem IOF/seguros/tarifas ou CET regulatório completo.

Os artefatos aprovados estão em [sdd/](sdd/README.md). As seis evidências EV-01…EV-06 permanecem pendentes; nenhum “De acordo” foi inventado. `material-apoio/`, `AGENTS.md`, bancos gerados e artefatos de teste ficam fora do Git.

## Fluxogramas por cenário

Com o servidor local aberto, acesse **Ferramentas → Fluxogramas por cenário**.
Escolha uma jornada para a prévia, marque os cenários que deseja incluir e use
**Baixar PDF paisagem**. As páginas são A3, vetoriais, com fonte incorporada
e texto mínimo11pt. “Selecionar todos” inclui as13 histórias e um sumário.
Use zoom/Ajustar, paginação e setas do teclado na área de prévia para explorar.

Os resultados são projeções educativas com premissas fictícias controladas pelo
servidor. Consultar/exportar não realiza empréstimo/Pix, não altera preferências,
notificações ou evidências e preserva o Fluxo em tempo real da interação atual.
Documentação não possui tabelas: consulta o inventário de contratos e a avaliação
didática do Motor por HTTP; o Motor reutiliza o cálculo financeiro existente.
Comprovantes educacionais são recusados pelas operações financeiras.

A dependência adicional é `reportlab==4.4.10`, instalada com o requirements.txt
existente. O Colab mantém a instalação na primeira célula e todos os recursos
inline. Alterações locais só estarão no clone do Colab após publicação autorizada.
Validação e limites: `validation/chg13.md`. Sem nova aprovação regulatória ou das áreas.
