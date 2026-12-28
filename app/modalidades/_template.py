"""MOLDE PRONTO PARA COPIAR — uma modalidade completa em um arquivo.

Copie para o seu arquivo, troque CODIGO, NOME, SLUG e a regra de elegibilidade, e rode os testes.
Funciona como está para crédito com parcela mensal e valor creditado na conta.

O QUE A BASE JÁ FAZ POR VOCÊ (não escreva SQL aqui):
- taxa_mensal e cronograma: mesma conta do Painel, então os valores nunca divergem;
- Painel de Dívidas (601, art. 5º): impacto na renda e alertas, chamado em /simular;
- conferir_simulacao: recusa contratação sem simulação, vencida, diferente ou já usada;
- registrar_contrato: grava ciência, contrato, parcelas, saldo e extrato de uma vez.

O QUE É SEU:
- quem pode contratar (elegibilidade) e os limites da modalidade;
- os testes: cliente recusado, simulação, contratação sem ciência e contratação completa.

Alerta não é bloqueio: aos 40% da renda o cliente é avisado e decide (601, art. 7º).
Dinheiro nunca usa float: m.Money ("1500.00"), cents() e reais().
"""
from typing import Annotated
from fastapi import APIRouter, Request
from pydantic import Field
from app import models as m
from app.http import response
from app.models import cents
from app.nucleo.calculos import cronograma, taxa_mensal
from app.nucleo.contratos import conferir_simulacao, registrar_contrato
from app.operations import dto, require

CODIGO = 'EXEMPLO_MODALIDADE'
NOME = 'Exemplo de Modalidade'
SLUG = 'exemplo-modalidade'
PRAZO_MAXIMO = 60

Prazo = Annotated[int, Field(strict=True, ge=1, le=PRAZO_MAXIMO)]


class SimulateInput(m.Input):
    valor_solicitado: m.Money
    quantidade_parcelas: Prazo


class ContractInput(m.ContractInput):
    """Já traz id_simulacao, id_conta_destino, valor_solicitado e ciente_condicoes."""
    quantidade_parcelas: Prazo


def build_router(operations, transport, client_fn, changed_fn):
    router = APIRouter(tags=['Empréstimos'])

    async def elegivel(request, id_cliente):
        """Troque aqui a regra de quem pode contratar. Devolve os dados profissionais do cliente."""
        client_fn(request, id_cliente)
        regra = await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/modalidades-emprestimo/{CODIGO}/elegibilidade')
        require(regra['elegivel'], 422, 'CLIENTE_INELEGIVEL', f"{NOME} indisponível: {regra['motivo_indisponibilidade']}.")
        return await transport.call(request, 'GET', f'/api/v1/clientes/{id_cliente}/dados-profissionais')

    @router.post('/api/v1/clientes/{id_cliente}/' + SLUG + '/simular', response_model=m.Envelope)
    async def simulate(request: Request, id_cliente: m.Id, body: SimulateInput):
        prof = await elegivel(request, id_cliente)
        taxa = taxa_mensal(CODIGO, prof['tipo_vinculo'])
        parcelas = cronograma(CODIGO, cents(body.valor_solicitado), taxa, body.quantidade_parcelas)
        painel = await transport.call(request, 'POST', f'/api/v1/capacidades/painel-dividas/{id_cliente}/simular', {
            'codigo_modalidade': CODIGO,
            'valor_solicitado': body.valor_solicitado,
            'quantidade_parcelas': body.quantidade_parcelas,
            'consumidor': 'MOTOR_CREDITO',
        })
        return response(request, {
            'id_simulacao': painel['id_simulacao'],
            'simulacao': {**painel['simulacao'], 'parcelas': [dto(p) for p in parcelas]},
            'painel_dividas': painel,
            'alertas_risco': painel['alertas_risco'],
            'pode_contratar': True,
            'ciencia_formal_obrigatoria': True,
        })

    @router.post('/api/v1/clientes/{id_cliente}/' + SLUG + '/contratar', response_model=m.Envelope, status_code=201)
    async def contract(request: Request, id_cliente: m.Id, body: ContractInput):
        prof = await elegivel(request, id_cliente)
        valor, prazo = cents(body.valor_solicitado), body.quantidade_parcelas
        operations.validate_active_account(id_cliente, body.id_conta_destino)
        conferir_simulacao(operations, id_cliente, body.id_simulacao, CODIGO, valor, prazo)
        taxa = taxa_mensal(CODIGO, prof['tipo_vinculo'])
        return changed_fn(request, registrar_contrato(
            operations, id_cliente, codigo=CODIGO, id_simulacao=body.id_simulacao, id_conta_destino=body.id_conta_destino,
            valor_cents=valor, prazo=prazo, taxa=taxa, parcelas=cronograma(CODIGO, valor, taxa, prazo),
        ))

    return router
