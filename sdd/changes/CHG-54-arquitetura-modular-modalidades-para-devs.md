# CHG-54 — Arquitetura modular `app/modalidades/` (Saque FGTS extraído, molde e guia para 3 devs)

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (48 testes) e publicado em `origin/main`.**

## 1. Objetivo e escopo

Desacoplar as modalidades de crédito do monólito `app/operations.py`/`app/main.py` em uma pasta dedicada **`app/modalidades/`**, permitindo que **3 desenvolvedores trabalhem em paralelo em branches separadas no GitHub sem conflito de merge**, mantendo **100% de compatibilidade** com os 35 caminhos / 37 operações OpenAPI 3.0.3, 22 tabelas SQLite, Fluxo em tempo real, Raio-X da API e Google Colab:

1. **Extração de referência real (`app/modalidades/saque_fgts.py`):**
   - Extrair o módulo completo da Modalidade #1 (**Saque FGTS**: `router` FastAPI com `POST /api/v1/clientes/{id_cliente}/saque-fgts/simular` e `/contratar`, regras de cálculo, integração HTTP com Caixa + Painel de Dívidas e gravação atômica em `emprestimos` / `parcelas_emprestimo` / `transacoes`) como exemplo real pronto para os devs copiarem o padrão.
2. **Registro central plug-and-play (`app/modalidades/__init__.py`):**
   - Função `register_modalidades(app, client_fn, changed_fn)` chamada em `app/main.py`, registrando automaticamente `saque_fgts.router` e os 6 routers dedicados das modalidades pendentes — os devs **não precisam editar `app/main.py` nem `app/operations.py`**.
3. **Molde comentado + 6 arquivos isolados por dev:**
   - `app/modalidades/_template.py`: molde didático comentado mostrando contrato JSON padrão (`/simular` e `/contratar`), validação Pydantic, uso obrigatório do Painel de Dívidas (`POST /api/v1/capacidades/painel-dividas/{id}/simular`) e persistência atômica.
   - **Dev 1:** `app/modalidades/antecipacao_credito.py`, `app/modalidades/emprestimo_clt.py`
   - **Dev 2:** `app/modalidades/consignado.py`, `app/modalidades/credito_pessoal.py`
   - **Dev 3:** `app/modalidades/financiamento_veiculos.py`, `app/modalidades/credito_imobiliario.py`
   - Os 6 arquivos iniciam com `router = APIRouter(tags=['Empréstimos'])` e comentários de contrato (sem rotas ativas ainda), preservando integralmente o inventário OpenAPI (**35 caminhos / 37 operações**) e todos os 47 testes atuais.
4. **Guia prático de 1 página (`docs/guia-devs-modalidades.md`):**
   - Passo a passo para os 3 devs: `git clone`, criação de branch, divisão de arquivos, contrato JSON padrão, execução do `pytest` e abertura de Pull Request.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Pasta `app/modalidades/` (`__init__.py`, `saque_fgts.py`, `_template.py` e 6 arquivos-base isolados já registrados em `app/main.py`). | Implementação das regras de negócio das 6 modalidades pendentes (trabalho dos 3 devs em suas branches). |
| Guia prático `docs/guia-devs-modalidades.md` pronto para enviar à equipe na reunião das 9h. | Alterações no banco SQLite (22 tabelas), no OpenAPI (35 caminhos / 37 operações), no frontend ou na Constituição (`sdd/01-constitution.md`). |
| Teste estrutural validando o registro modular e a preservação integral do Saque FGTS e dos 47 testes existentes. | Disparo de ofertas ativas da Res. 602. |

## 2. Requisitos

- **RF-148** · Extrair as rotas e regras de negócio do **Saque FGTS** para `app/modalidades/saque_fgts.py` via `APIRouter`, registrando-o por `app/modalidades/__init__.py` em `app/main.py` sem alterar comportamento, URLs, envelope JSON, trace HTTP ou respostas de erro.
- **RF-149** · Disponibilizar `app/modalidades/_template.py`, os 6 módulos isolados já plugados no registro de routers (`antecipacao_credito.py`, `emprestimo_clt.py`, `consignado.py`, `credito_pessoal.py`, `financiamento_veiculos.py`, `credito_imobiliario.py`) e o guia `docs/guia-devs-modalidades.md`.
- **RNF-62** · Preservar integralmente as 22 tabelas SQLite, os 35 caminhos / 37 operações OpenAPI 3.0.3, o payload leve (`< 1 MB` / `< 450 KB` gzip), zero arquivos privados no Git e a Constituição intacta.

## 3. Critérios de aceite (BDD)

1. **CA148-01 — Saque FGTS modular preserva 100% do comportamento e do OpenAPI.** Dado o `saque_fgts.py` extraído em `app/modalidades/`; Quando executar toda a suíte BDD e Playwright (`test_ca136_ca137`, `test_ca138` e demais testes); Então o OpenAPI permanece com exatamente 35 caminhos / 37 operações, todas as simulações, bloqueios na Caixa, contratações e parcelas do Saque FGTS funcionam identicamente.
2. **CA149-01 — Módulos isolados, molde e guia prontos para os 3 devs.** Quando inspecionar `app/modalidades/` e `docs/guia-devs-modalidades.md`; Então existem `__init__.py`, `saque_fgts.py`, `_template.py` e os 6 módulos das modalidades pendentes com `router` importável sem erros, além do guia prático com divisão dos devs, contrato JSON e comandos de teste/PR.

## 4. Tarefas ordenadas

- [x] **T-386** — Especificar `CHG-54` (arquitetura modular `app/modalidades/` + guia para 3 devs) e sincronizar os documentos-base SDD.
- [x] **T-387** — Obter aprovação explícita do usuário para `CHG-54` e autorização para publicar em `origin/main`.
- [x] **T-388** — Criar `app/modalidades/` (`__init__.py`, `saque_fgts.py`, `_template.py` e 6 módulos isolados), conectar em `app/main.py`, suportar `APIRouter` em `app/http.py` e escrever `docs/guia-devs-modalidades.md`.
- [x] **T-389** — Adicionar teste estrutural para `CA148-01`/`CA149-01`, rodar suíte completa `pytest` (48 aprovados), registrar `validation/chg54.md`, commitar, publicar `origin/main` e reiniciar servidor local.
