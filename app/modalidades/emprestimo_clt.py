"""Modalidade #3 (Dev 1): Empréstimo CLT (Crédito do Trabalhador).

O QUE JÁ ESTÁ PRONTO NO BACKEND PARA REAPROVEITAR:
- Elegibilidade por vínculo (`CLT_PRIVADO` / `CLT_PUBLICO`):
    GET /api/v1/clientes/{id}/modalidades-emprestimo/EMPRESTIMO_CLT/elegibilidade
- Dados profissionais e salário mensal:
    GET /api/v1/clientes/{id}/dados-profissionais
- Simulador obrigatório do Painel de Dívidas (Res. BCB nº 601, Art. 5º):
    POST /api/v1/capacidades/painel-dividas/{id}/simular  (consumidor='MOTOR_CREDITO_CLT')

ROTAS A IMPLEMENTAR NESTE ARQUIVO (siga `saque_fgts.py` e `_template.py`):
- POST /api/v1/clientes/{id_cliente}/emprestimo-clt/simular   (HTTP 200)
- POST /api/v1/clientes/{id_cliente}/emprestimo-clt/contratar (HTTP 201)
"""
from fastapi import APIRouter

CODIGO = 'EMPRESTIMO_CLT'
NOME = 'Empréstimo CLT'
DEV_RESPONSAVEL = 'Dev 1'


def build_router(operations, transport, client_fn, changed_fn):
    """Retorna o APIRouter desta modalidade (já plugado automaticamente em app/main.py)."""
    router = APIRouter(tags=['Empréstimos'])

    # PASSO 1 (Dev 1): defina os modelos Pydantic de entrada (`valor_solicitado: m.Money`, `quantidade_parcelas`).
    # PASSO 2 (Dev 1): crie `@router.post('/api/v1/clientes/{id_cliente}/emprestimo-clt/simular', ...)`
    #   - Valide titular com `client_fn(request, id_cliente)` e vínculo CLT (`CLT_PRIVADO` ou `CLT_PUBLICO`)
    #   - Aplique margem consignável CLT (até 35% do salário) e taxa diferenciada para `CLT_PUBLICO`
    #   - Chame `POST /api/v1/capacidades/painel-dividas/{id_cliente}/simular` via `transport.call(...)`
    # PASSO 3 (Dev 1): crie `@router.post('/api/v1/clientes/{id_cliente}/emprestimo-clt/contratar', ...)`
    #   - Exija `ciente_condicoes: true`, grave contrato + parcelas mensais + crédito em conta + extrato
    #     dentro de `with operations.db.transaction() as db:` e retorne com `changed_fn(..., 201)`.

    return router
