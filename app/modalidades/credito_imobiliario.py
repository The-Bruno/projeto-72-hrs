"""Modalidade #7 (Dev 3): Crédito Imobiliário.

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Simulador obrigatório do Painel de Dívidas (Res. BCB nº 601, Art. 5º):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_IMOBILIARIO')
- Regras sugeridas de negócio: valor do imóvel, entrada mínima (ex.: 20%), LTV máximo (80%), prazo longo (até 360 meses),
  avaliação de comprometimento de renda (ex.: até 30% na parcela imobiliária + alertas Art. 7º).
  (Se criar campos novos como `valor_imovel` e `valor_entrada`, avise o Tech Lead para liberar em `app/http.py`.)

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/credito-imobiliario/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/credito-imobiliario/contratar (HTTP 201)
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_IMOBILIARIO'
NOME = 'Crédito Imobiliário'
DEV_RESPONSAVEL = 'Dev 3'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 3): defina os modelos Pydantic de entrada (`valor_imovel`, `valor_entrada` ou `valor_solicitado`, `quantidade_parcelas` até 360).
    # PASSO 2 (Dev 3): crie `@router.post('/api/v1/clientes/{id_cliente}/credito-imobiliario/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)`
    #   - Valide entrada mínima / LTV e limite de comprometimento em `Decimal`/centavos (sem `float`)
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    # PASSO 3 (Dev 3): crie `@router.post('/api/v1/clientes/{id_cliente}/credito-imobiliario/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, grave contrato + cronograma de parcelas + crédito/extrato
    #     em transação atômica e retorne com `changed_fn(..., 201)`.

    return router
