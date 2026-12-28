"""Modalidade #5 (Dev 2): Crédito Pessoal.

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Simulador obrigatório do Painel de Dívidas + alertas Art. 7º (suitability, affordability, 40%):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_PESSOAL')
- Dados profissionais e perfil do cliente:
    GET /api/v1/clientes/{id}/dados-profissionais

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/credito-pessoal/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/credito-pessoal/contratar (HTTP 201)
"""
from fastapi import APIRouter

CODIGO = 'CREDITO_PESSOAL'
NOME = 'Crédito Pessoal'
DEV_RESPONSAVEL = 'Dev 2'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 2): defina os modelos Pydantic de entrada (`valor_solicitado: m.Money`, `quantidade_parcelas`).
    # PASSO 2 (Dev 2): crie `@router.post('/api/v1/clientes/{id_cliente}/credito-pessoal/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)`
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    #   - Atenção às regras de risco: bloquear ou sinalizar `pode_contratar=False` se o cliente estiver
    #     com comprometimento excessivo / renda residual < R$ 600,00 (mínimo existencial) ou atraso SCR
    # PASSO 3 (Dev 2): crie `@router.post('/api/v1/clientes/{id_cliente}/credito-pessoal/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, revalide capacidade, grave contrato + parcelas + crédito em conta
    #     + extrato em transação atômica e retorne com `changed_fn(..., 201)`.

    return router
