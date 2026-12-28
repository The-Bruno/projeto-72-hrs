"""Caminho único para gravar um contrato novo. Toda modalidade usa estas duas funções.

    conferir_simulacao  o cliente simulou estas mesmas condições, a simulação está no prazo e não foi usada?
    registrar_contrato  grava contrato, parcelas, crédito em conta e extrato em uma transação (tudo ou nada).
"""
import json
from contextlib import nullcontext
from datetime import datetime, timedelta
from app.database import many, one, stamp
from app.models import MAX_MONEY, reais
from app.nucleo import relogio
from app.nucleo.calculos import FONTE_PAGAMENTO, PERIODICIDADE
from app.nucleo.comum import dto, require
from app.nucleo.dividas import contrato_de_origem


def _conferir(operations, db, id_cliente, id_simulacao, codigo, valor_cents, prazo, id_contrato_origem=None):
    prova = one(db, "SELECT * FROM evidencias_painel_dividas WHERE evidencia_id=? AND acao='SIMULACAO_CREDITO'", (id_simulacao,))
    require(prova, 422, 'SIMULACAO_NECESSARIA', 'Simule os custos e o impacto na renda antes de contratar (Res. BCB nº 601, art. 5º).')
    require(prova['id_cliente'] == id_cliente, 403, 'TITULAR_DIVERGENTE', 'A simulação não pertence ao cliente selecionado.')
    usada = one(db, 'SELECT id_emprestimo FROM emprestimos WHERE id_simulacao=?', (id_simulacao,))
    require(not usada, 409, 'SIMULACAO_JA_CONTRATADA', 'Esta simulação já virou contrato. Para um novo crédito, simule de novo.')
    resumo = json.loads(prova['resumo_json'])
    iguais = (resumo['codigo_modalidade'], resumo['valor_solicitado'], resumo['quantidade_parcelas'], resumo.get('id_contrato_origem')) == (codigo, reais(valor_cents), prazo, id_contrato_origem)
    require(iguais, 422, 'SIMULACAO_DIVERGENTE', 'As condições mudaram em relação à simulação. Simule de novo.')
    feita = datetime.fromisoformat(prova['ocorrido_em'].replace('Z', '+00:00'))
    validade = timedelta(hours=operations.regra(db, 'VALIDADE_SIMULACAO'))
    require(relogio.agora() <= feita + validade, 409, 'SIMULACAO_VENCIDA', 'A simulação venceu. Simule de novo para ver os valores atuais.')
    return {'simulacao': resumo, 'alertas_risco': json.loads(prova['alertas_json'])}


def conferir_simulacao(operations, id_cliente, id_simulacao, codigo, valor_cents, prazo, id_contrato_origem=None):
    with operations.db.connect() as db:
        operations.client(db, id_cliente)
        return _conferir(operations, db, id_cliente, id_simulacao, codigo, valor_cents, prazo, id_contrato_origem)


def registrar_contrato(operations, id_cliente, *, codigo, id_simulacao, id_conta_destino, valor_cents, prazo, taxa, parcelas,
                       creditar_em_conta=True, id_contrato_origem=None, codigo_e2e_pix=None, db=None):
    """Chame só depois de o cliente confirmar a ciência. `parcelas` vem de app.nucleo.calculos.cronograma().

    creditar_em_conta=False  o dinheiro não passa pela conta do cliente (vendedor do bem, Pix no crédito).
    db                       passe a transação já aberta para gravar junto com outra operação (Pix no crédito): ou entra tudo, ou nada.
    id_contrato_origem       renegociação: o valor tem de ser o saldo devedor, sem dinheiro novo, e o contrato antigo é quitado.
    """
    agora = stamp()
    with nullcontext(db) if db else operations.db.transaction() as db:
        simulacao = _conferir(operations, db, id_cliente, id_simulacao, codigo, valor_cents, prazo, id_contrato_origem)
        if id_contrato_origem:
            origem = contrato_de_origem(db, id_cliente, id_contrato_origem)
            require(valor_cents == origem['saldo_devedor'], 422, 'VALOR_DIVERGENTE', f"Para renegociar sem dinheiro novo, o valor deve ser o saldo devedor: R$ {reais(origem['saldo_devedor'])}.")
            db.execute("UPDATE parcelas_emprestimo SET valor_pago=valor_total,pago_em=?,status_parcela='PAGA' WHERE id_emprestimo=? AND valor_pago<valor_total", (agora, id_contrato_origem))
            db.execute("UPDATE emprestimos SET status_emprestimo='QUITADO' WHERE id_emprestimo=?", (id_contrato_origem,))
            creditar_em_conta = False
        conta = operations.account(db, id_conta_destino, id_cliente, active=True)
        saldo = conta['saldo_atual']
        cursor = db.execute(
            """INSERT INTO emprestimos
               (id_cliente,id_conta_destino,codigo_modalidade,valor_solicitado,valor_liberado,taxa_juros_mensal,quantidade_parcelas,
                valor_parcela,status_emprestimo,contratado_em,periodicidade,fonte_pagamento,id_simulacao,ciencia_em,id_contrato_origem,codigo_e2e_pix)
               VALUES(?,?,?,?,?,?,?,?,'APROVADO',?,?,?,?,?,?,?)""",
            (id_cliente, conta['id_conta'], codigo, valor_cents, valor_cents, int(taxa * 10000), len(parcelas), parcelas[0]['valor_total'], agora,
             PERIODICIDADE.get(codigo, 'MENSAL'), FONTE_PAGAMENTO.get(codigo, 'RENDA'), id_simulacao, agora, id_contrato_origem, codigo_e2e_pix),
        )
        id_emprestimo = cursor.lastrowid
        db.executemany(
            """INSERT INTO parcelas_emprestimo
               (id_emprestimo,numero_parcela,data_vencimento,valor_principal,valor_juros,valor_total,valor_pago,pago_em,status_parcela)
               VALUES(?,?,?,?,?,?,0,NULL,'PENDENTE')""",
            [(id_emprestimo, p['numero_parcela'], p['data_vencimento'], p['valor_principal'], p['valor_juros'], p['valor_total']) for p in parcelas],
        )
        if creditar_em_conta:
            saldo += valor_cents
            require(saldo <= MAX_MONEY, 422, 'LIMITE_MONETARIO', 'O saldo da conta ultrapassaria o limite do modelo.')
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?', (saldo, conta['id_conta']))
            operations.db.ledger(db, conta['id_conta'], 'EMPRESTIMO_CREDITO', 'CREDITO', valor_cents, saldo, occurred=agora)
        contrato = one(db, 'SELECT * FROM emprestimos WHERE id_emprestimo=?', (id_emprestimo,))
        linhas = many(db, 'SELECT * FROM parcelas_emprestimo WHERE id_emprestimo=? ORDER BY numero_parcela', (id_emprestimo,))
    return {'emprestimo': dto(contrato), 'parcelas': [dto(p) for p in linhas], 'saldo_conta_atual': reais(saldo), 'alertas_risco': simulacao['alertas_risco']}
