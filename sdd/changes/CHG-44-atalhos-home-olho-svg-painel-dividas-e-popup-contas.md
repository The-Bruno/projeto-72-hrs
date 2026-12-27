# CHG-44 — Atalhos da Home, ícone olho SVG, banner Painel de Dívidas e popup sob demanda de Minhas Contas

**Aprovado explicitamente pelo usuário antes da codificação (`AGENTS.md` §1.4). Implementado e validado localmente na branch `main` (39 testes aprovados), sem publicação remota.**

## 1. Objetivo e escopo

Refinar a **Home** do aplicativo Banestes para aproximar a navegação do produto final (Resoluções BCB 601, 602 e 603) e carregar a lista de contas sob demanda:

1. **Nova linha de atalhos na Home (`.quick-actions`):**
   - Linha 1 mantida: `Extrato`, `Pix`, `Cartões`, `Empréstimos`.
   - Linha 2 adicionada logo abaixo de `Extrato`:
     - **`Preferências`** *(ícone dedicado → abre `Preferências de Ofertas`, Res. 602/603)*;
     - **`Minhas contas`** *(ícone dedicado → remove o botão secundário antigo do rodapé da Home e passa a abrir um **popup** com a lista de contas do cliente)*.
2. **Banner de destaque atualizado para `Painel de Dívidas`:** substituir o banner *"Seu saldo, com clareza."* por **`Painel de Dívidas`** (*Resolução BCB nº 601 — ainda não implementado / em breve*), exibindo aviso amigável ao clicar sem disparar chamadas HTTP artificiais.
3. **Ícone real de olho aberto/fechado ao lado do saldo:** substituir o símbolo `◉` por **SVG de olho aberto** (saldo visível) e **SVG de olho fechado/cortado** (saldo oculto), com `aria-label` acessível (`Ocultar saldo` / `Exibir saldo`).
4. **Carregamento sob demanda de `Minhas contas` em popup:**
   - Na entrada (`POST /api/v1/sessao/entrar`), **não** chamar mais `GET /api/v1/clientes/{id_cliente}/contas` para listar todas as contas — retornar apenas a `conta_selecionada` padrão (para renderizar o cabeçalho/saldo inicial da Home) e manter no Fluxo da entrada apenas `Entrada`, `Entrada → Clientes` e `Entrada → Preferências de Ofertas`.
   - Ao clicar no ícone **`Minhas contas`** (ou em **Menu → Minhas contas**), disparar sob demanda `GET /api/v1/clientes/{id_cliente}/contas` (aparecendo no Fluxo em tempo real) e abrir o **popup `#accounts-modal`** listando as contas do titular; ao selecionar uma conta, chamar `GET /api/v1/contas/{id_conta}`, fechar o popup e atualizar o saldo/identificação da conta na Home.

| Entra neste incremento | Fica fora deste incremento |
| --- | --- |
| 2ª linha de atalhos na Home (`Preferências` e `Minhas contas`), remoção do botão secundário `Minhas contas` do rodapé da Home. | Implementação funcional do Painel de Dívidas, Open Finance ou SCR (próxima etapa dedicada à Res. 601). |
| Banner `Painel de Dívidas` (placeholder "ainda não implementado") na Home. | Alterações no schema SQLite (16 tabelas preservadas) ou contagem de rotas OpenAPI (**25 caminhos / 27 operações** preservados). |
| Ícone SVG dinâmico de olho aberto/fechado no card de saldo. | Alterações na Constituição (`sdd/01-constitution.md`). |
| Remoção da chamada automática `GET /clientes/{id}/contas` no `/sessao/entrar` (retornando `conta_selecionada`) e abertura sob demanda do popup `#accounts-modal` ao clicar em **Minhas contas**. | Alterações nas regras de Pix, Preferências de Ofertas ou Autorizações Externas. |

## 2. Requisitos

- **RF-118** · Exibir na Home 6 atalhos em grade de 4 colunas (`Extrato`, `Pix`, `Cartões`, `Empréstimos` na 1ª linha; `Preferências` e `Minhas contas` na 2ª linha, iniciando abaixo de `Extrato`), removendo o botão secundário `Minhas contas` do rodapé da Home.
- **RF-119** · Substituir o banner *"Seu saldo, com clareza."* na Home pelo banner **`Painel de Dívidas`** (*Resolução BCB nº 601*), informando ao clicar que a funcionalidade ainda não foi implementada (sem chamadas HTTP).
- **RF-120** · Substituir o símbolo `◉` do controle de visibilidade do saldo por ícone SVG de **olho aberto** (quando o saldo está visível) alternando para **olho fechado/cortado** (quando o saldo está oculto).
- **RF-121** · Remover o pré-carregamento automático de `GET /api/v1/clientes/{id_cliente}/contas` durante `POST /api/v1/sessao/entrar` (devolvendo `conta_selecionada` padrão para exibir o saldo na Home) e carregar `GET /api/v1/clientes/{id_cliente}/contas` sob demanda ao clicar em **`Minhas contas`**, abrindo o popup `#accounts-modal` para troca de conta com atualização de saldo via `GET /api/v1/contas/{id_conta}`.
- **RNF-52** · Preservar 16 tabelas SQLite, **25 caminhos / 27 operações** OpenAPI 3.0.3, trilha *append-only* de 5 anos, scroll fino/suave nos popups (`.offer-notice > section`), responsividade e Constituição.

## 3. Critérios de aceite (BDD)

1. **CA118-01 — Atalhos da Home, banner Painel de Dívidas e olho SVG.** Dado Carlos na Home; Então `.quick-actions button` exibe 6 atalhos (`Extrato`, `Pix`, `Cartões`, `Empréstimos`, `Preferências`, `Minhas contas`), não existe botão secundário `Minhas contas` abaixo do banner, o banner exibe **`Painel de Dívidas`** (ao clicar informa que ainda não está implementado sem gerar chamadas HTTP), e o botão de visibilidade do saldo renderiza `<svg>` alternando estado aberto/fechado e ocultando/exibindo o saldo ao clicar.
2. **CA121-01 — Entrada sem `/clientes/{id}/contas` e popup sob demanda de Minhas Contas.** Dado Carlos entrando via `POST /api/v1/sessao/entrar`; Então o Fluxo em tempo real exibe 3 blocos (`Entrada`, `Entrada → Clientes`, `Entrada → Preferências de Ofertas`) **sem** chamar `/api/v1/clientes/1/contas`, enquanto a Home já exibe o saldo da conta padrão (`1.000,00`). Quando clicar no ícone **`Minhas contas`**; Então o Fluxo dispara `GET /api/v1/clientes/1/contas` e abre `#accounts-modal` listando corrente e poupança; ao selecionar a conta 2 (`POUPANCA`), dispara `GET /api/v1/contas/2`, fecha o popup e atualiza o saldo da Home para `500,00`.
3. **CA118-02 — Atalho `Preferências` na Home.** Dado Carlos na Home; Quando clicar no ícone **`Preferências`** (abaixo de `Extrato`); Então dispara `GET /api/v1/clientes/1/preferencias-ofertas` e abre a tela **Preferências de Ofertas**.

## 4. Tarefas ordenadas

- [x] **T-340** — Especificar atalhos da Home, banner `Painel de Dívidas`, olho SVG e popup sob demanda de `Minhas contas` em `CHG-44` e sincronizar documentos-base SDD.
- [x] **T-341** — Obter aprovação explícita do usuário para `CHG-44`.
- [x] **T-342** — Atualizar `POST /api/v1/sessao/entrar` (`app/main.py`) e helper `default_account` (`app/operations.py`) para retornar `conta_selecionada` sem pré-carregar `/clientes/{id}/contas`.
- [x] **T-343** — Atualizar Home (6 atalhos, banner `Painel de Dívidas`, SVG olho aberto/fechado, popup `#accounts-modal`) em `app/static/js/app.js`, `app/templates/index.html` e `app/static/css/style.css`.
- [x] **T-344** — Atualizar testes BDD e Playwright (`tests/test_acceptance_sdd.py`, `tests/test_browser.py`), rodar `pytest` completo (39 aprovados), registrar `validation/chg44.md`, commitar localmente e reiniciar servidor.

[Relatório de validação do CHG-44](../../validation/chg44.md).
