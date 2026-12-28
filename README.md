# Banestes • Núcleo bancário simples

Base do **Simulador Banestes**, conforme os CHG-30 a CHG-49 aprovados: schema SQLite extensível (22 tabelas, incluindo fontes Open Finance/SCR, pipeline Medallion Bronze/Silver/Gold e trilhas *append-only* de 5 anos), dados fictícios e 35 operações REST (incluindo Painel de Dívidas completo Res. 601, modalidade #1 Saque FGTS com bloqueio na Caixa e contratação atômica, preferências de ofertas Res. 602/603, Pix com cartão condicional, Caixa FGTS e Receita Federal IRPF). O aplicativo mantém o smartphone, o Fluxo HTTP causal e o Raio-X da API.

## Executar localmente

Requer Python 3.11 ou superior. No Windows:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

Abra [o simulador](http://127.0.0.1:8000/) ou [OpenAPI](http://127.0.0.1:8000/docs). O cliente de dependências usa HTTP/TCP real na mesma porta. Para outra porta, configure `BANESTES_INTERNAL_BASE_URL` com o endereço loopback correspondente antes de iniciar.

O banco novo fica em `runtime/simulador.db`. Um banco legado encontrado em outro caminho é recusado sem apagá-lo ou migrá-lo. A reconstrução local explicitamente aprovada do CHG-30 usa `tools/rebuild_local_database.py`, somente com o servidor parado, restrita a esse arquivo e seus sidecars. Não rode esse comando para atualizar uma base simples que deseja conservar.

## Primeira entrega

Em **Trocar**, selecione o perfil e toque em **Entrar → Empréstimos**.

| Perfil | Saldo inicial | Situação |
| --- | --- | --- |
| Carlos Devedor | R$ 1.000,00 em conta corrente e R$ 500,00 em poupança | Uma parcela de R$ 100,00 em atraso e duas futuras. |
| Mariana Boa Pagadora | R$ 2.000,00 em conta corrente | Empréstimo de R$ 300,00 quitado com três pagamentos em dia. |
| Pedro Poupador | R$ 50.000,00 em poupança | Nenhum empréstimo. |

Em bancos anteriores, **Opções → Resetar Demo** ativa os novos perfis e substitui as movimentações fictícias. Só confirme se puder descartar o extrato atual. A abertura preserva bancos compatíveis. [Critérios dos perfis](sdd/changes/CHG-31-perfis-demonstrativos.md).

- Pix com saldo atualiza o livro-razão atomicamente, em centavos, confirmando o destinatário antes da transferência. Depósito e saque foram removidos do app e da API ([CHG-32](sdd/changes/CHG-32-remover-saque-e-deposito.md)).
- Cartões mostram limites; empréstimos mostram contratos cadastrados e parcelas. Não há nova contratação nesta fase.
- Entrada chama cadastro e contas por HTTP. Pix reconsulta a chave por HTTP antes da transação. Ações locais e SQL não viram endpoints no Fluxo.
- Opções oferece histórico, OpenAPI e Resetar Demo. Reset substitui os dados sintéticos atuais pelo seed inicial.

Sem regras BCB, ofertas, consentimentos, SCR/Open Finance, Sicoob, Data Lake, motor ou sagas antecipadas. Essas funções serão adicionadas individualmente após novos pedidos/aceites. A seleção de cliente é contexto demonstrativo, não autenticação bancária.

## Google Colab

[Abrir o simulador no Google Colab](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb). Se uma versão anterior estiver aberta, reabra o link e reinicie a sessão antes de executar.

Selecione **Ambiente de execução → Executar tudo** e abra o link da célula 4. Mantenha a sessão conectada enquanto usar o simulador. A primeira célula mostra o commit baixado da branch `main`. A execução padrão dispensa Drive e túnel público.

São quatro células principais: preparar, configurar banco, iniciar/verificar servidor e abrir app. Use um runtime reiniciado ao trocar de versão. O banco Colab usa `/content/simulador.db`; Drive opcional usa `MyDrive/SimuladorBanestes/simulador.db`. Somente backups compatíveis são restaurados. Bancos e backups incompatíveis não são apagados nem importados automaticamente.

## Testes e print local

```powershell
.venv/Scripts/python -m pip install -r requirements-test.txt
.venv/Scripts/python -m playwright install chromium
.venv/Scripts/python -m pytest -q
.venv/Scripts/python tools/capture_basic_demo.py
```

O último comando lê o servidor local e salva login/Home em `artifacts/chg30/`. Com `--test-server`, usa um servidor e banco temporários, sem alterar a demo. A suíte também usa apenas bancos temporários e testa HTTP real.

Dados pessoais reais, `AGENTS.md`, `material-apoio/`, bancos e prints gerados ficam fora do Git. [Escopo aprovado](sdd/changes/CHG-30-nucleo-bancario-simples.md), [contratos](sdd/04-contracts.md) e [validação](validation/chg30.md).
