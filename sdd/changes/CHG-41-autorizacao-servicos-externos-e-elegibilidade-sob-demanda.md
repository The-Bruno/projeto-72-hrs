# CHG-41 — Autorização explícita para serviços externos e elegibilidade sob demanda por modalidade

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4), incluindo trilha *append-only* completa de auditoria. Implementado e validado localmente em branch isolada (`feat/chg32-remover-saque-deposito`), sem publicação remota.**

## 1. Objetivo e escopo

Implementar o controle de **autorização explícita (consentimento com data/hora e revogação)** para acesso a serviços externos (**Caixa · FGTS** e **Receita Federal · IRPF**, já preparando o modelo para futuros serviços externos) e tornar **sob demanda** tanto a consulta de dados externos quanto a verificação de elegibilidade de cada modalidade de crédito:

1. **Consentimento gravado com data/hora e revogável:** na primeira vez que o cliente acessar uma função que consulta um serviço externo, abrir uma janela de autorização no smartphone; ao aceitar, gravar na tabela `autorizacoes_servicos_externos` com timestamp UTC; oferecer **Menu → Autorizações externas** para visualizar data/hora e revogar, exigindo nova autorização em acessos futuros.
2. **Dados externos somente no contexto necessário:** remover saldo FGTS e restituição de IR de **Menu → Meu perfil** (e de `GET /api/v1/clientes/{id_cliente}`). Saldo FGTS aparece somente em **Empréstimos → Saque FGTS**; Restituição IR aparece somente em **Empréstimos → Antecipação de Crédito**.
3. **Empréstimos enxuto e sob demanda:** clicar em **Empréstimos** consulta apenas o catálogo simples (`GET /api/v1/modalidades-emprestimo`), exibindo todas as 7 modalidades habilitadas na lista estilo Menu; ao clicar em uma modalidade específica, o app chama o endpoint de elegibilidade daquela modalidade (`GET /api/v1/clientes/{id_cliente}/modalidades-emprestimo/{codigo}/elegibilidade`), disparando **somente** os endpoints necessários para ela.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| Tabela `autorizacoes_servicos_externos` (`CREATE TABLE IF NOT EXISTS`) com histórico de autorizações/revogações (`autorizado_em`, `revogado_em`) e índice único para autorização ativa. | Endpoints de Open Finance e SCR (apenas os códigos `OPEN_FINANCE` e `SCR` ficam previstos no `CHECK` da tabela de autorizações). |
| Rotas de consentimento: `GET /api/v1/clientes/{id}/autorizacoes-externas`, `POST /api/v1/clientes/{id}/autorizacoes-externas` e `POST /api/v1/clientes/{id}/autorizacoes-externas/{servico}/revogar`. | Simulação de parcelas/juros ou contratação efetiva de empréstimos (continuam para etapas individuais por modalidade). |
| Validação real no backend: `/fgts` exige `CAIXA_FGTS` ativa e `/restituicao-ir` exige `RECEITA_IRPF` ativa (caso contrário retorna `HTTP 403` `AUTORIZACAO_EXTERNA_NECESSARIA` sem chamar `/external/*`). | Alterações na Constituição (`sdd/01-constitution.md`). |
| Substituição de `/clientes/{id}/modalidades-emprestimo` por `GET /api/v1/modalidades-emprestimo` (catálogo leve) + `GET /api/v1/clientes/{id}/modalidades-emprestimo/{codigo}/elegibilidade` (sob demanda). | Pré-carregamento de FGTS/IR em **Meu perfil** ou ao abrir **Empréstimos**. |
| Modal de autorização no smartphone, tela de resultado da modalidade clicada (exibindo saldo FGTS no Saque FGTS e restituição IR + 13º na Antecipação) e tela **Menu → Autorizações externas** com revogação. | Chamadas reais à Caixa ou Receita Federal. |

## 2. Modelo de dados (`app/schema.sql`)

```sql
CREATE TABLE IF NOT EXISTS autorizacoes_servicos_externos (
  id_autorizacao INTEGER PRIMARY KEY CHECK (id_autorizacao > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  servico_externo TEXT NOT NULL CHECK (servico_externo IN ('CAIXA_FGTS','RECEITA_IRPF','OPEN_FINANCE','SCR')),
  acao TEXT NOT NULL CHECK (acao IN ('CONCEDIDA','REVOGADA')),
  versao_termo TEXT NOT NULL,
  finalidade TEXT NOT NULL,
  canal TEXT NOT NULL,
  metodo_autenticacao TEXT NOT NULL,
  ip_origem TEXT NOT NULL,
  user_agent TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
CREATE INDEX IF NOT EXISTS idx_autorizacoes_cliente_servico
  ON autorizacoes_servicos_externos(id_cliente, servico_externo, id_autorizacao DESC);
CREATE TRIGGER IF NOT EXISTS trg_autorizacoes_no_update
  BEFORE UPDATE ON autorizacoes_servicos_externos
  BEGIN SELECT RAISE(ABORT, 'Registro de autorizacao e imutavel (append-only).'); END;
CREATE TRIGGER IF NOT EXISTS trg_autorizacoes_no_delete
  BEFORE DELETE ON autorizacoes_servicos_externos
  BEGIN SELECT RAISE(ABORT, 'Registro de autorizacao e imutavel (append-only).'); END;
```

- O seed inicia a tabela **vazia** (nenhuma autorização pré-concedida), para que o fluxo real de consentimento aconteça já no primeiro uso.
- Modelo **append-only imutável**: conceder insere `acao = 'CONCEDIDA'` e revogar insere um novo evento `acao = 'REVOGADA'` — o registro original de aceite nunca é alterado (triggers SQLite bloqueiam `UPDATE` e `DELETE`), e o estado vigente de cada serviço é determinado pelo evento mais recente. Cada evento registra `evidencia_id` (UUID), `correlation_id`, `versao_termo`, `finalidade`, `canal`, `metodo_autenticacao`, `ip_origem`, `user_agent`, `ocorrido_em` (UTC), `retencao_ate` (+5 anos) e `hash_sha256`.

## 3. Fluxo por modalidade ao clicar em Empréstimos

| Ação do usuário | Endpoints disparados no Fluxo em tempo real | O que exibe na tela |
| --- | --- | --- |
| Clicar em **Empréstimos** | Apenas `GET /api/v1/modalidades-emprestimo` (1 bloco) | As 7 modalidades habilitadas estilo Menu + **Meus contratos ›** |
| Clicar em **Consignado**, **Empréstimo CLT**, **Crédito Pessoal**, **Imobiliário** ou **Veículos/Bens** | `GET /api/v1/clientes/{id}/modalidades-emprestimo/{codigo}/elegibilidade` → `GET /dados-profissionais` | Resultado de elegibilidade (habilitada/indisponível, condição diferenciada para `CLT_PUBLICO`, motivo) |
| Clicar em **Saque FGTS** *(sem autorização)* | `GET .../SAQUE_FGTS/elegibilidade` → `HTTP 403` (`AUTORIZACAO_EXTERNA_NECESSARIA`, sem chamar Caixa) | Janela de autorização no smartphone pedindo permissão para consultar **Caixa (FGTS)** |
| Confirmar autorização **Caixa (FGTS)** | `POST /autorizacoes-externas` → `GET .../SAQUE_FGTS/elegibilidade` → `GET /fgts` → **`GET /external/caixa/v1/fgts/{id}` (`↗ EXTERNO · Caixa`)** | Tela **Saque FGTS** exibindo elegibilidade + **Saldo FGTS** (total, disponível e Saque-Aniversário) |
| Clicar em **Antecipação de Crédito** *(sem autorização)* | `GET .../ANTECIPACAO_CREDITO/elegibilidade` → `HTTP 403` (`AUTORIZACAO_EXTERNA_NECESSARIA`, sem chamar Receita) | Janela de autorização no smartphone pedindo permissão para consultar **Receita Federal (IRPF)** |
| Confirmar autorização **Receita Federal** | `POST /autorizacoes-externas` → `GET .../ANTECIPACAO_CREDITO/elegibilidade` → `GET /dados-profissionais` + `GET /restituicao-ir` → **`GET /external/receita/v1/irpf/{id}` (`↗ EXTERNO · Receita Federal`)** | Tela **Antecipação de Crédito** exibindo elegibilidade de **13º Salário** + **Saldo da Restituição IR** |
| **Menu → Meu perfil** | Apenas `GET /api/v1/clientes/{id}/dados-profissionais` (1 bloco) | Somente vínculo profissional, empresa/órgão, cargo, salário e banco do salário (sem FGTS nem IR) |
| **Menu → Autorizações externas** | `GET /api/v1/clientes/{id}/autorizacoes-externas` (e `POST .../revogar` ao clicar em Revogar) | Lista de autorizações com data/hora de concessão/revogação e botão **Revogar** nas ativas |

## 4. Requisitos

- **RF-107** · Persistir autorizações de serviços externos em `autorizacoes_servicos_externos` com data/hora UTC de concessão (`autorizado_em`) e revogação (`revogado_em`), expondo listagem, concessão e revogação por titular (`X-Cliente-ID`, `403` para outro titular).
- **RF-108** · Bloquear no backend qualquer chamada a `/external/caixa/v1/fgts/{id}` (via `/fgts` ou elegibilidade de `SAQUE_FGTS`) e `/external/receita/v1/irpf/{id}` (via `/restituicao-ir` ou elegibilidade de `ANTECIPACAO_CREDITO`) quando não houver autorização `ATIVA` correspondente, retornando `HTTP 403` com código `AUTORIZACAO_EXTERNA_NECESSARIA` e **sem** invocar o endpoint externo.
- **RF-109** · Exibir janela de solicitação de autorização no smartphone na primeira consulta externa (e novamente após revogação); oferecer **Menu → Autorizações externas** permitindo visualizar data/hora e revogar cada permissão.
- **RF-110** · Remover FGTS e Restituição IR de **Menu → Meu perfil** (e do retorno de `GET /api/v1/clientes/{id}`), exibindo saldo FGTS exclusivamente em **Saque FGTS** e restituição IR exclusivamente em **Antecipação de Crédito**; ao abrir **Empréstimos**, consultar apenas o catálogo (`GET /api/v1/modalidades-emprestimo`) mantendo todas as 7 modalidades clicáveis e validando a elegibilidade sob demanda no clique de cada modalidade.
- **RNF-49** · Manter compatibilidade aditiva de bancos anteriores (`CREATE TABLE IF NOT EXISTS`, 15 tabelas), OpenAPI 3.0.3 válido (**25 rotas**), destaque visual `↗ EXTERNO · Caixa` / `↗ EXTERNO · Receita Federal` no Fluxo, precisão em centavos/`Decimal` e preservação da Constituição.

## 5. Critérios de aceite (BDD)

1. **CA107-01 — Bloqueio sem autorização, concessão com timestamp e revogação.** Dado Carlos sem autorizações; Quando chamar `GET /api/v1/clientes/1/fgts` ou `GET /api/v1/clientes/1/modalidades-emprestimo/SAQUE_FGTS/elegibilidade`; Então retorna `HTTP 403` (`AUTORIZACAO_EXTERNA_NECESSARIA`) e o trace **não** contém `/external/caixa/v1/fgts/1`. Quando conceder `CAIXA_FGTS` via `POST /api/v1/clientes/1/autorizacoes-externas`; Então grava `status='ATIVA'` com `autorizado_em` em UTC e a consulta passa a retornar `HTTP 200` com encadeamento até `/external/caixa/v1/fgts/1`. Quando revogar via `POST .../CAIXA_FGTS/revogar`; Então grava `status='REVOGADA'` com `revogado_em` e nova consulta volta a retornar `HTTP 403` sem chamar a Caixa.
2. **CA108-01 — Mesmo controle para Receita Federal em Antecipação de Crédito.** Dada Mariana sem autorização `RECEITA_IRPF`; Quando consultar `ANTECIPACAO_CREDITO/elegibilidade` ou `/restituicao-ir`; Então retorna `HTTP 403` sem chamar `/external/receita/v1/irpf/2`; após autorizar `RECEITA_IRPF`, retorna `HTTP 200` com dados de 13º + restituição IR (`"2500.00"`) e chamada `↗ EXTERNO · Receita Federal` no trace; após revogar, volta a exigir autorização.
3. **CA109-01 — Fluxo completo de autorização, visualização contextual e revogação no navegador.** Dado Carlos no navegador; Quando abrir **Menu → Meu perfil**; Então aparece apenas 1 bloco no Fluxo (`/dados-profissionais`), sem FGTS nem IR. Quando abrir **Empréstimos**; Então aparece apenas 1 bloco no Fluxo (`/api/v1/modalidades-emprestimo`) e todas as 7 modalidades estão habilitadas. Quando clicar em **Saque FGTS**; Então abre o modal pedindo autorização para a Caixa; ao clicar em **Autorizar**, exibe a tela **Saque FGTS** com o saldo `R$ 4.500,00` e o card `↗ EXTERNO · Caixa` no Fluxo. Quando abrir **Menu → Autorizações externas** e clicar em **Revogar**; Então registra a revogação e, ao clicar em **Saque FGTS** novamente, o modal de autorização reaparece.
4. **CA110-01 — Elegibilidade sob demanda nas modalidades internas.** Dado Pedro (`SERVIDOR_ESTATUTARIO`) abrindo **Empréstimos**; Quando clicar em **Empréstimo CLT**; Então o Fluxo dispara apenas `/EMPRESTIMO_CLT/elegibilidade` → `/dados-profissionais` (sem Caixa nem Receita) e a tela informa inelegibilidade (*Disponível apenas para vínculo CLT*); quando clicar em **Consignado**, informa elegibilidade sem chamadas externas.

## 6. Tarefas ordenadas

- [x] **T-326** — Modelar `autorizacoes_servicos_externos` (*append-only* auditável), rotas de consentimento e elegibilidade sob demanda; criar `CHG-41` e sincronizar documentos-base SDD.
- [x] **T-327** — Obter aprovação explícita do usuário para `CHG-41`.
- [x] **T-328** — Adicionar `autorizacoes_servicos_externos` em `app/schema.sql`/`app/database.py` e DTOs/regras de consentimento + elegibilidade sob demanda em `app/models.py`, `app/operations.py`, `app/http.py` e `app/main.py`.
- [x] **T-329** — Atualizar **Meu perfil**, **Empréstimos**, nova tela de detalhe da modalidade, modal de autorização externa e **Menu → Autorizações externas** em `app/static/js/app.js`, mais `README.md`/`app/README.md`.
- [x] **T-330** — Atualizar/adicionar testes BDD em `tests/test_acceptance_sdd.py` e `tests/test_browser.py`, rodar `pytest` completo (37 aprovados), registrar `validation/chg41.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-41](../../validation/chg41.md).
