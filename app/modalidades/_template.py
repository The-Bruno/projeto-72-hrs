"""MOLDE COMENTADO — Use este arquivo + saque_fgts.py como referência para sua modalidade.

REGRAS IMPORTANTES DO PROJETO:
1. Dinheiro NUNCA usa float: use app.models.Money ("1500.00"), cents() e reais(), com Decimal.
2. Toda contratação de crédito DEVE consultar antes o Painel de Dívidas (Res. BCB nº 601, Art. 5º):
      painel_sim = await transport.call(
          request, 'POST', f'/api/v1/capacidades/painel-dividas/{id_cliente}/simular',
          {'codigo_modalidade': CODIGO, 'valor_solicitado': body.valor_solicitado,
           'quantidade_parcelas': body.quantidade_parcelas, 'consumidor': 'MOTOR_CREDITO_<NOME>'}
      )
3. Valide a titularidade com client_fn(request, id_cliente).
4. Para erros de regra de negócio, use require(condicao, 422, 'CODIGO_ERRO', 'Mensagem amigável ao cliente').
5. Na contratação, grave em uma única transação (with operations.db.transaction() as db):
   - INSERT INTO emprestimos (..., codigo_modalidade, ...)
   - INSERT INTO parcelas_emprestimo (...)
   - UPDATE contas SET saldo_atual=? ...
   - operations.db.ledger(db, dest['id_conta'], 'EMPRESTIMO_CREDITO', 'CREDITO', ...)
   E devolva usando changed_fn(request, resultado, 201).
"""
from typing import Annotated
from fastapi import APIRouter, Request
from pydantic import Field, StrictBool, model_validator
from app import models as m
from app.http import response
from app.operations import require

CODIGO = 'EXEMPLO_MODALIDADE'
NOME = 'Exemplo de Modalidade'


class ExemploSimulateInput(m.Input):
    valor_solicitado: m.Money
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=60)]


class ExemploContractInput(m.Input):
    id_conta_destino: m.StrictId
    valor_solicitado: m.Money
    quantidade_parcelas: Annotated[int, Field(strict=True, ge=1, le=60)]
    ciente_condicoes: StrictBool

    @model_validator(mode='after')
    def acknowledged(self):
        if not self.ciente_condicoes:
            raise ValueError('Confirme a ciência das condições antes de contratar.')
        return self


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])

    # Exemplo de rota /simular:
    # @router.post('/api/v1/clientes/{id_cliente}/<slug>/simular', response_model=m.Envelope)
    # async def simulate(request: Request, id_cliente: m.Id, body: ExemploSimulateInput):
    #     client_fn(request, id_cliente)
    #     ...
    #     return response(request, {...})

    # Exemplo de rota /contratar:
    # @router.post('/api/v1/clientes/{id_cliente}/<slug>/contratar', response_model=m.Envelope, status_code=201)
    # async def contract(request: Request, id_cliente: m.Id, body: ExemploContractInput):
    #     client_fn(request, id_cliente)
    #     ...
    #     return changed_fn(request, {...}, 201)

    return router
