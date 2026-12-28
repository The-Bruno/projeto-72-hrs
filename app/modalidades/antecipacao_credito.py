"""Modalidade #2 (Dev 1): Antecipação de Crédito (13º Salário e Restituição do IR).

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Elegibilidade (13º + Receita Federal IR, teto de 70%):
    GET /api/v1/clientes/{id}/modalidades-emprestimo/ANTECIPACAO_CREDITO/elegibilidade
- Consulta externa Receita Federal (com consentimento RECEITA_IRPF):
    GET /api/v1/clientes/{id}/restituicao-ir
- Simulador obrigatório do Painel de Dívidas (Res. BCB nº 601, Art. 5º):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_ANTECIPACAO')

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/antecipacao-credito/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/antecipacao-credito/contratar (HTTP 201, parcela única)
"""
from fastapi import APIRouter

CODIGO = 'ANTECIPACAO_CREDITO'
NOME = 'Antecipação de Crédito'
DEV_RESPONSAVEL = 'Dev 1'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 1): defina os modelos Pydantic de entrada acima (herdando de `app.models.Input`).
    # PASSO 2 (Dev 1): crie `@router.post('/api/v1/clientes/{id_cliente}/antecipacao-credito/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)`
    #   - Consulte elegibilidade / Receita (se antecipação de IR, exija `RECEITA_IRPF`)
    #   - Valide teto de 70% do 13º ou da restituição de IR (usando `cents()`, `reais()` e `Decimal`)
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    # PASSO 3 (Dev 1): crie `@router.post('/api/v1/clientes/{id_cliente}/antecipacao-credito/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, grave em `emprestimos` (`codigo_modalidade=CODIGO`),
    #     `parcelas_emprestimo` (parcela única na data de pagamento do 13º/lote IR), credite `contas`
    #     e registre no extrato com `operations.db.ledger(...)`, retornando via `changed_fn(..., 201)`.

    return router
