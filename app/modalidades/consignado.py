"""Modalidade #4 (Dev 2): Empréstimo Consignado.

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Elegibilidade (`CLT_PUBLICO`, `SERVIDOR_ESTATUTARIO`, `APOSENTADO_INSS`):
    GET /api/v1/clientes/{id}/modalidades-emprestimo/CONSIGNADO/elegibilidade
- Dados profissionais e salário mensal:
    GET /api/v1/clientes/{id}/dados-profissionais
- Simulador obrigatório do Painel de Dívidas (Res. BCB nº 601, Art. 5º):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_CONSIGNADO')

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/consignado/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/consignado/contratar (HTTP 201)
"""
from fastapi import APIRouter

CODIGO = 'CONSIGNADO'
NOME = 'Consignado'
DEV_RESPONSAVEL = 'Dev 2'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 2): defina os modelos Pydantic de entrada (`valor_solicitado: m.Money`, `quantidade_parcelas`).
    # PASSO 2 (Dev 2): crie `@router.post('/api/v1/clientes/{id_cliente}/consignado/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)` e vínculo elegível ao consignado
    #   - Valide margem consignável (Lei 10.820/2003 — até 35% da renda) e taxa reduzida para `CLT_PUBLICO`
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    # PASSO 3 (Dev 2): crie `@router.post('/api/v1/clientes/{id_cliente}/consignado/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, grave contrato + parcelas mensais + crédito em conta + extrato
    #     em transação atômica e retorne com `changed_fn(..., 201)`.

    return router
