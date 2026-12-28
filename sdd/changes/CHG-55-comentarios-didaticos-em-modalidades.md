# CHG-55 — Comentários didáticos em `app/modalidades/` para orientar os 3 devs

**Aprovado explicitamente pelo usuário antes da codificação e publicação (`AGENTS.md` §1.4). Implementado, validado (48 testes) e publicado em `origin/main`.**

## 1. Objetivo e escopo

Adicionar comentários didáticos em português, claros e objetivos, nos arquivos de **`app/modalidades/`** (especialmente na referência real `app/modalidades/saque_fgts.py` e nos 6 arquivos-esqueleto + `__init__.py`), explicando passo a passo:

1. **`app/modalidades/saque_fgts.py`:**
   - Conversão segura de dinheiro em centavos (`cents`/`reais`) e juros em `Decimal` (sem `float`);
   - Validação de elegibilidade e teto contra saldo FGTS na Caixa;
   - Geração do cronograma de parcelas;
   - Chamada obrigatória ao **Painel de Dívidas** (`POST /api/v1/capacidades/painel-dividas/{id}/simular` — Res. BCB nº 601, Art. 5º);
   - Transação atômica no SQLite (`emprestimos` → `parcelas_emprestimo` → `contas` → `transacoes`/`ledger`);
   - Registro das rotas `/simular` (`200`) e `/contratar` (`201`) no `APIRouter` usando `client_fn`, `response` e `changed_fn`.
2. **`app/modalidades/__init__.py` e os 6 módulos dos 3 devs:**
   - Comentários curtos dentro de `build_router(...)` indicando exatamente onde colocar os modelos Pydantic, a rota `/simular` e a rota `/contratar` (e qual `consumidor` enviar ao Painel de Dívidas).

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Comentários explicativos em `app/modalidades/*.py` sem alterar nenhuma regra de negócio, SQL, contrato ou retorno JSON. | Alteração de comportamento, banco (22 tabelas), OpenAPI (35 caminhos / 37 operações) ou Constituição (`sdd/01-constitution.md`). |

## 2. Requisitos

- **RF-150** · Documentar com comentários em português cada etapa do fluxo em `app/modalidades/saque_fgts.py`, `app/modalidades/__init__.py` e nos 6 módulos de modalidades pendentes, mantendo o código 100% equivalente em comportamento.
- **RNF-63** · Preservar integralmente os 48 testes automatizados, 22 tabelas SQLite, 35 caminhos / 37 operações OpenAPI 3.0.3 e zero arquivos privados no Git.

## 3. Critérios de aceite (BDD)

1. **CA150-01 — Comentários didáticos sem regressão funcional.** Dado o código comentado em `app/modalidades/`; Quando executar toda a suíte `pytest -v`; Então todos os 48 testes passam sem alteração de comportamento e `saque_fgts.py` explica claramente validação monetária, Painel de Dívidas, transação atômica e registro de rotas.

## 4. Tarefas ordenadas

- [x] **T-390** — Especificar `CHG-55` (comentários didáticos em `app/modalidades/`) e sincronizar os documentos-base SDD.
- [x] **T-391** — Obter aprovação explícita do usuário para `CHG-55` e publicação em `origin/main`.
- [x] **T-392** — Adicionar comentários didáticos em `app/modalidades/*.py`, rodar `pytest -v` (48 aprovados), registrar `validation/chg55.md`, commitar e publicar `origin/main`.
