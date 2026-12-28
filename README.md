# Banestes • Núcleo bancário simples

Base do **Simulador Banestes** para o desafio das Resoluções BCB 601, 602 e 603. Dados 100% fictícios, FastAPI e SQLite em uma porta, com o app no smartphone, o fluxo das chamadas HTTP e o Raio-X da API.

O que mudou nesta versão e por quê: [MUDANCAS.md](MUDANCAS.md). Formato combinado entre os squads: [docs/contratos-dos-squads.md](docs/contratos-dos-squads.md). Contexto para assistentes de IA: [ia/README.md](ia/README.md).

## Onde cada squad mexe

| Pasta | Dono | O que tem |
| --- | --- | --- |
| `app/squads/s1_consentimento/` | Squad 1 | Preferências de ofertas e autorizações externas |
| `app/squads/s2_perfil/` | Squad 2 | Vulnerabilidade, perfil e elegibilidade |
| `app/squads/s3_painel/` | Squad 3 | Painel de Dívidas, evolução e simulador |
| `app/squads/s4_ofertas/` | Squad 4 | Decisão de oferta |
| `app/squads/s5_contratos/` | Squad 5 | Pix, contratos, parcelas e FGTS |
| `app/modalidades/` | Squads 1, 2 e 3 | Uma modalidade por arquivo ([guia](docs/guia-devs-modalidades.md)) |
| `app/nucleo/`, `app/schema.sql`, `app/database.py` | Tech Lead | Relógio, cálculos, contratação, banco e clientes de teste |

Rota nova entra no `rotas.py` da pasta do squad. Não é preciso editar `app/main.py`.

## Testar no Colab

[Abrir o notebook dos squads](https://colab.research.google.com/github/The-Bruno/projeto-72-hrs/blob/main/colab/squads.ipynb): escolha a branch na célula 1 e rode as quatro células.

## Como trabalhar nas branches

| Branch | Quem usa |
| --- | --- |
| `main` | Versão que funciona. Só recebe código por pull request |
| `squad-1-consentimento` | Squad 1 |
| `squad-2-perfil` | Squad 2 |
| `squad-3-painel` | Squad 3 |
| `squad-4-ofertas` | Squad 4 |
| `squad-5-contratos` | Squad 5 |

```bash
git clone https://github.com/The-Bruno/projeto-72-hrs.git
cd projeto-72-hrs
git switch squad-2-perfil      # a branch do seu squad
# ... faça as mudanças e rode: python -m pytest -q
git add -A
git commit -m "feat(perfil): classifica cliente vulnerável"
git push
```

Terminou uma demanda? Abra um pull request da sua branch para a `main`. Para receber o que os outros já entregaram, rode `git pull origin main` na sua branch.

## Acompanhar o que falta

`pytest tests/aceite -rs` mostra, por squad, o que já está pronto e o que ainda é resposta de exemplo.

## Executar localmente

Requer Python 3.11 ou superior. No Windows:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

Para carregar também os 12 clientes de teste, defina `BANESTES_CENARIOS=1` antes de iniciar.

Abra [o simulador](http://127.0.0.1:8000/) ou [OpenAPI](http://127.0.0.1:8000/docs). O cliente de dependências usa HTTP/TCP real na mesma porta. Para outra porta, configure `BANESTES_INTERNAL_BASE_URL` com o endereço loopback correspondente antes de iniciar.

O banco novo fica em `runtime/simulador.db`. Um banco de versão anterior deste simulador é atualizado ao abrir, com cópia do original ao lado (`*.antes-da-atualizacao-*.db`); depois disso, use **Opções → Resetar Demo**, porque as datas antigas não combinam com o relógio simulado. Um banco de outro sistema é recusado sem ser alterado. A reconstrução local explicitamente aprovada do CHG-30 usa `tools/rebuild_local_database.py`, somente com o servidor parado, restrita a esse arquivo e seus sidecars. Não rode esse comando para atualizar uma base simples que deseja conservar.

## Primeira entrega

Em **Trocar**, selecione o perfil e toque em **Entrar → Empréstimos**.

| Perfil | Saldo inicial | Situação |
| --- | --- | --- |
| Carlos Devedor | R$ 1.000,00 em conta corrente e R$ 500,00 em poupança | Uma parcela de R$ 100,00 em atraso e duas futuras. |
| Mariana Boa Pagadora | R$ 2.000,00 em conta corrente | Empréstimo de R$ 300,00 quitado com três pagamentos em dia. |
| Pedro Poupador | R$ 50.000,00 em poupança | Nenhum empréstimo. |

Em bancos anteriores, **Opções → Resetar Demo** ativa os novos perfis e substitui as movimentações fictícias. Só confirme se puder descartar o extrato atual. A abertura preserva bancos compatíveis. [Critérios dos perfis](sdd/changes/CHG-31-perfis-demonstrativos.md).

- Pix com saldo atualiza o livro-razão atomicamente, em centavos, confirmando o destinatário antes da transferência. Depósito e saque foram removidos do app e da API ([CHG-32](sdd/changes/CHG-32-remover-saque-e-deposito.md)).
- Cartões mostram limites; empréstimos mostram contratos e parcelas. O Saque FGTS já simula e contrata; as demais modalidades estão com os squads.
- Entrada chama cadastro e contas por HTTP. Pix reconsulta a chave por HTTP antes da transação. Ações locais e SQL não viram endpoints no Fluxo.
- Opções oferece histórico, OpenAPI e Resetar Demo. Reset substitui os dados sintéticos atuais pelo seed inicial.

A seleção de cliente é contexto demonstrativo, não autenticação bancária.

## Google Colab

[Abrir o simulador no Google Colab](https://colab.research.google.com/github/The-Bruno/projeto-72-hrs/blob/main/colab/simulador_banestes.ipynb). Se uma versão anterior estiver aberta, reabra o link e reinicie a sessão antes de executar.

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
