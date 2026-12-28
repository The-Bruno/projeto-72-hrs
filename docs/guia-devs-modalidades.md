# Guia de Desenvolvimento — Modalidades de Crédito (Página pronta para Confluence)

> **Metadados sugeridos para publicação no Confluence (pronto para envio ao ChatGPT):**
> - **Título da página:** `Guia dos Devs — Implementação Modular das Modalidades de Crédito`
> - **Localização sugerida:** `Arquitetura & Desenvolvimento / Guia de Contribuição`
> - **Público-alvo:** Desenvolvedores backend (Dev 1, Dev 2, Dev 3) e Tech Lead
> - **Repositório GitHub:** `https://github.com/jorgyan-lab/desafio-72-hrs-v2` (branch base: `main`)

---

## 1. Visão Geral (Por que esta arquitetura?)

O núcleo do **Simulador Banestes (Resoluções BCB nº 601, 602 e 603)** já está pronto, testado e publicado no Google Colab + Cloudflare:

- **Res. BCB nº 601 (100%):** Painel de Dívidas Consolidadas (Core + Open Finance + SCR + Medallion Bronze/Silver/Gold + Gráficos + Simulador de Custos e Alertas 40% + Auditoria 5 anos).
- **Res. BCB nº 603 (100%):** Consentimento específico para Crédito no Pix + Carência real de 24h + Relógio Simulado (`+24h`).
- **Modalidade #1 — Saque FGTS (100%):** Já extraída para `app/modalidades/saque_fgts.py` como **referência real funcionando**.

Para que os **3 desenvolvedores** consigam implementar as **6 modalidades restantes em paralelo sem conflito de merge**, cada modalidade tem seu **próprio arquivo Python isolado** em `app/modalidades/`, já registrado automaticamente no FastAPI (`app/modalidades/__init__.py` → `app/main.py`).

> **Regra principal:** cada dev edita **somente os seus 2 arquivos** em `app/modalidades/` e o seu arquivo de testes em `tests/`. **Não é necessário editar `app/main.py`, `app/operations.py`, `app/database.py` nem o frontend.**

---

## 2. Divisão de Responsabilidades e Branches

| Responsável | Branch no GitHub | Arquivos exclusivos em `app/modalidades/` | Rotas a implementar (`POST`) | Arquivo de testes |
| --- | --- | --- | --- | --- |
| **Referência pronta** | `main` | `app/modalidades/saque_fgts.py` | `/api/v1/clientes/{id_cliente}/saque-fgts/simular`<br>`/api/v1/clientes/{id_cliente}/saque-fgts/contratar` | `tests/test_acceptance_sdd.py` (`test_ca136_ca137`) |
| **Dev 1** | `feat/dev1-antecipacao-clt` | `app/modalidades/antecipacao_credito.py`<br>`app/modalidades/emprestimo_clt.py` | `/api/v1/clientes/{id_cliente}/antecipacao-credito/simular` e `/contratar`<br>`/api/v1/clientes/{id_cliente}/emprestimo-clt/simular` e `/contratar` | `tests/test_modalidade_dev1.py` |
| **Dev 2** | `feat/dev2-consignado-pessoal` | `app/modalidades/consignado.py`<br>`app/modalidades/credito_pessoal.py` | `/api/v1/clientes/{id_cliente}/consignado/simular` e `/contratar`<br>`/api/v1/clientes/{id_cliente}/credito-pessoal/simular` e `/contratar` | `tests/test_modalidade_dev2.py` |
| **Dev 3** | `feat/dev3-veiculos-imobiliario` | `app/modalidades/financiamento_veiculos.py`<br>`app/modalidades/credito_imobiliario.py` | `/api/v1/clientes/{id_cliente}/financiamento-veiculos/simular` e `/contratar`<br>`/api/v1/clientes/{id_cliente}/credito-imobiliario/simular` e `/contratar` | `tests/test_modalidade_dev3.py` |

---

## 3. Setup Inicial (3 minutos)

```bash
# 1. Clonar o repositório (após aceitar o convite de Collaborator no GitHub)
git clone https://github.com/jorgyan-lab/desafio-72-hrs-v2.git
cd desafio-72-hrs-v2

# 2. Criar sua branch a partir da main atualizada
git checkout main
git pull origin main
git checkout -b feat/dev1-antecipacao-clt   # troque pelo nome da sua branch

# 3. Criar ambiente virtual Python 3.11+ e instalar dependências
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
pip install -r requirements.txt -r requirements-test.txt

# 4. Subir o servidor local e testar no Swagger
uvicorn app.main:create_app --factory --reload --port 8000
# Abrir no navegador: http://127.0.0.1:8000/docs
```

---

## 4. Contrato JSON Padrão (Obrigatório em todas as modalidades)

Antes de codificar, leia **`app/modalidades/saque_fgts.py`** (exemplo real completo) e **`app/modalidades/_template.py`** (molde comentado).

### 4.1 Cabeçalho obrigatório em toda chamada
- `X-Cliente-ID`: inteiro do cliente logado (`1`, `2` ou `3`). Sempre validar no início da rota com `client_fn(request, id_cliente)`.

### 4.2 Perfis fictícios disponíveis no SQLite (seed pronto)
- **`1` — Carlos Devedor:** `CLT_PRIVADO`, salário `R$ 4.000,00`, comprometimento **50%** (`ALTA` vulnerabilidade + atraso SCR), FGTS `R$ 4.500,00`, conta ativa `1`.
- **`2` — Mariana Boa Pagadora:** `CLT_PUBLICO` (Banestes), salário `R$ 6.000,00`, comprometimento **10%** (`BAIXA`), FGTS `R$ 18.000,00`, restituição IR `R$ 3.800,00`, conta ativa `3`.
- **`3` — Pedro Poupador:** `SERVIDOR_ESTATUTARIO`, salário `R$ 8.000,00`, comprometimento **4%** (`BAIXA`), saldo `R$ 50.000,00`, sem FGTS, conta ativa `4`.

### 4.3 Endpoint 1 — `POST /api/v1/clientes/{id_cliente}/<slug>/simular` (`200 OK`)

**Request JSON base:**
```json
{
  "valor_solicitado": "5000.00",
  "quantidade_parcelas": 12
}
```
*(Em Veículos/Imobiliário, adicionar campos específicos no Pydantic como `valor_bem` e `valor_entrada`, avisando o Tech Lead para liberar o campo no sanitizador `safe_body()` de `app/http.py`.)*

**Passo obrigatório pela Res. BCB nº 601 (Art. 5º):** toda simulação deve chamar o motor reutilizável do Painel de Dívidas via `transport.call`:
```python
painel_sim = await transport.call(
    request,
    'POST',
    f'/api/v1/capacidades/painel-dividas/{id_cliente}/simular',
    {
        'codigo_modalidade': CODIGO,
        'valor_solicitado': body.valor_solicitado,
        'quantidade_parcelas': body.quantidade_parcelas,
        'consumidor': f'MOTOR_CREDITO_{CODIGO}',
    },
)
```

**Response JSON (envuelto automaticamente pelo `response(request, ...)`):**
```json
{
  "dados": {
    "simulacao": {
      "codigo_modalidade": "CONSIGNADO",
      "nome_modalidade": "Consignado",
      "valor_solicitado": "5000.00",
      "quantidade_parcelas": 12,
      "taxa_juros_mensal": "0.0145",
      "valor_parcela": "456.82",
      "valor_total": "5481.84"
    },
    "painel_dividas": { "...retorno integral do Painel de Dívidas..." },
    "alertas_risco": [],
    "pode_contratar": true,
    "ciencia_formal_obrigatoria": true
  },
  "erro": null,
  "meta": { "correlation_id": "...", "call_id": "...", "origem_api": "INTERNA" }
}
```

### 4.4 Endpoint 2 — `POST /api/v1/clientes/{id_cliente}/<slug>/contratar` (`201 Created`)

**Request JSON base:**
```json
{
  "id_conta_destino": 3,
  "valor_solicitado": "5000.00",
  "quantidade_parcelas": 12,
  "ciente_condicoes": true
}
```

**Fluxo obrigatório dentro da contratação:**
1. Validar titularidade (`client_fn(request, id_cliente)`) e conta ativa (`operations.validate_active_account(id_cliente, body.id_conta_destino)`).
2. Exigir `ciente_condicoes == True` (Res. 601, Art. 6º parágrafo único).
3. Revalidar elegibilidade + chamar `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular`.
4. Em **uma única transação atômica** (`with operations.db.transaction() as db:`):
   - Inserir o contrato em `emprestimos` informando `codigo_modalidade = CODIGO`;
   - Inserir cada parcela em `parcelas_emprestimo`;
   - Creditar `valor_solicitado` em `contas` (`saldo_atual`);
   - Registrar lançamento no extrato via `operations.db.ledger(db, dest['id_conta'], 'EMPRESTIMO_CREDITO', 'CREDITO', valor_cents, new_balance, occurred=now_iso)`.
5. Retornar com `changed_fn(request, {...}, 201)`.

---

## 5. Regras de Ouro (Checklist antes do Pull Request)

- [ ] **Zero `float` para dinheiro:** usar sempre `m.Money` (`"1500.00"`), `cents()`, `reais()` e `Decimal`.
- [ ] **Mensagens amigáveis ao cliente:** erros de negócio via `require(condicao, 422, 'CODIGO_ERRO', 'Mensagem clara para o cliente')`.
- [ ] **Privacidade absoluta:** somente dados 100% fictícios (nunca CPF, conta ou nome real).
- [ ] **Escopo limpo:** alterar somente seus 2 arquivos em `app/modalidades/` e seu arquivo em `tests/`.
- [ ] **Testes rodando:** executar `pytest -v tests/test_modalidade_devX.py` (cobrindo: cliente inelegível `422`, simulação válida `200`, contratação sem ciência `422`, contratação completa `201` verificando saldo, extrato e parcelas).

---

## 6. Como entregar (Commit + Pull Request)

Use **Angular Conventional Commits**:

```bash
git status
git add app/modalidades/<seu_arquivo>.py tests/test_modalidade_devX.py
git commit -m "feat(credito): implemente simulacao e contratacao de <modalidade>"
git push -u origin <sua-branch>
```

No GitHub, clique em **Compare & pull request** apontando para `main` e marque o Tech Lead para revisão e integração no frontend.
