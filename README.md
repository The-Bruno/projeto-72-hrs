# Simulador Banestes • Raio-X da API

Protótipo com dados 100% fictícios para apresentação das jornadas relacionadas às Resoluções BCB 601, 602 e 603.

[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb)

Abra o notebook e selecione **Ambiente de execução → Executar tudo**. As quatro células principais obtêm o repositório, instalam dependências, inicializam SQLite, sobem FastAPI e abrem a janela. É necessário autorizar a execução do notebook no Google. Persistência no Drive é opcional e exige autorização Google quando habilitada.

Para carregar uma atualização em um notebook já aberto: reinicie a sessão de execução do Colab e execute novamente as quatro células principais, na ordem. A primeira célula atualiza `main` com `git pull --ff-only` e imprime o commit obtido; a quarta abre a página. Reiniciar evita conservar módulos Python e servidor de uma versão anterior. Selecione novamente a persistência Drive se a utilizar. Um túnel público, quando habilitado, precisa ser iniciado novamente e pode gerar outra URL.

O redesign CHG-03 usa cabeçalho azul Banestes, três painéis e fluxo vertical. CSS, JavaScript, SVG, imagens autorizadas e a fonte Nunito ficam embutidos no HTML; o navegador não precisa baixar fontes ou assets adicionais para renderizar a interface.

O CHG-04 organiza a página como **Simulador → Fluxo em tempo real → Raio-X da API**. O fluxo mostra apenas etapas participantes da interação atual e revela os cards em cadeia, com intervalo visual de 120ms. A nova ação cancela a sequência anterior; uso de cache não inventa execução do pipeline e nós não avaliados não geram cards. A animação não atrasa operações e é desativada quando o navegador indica preferência por movimento reduzido.

## Execução local

Requer Python 3.10 ou superior, Git e rede para instalar dependências:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools/fetch_vendor.py
.venv\Scripts\python -m uvicorn app.main:create_app --factory --port 8000
```

Acesse http://localhost:8000 e http://localhost:8000/docs. No Linux/Colab, use os executáveis equivalentes em `.venv/bin/`. A aplicação usa `runtime/simulador.db` por padrão; `BANESTES_DB_PATH` e `BANESTES_BACKUP_PATH` configuram banco local e backup persistente.

## Roteiro de apresentação

A coluna **Fluxo em tempo real** acompanha a interação atual desde o login. Navegação e escolhas de formulário mostram somente App → Ação local → Interface atualizada; ações de API exibem etapas efetivamente observadas no trace/resultado. Se ocultar a coluna, a próxima interação a reabre. Selecionar o histórico permite visualizar o contexto daquela chamada, identificado como histórico.

1. Login: Trocar → Mariana → Entrar. Salve as preferências escolhidas, incluindo Crédito pessoal e crédito no Pix para mostrar esse ramo.
2. Painel de Dívidas: autorize OF/SCR simulados. Observe Bronze → Silver → Gold, dois contratos únicos, parcela R$600 e comprometimento 10%.
3. Dispare uma oferta permitida e uma modalidade recusada. Compare notificação, HTTP 200/403 e árvore.
4. Menu → Empréstimos → Crédito pessoal: simule R$1.000/12 meses, aceite as condições e contrate; consulte parcelas.
5. Multitarefa → Sicoob: contrate R$24.000/12 meses a 0% fictício. Volte ao Banestes; a nova dívida aparece uma vez e bloqueia dinheiro novo. Uma simulação anterior também é reavaliada ao contratar.
6. Troque para Carlos e mostre o bloqueio por vulnerabilidade. Pedro recebe alerta de adequação em Crédito pessoal; R$100.000/12 meses demonstra recusa prospectiva e parcela máxima segura R$2.480.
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
