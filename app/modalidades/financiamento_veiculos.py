"""Modalidade #6 (Dev 3): Financiamento de Veículos/Bens.

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Simulador obrigatório do Painel de Dívidas (Res. BCB nº 601, Art. 5º):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_VEICULOS')
- Regras sugeridas de negócio: valor do bem, entrada mínima (ex.: 20%), LTV máximo (80%), prazo até 60 meses.
  (Se criar campos novos como `valor_bem` e `valor_entrada`, avise o Tech Lead para liberar em `app/http.py`.)

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/financiamento-veiculos/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/financiamento-veiculos/contratar (HTTP 201)
"""
from fastapi import APIRouter

CODIGO = 'FINANCIAMENTO_VEICULOS_BENS'
NOME = 'Financiamento de Veículos/Bens'
DEV_RESPONSAVEL = 'Dev 3'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 3): defina os modelos Pydantic de entrada (`valor_bem`, `valor_entrada` ou `valor_solicitado`, `quantidade_parcelas`).
    # PASSO 2 (Dev 3): crie `@router.post('/api/v1/clientes/{id_cliente}/financiamento-veiculos/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)`
    #   - Valide entrada mínima / LTV em `Decimal`/centavos (sem `float`)
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    # PASSO 3 (Dev 3): crie `@router.post('/api/v1/clientes/{id_cliente}/financiamento-veiculos/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, grave contrato + parcelas mensais + crédito/extrato
    #     em transação atômica e retorne com `changed_fn(..., 201)`.

    return router
