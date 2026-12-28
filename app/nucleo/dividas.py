"""Leitura das dívidas do próprio banco e fotografia do fim de cada mês."""
from datetime import date
from app.nucleo.calculos import parcela_na_renda
from app.nucleo.comum import require


def _linhas(db, sql, args=()):
    return [dict(r) for r in db.execute(sql, args)]


def dividas_core(db, id_cliente, dia):
    """Dívidas no banco na data informada. Atraso sai do vencimento da parcela, nunca de um número fixo."""
    data = dia.isoformat()
    itens = []
    for loan in _linhas(db, 'SELECT * FROM emprestimos WHERE id_cliente=? AND substr(contratado_em,1,10)<=? ORDER BY id_emprestimo', (id_cliente, data)):
        abertas = _linhas(db, 'SELECT * FROM parcelas_emprestimo WHERE id_emprestimo=? AND (pago_em IS NULL OR substr(pago_em,1,10)>?) ORDER BY numero_parcela', (loan['id_emprestimo'], data))
        for p in abertas:
            p['aberto'] = p['valor_total'] - (0 if p['pago_em'] else p['valor_pago'])
        abertas = [p for p in abertas if p['aberto'] > 0]
        if not abertas:
            continue
        vencidas = [p for p in abertas if p['data_vencimento'] < data]
        vencer = [p for p in abertas if p['data_vencimento'] >= data]
        desde = min((p['data_vencimento'] for p in vencidas), default=None)
        itens.append({
            'chave_contrato_canonica': f"BANESTES-EMP-{loan['id_emprestimo']}",
            'instituicao': 'BANESTES', 'tipo_obrigacao': 'OPERACAO_CREDITO', 'codigo_modalidade': loan['codigo_modalidade'],
            'saldo_devedor_nominal': sum(p['aberto'] for p in abertas),
            'valor_vincendo': sum(p['aberto'] for p in vencer), 'valor_vencido': sum(p['aberto'] for p in vencidas),
            'dias_atraso': (dia - date.fromisoformat(desde)).days if desde else 0,
            'parcela_mensal': parcela_na_renda(loan['valor_parcela'], loan['periodicidade'], loan['fonte_pagamento']),
            'parcelas_vincendas': len(vencer), 'data_base': data,
            'criterio_apuracao': 'DATA_DA_CONSULTA',
        })
    return itens


def contrato_de_origem(db, id_cliente, id_emprestimo):
    """Contrato em aberto do cliente, com o saldo devedor: base da renegociação."""
    contrato = next(iter(_linhas(db, 'SELECT * FROM emprestimos WHERE id_emprestimo=? AND id_cliente=?', (id_emprestimo, id_cliente))), None)
    require(contrato, 404, 'CONTRATO_AUSENTE', 'Contrato de origem não encontrado para este cliente.')
    saldo = db.execute('SELECT COALESCE(SUM(valor_total-valor_pago),0) FROM parcelas_emprestimo WHERE id_emprestimo=?', (id_emprestimo,)).fetchone()[0]
    require(saldo > 0, 409, 'CONTRATO_QUITADO', 'O contrato de origem já está quitado.')
    return {**contrato, 'saldo_devedor': saldo}


def registrar_posicoes_core(db, dia, clientes=None):
    ids = clientes or [r['id_cliente'] for r in _linhas(db, 'SELECT id_cliente FROM clientes')]
    for cid in ids:
        db.executemany(
            """INSERT OR IGNORE INTO posicoes_divida
               (id_cliente,chave_contrato_canonica,fonte,data_base,saldo_devedor_nominal,valor_vencido,parcela_mensal)
               VALUES(?,?,'CORE_BANESTES',?,?,?,?)""",
            [(cid, i['chave_contrato_canonica'], dia.isoformat(), i['saldo_devedor_nominal'], i['valor_vencido'], i['parcela_mensal'])
             for i in dividas_core(db, cid, dia)])


def fechar_mes(db, dia):
    """Guarda a posição de todas as dívidas no último dia do mês. É dela que sai o gráfico de evolução."""
    registrar_posicoes_core(db, dia)
    for tabela, fonte in (('obrigacoes_open_finance', 'OPEN_FINANCE'), ('carteira_scr', 'SCR_BACEN')):
        db.execute(
            f"""INSERT OR IGNORE INTO posicoes_divida
                (id_cliente,chave_contrato_canonica,fonte,data_base,saldo_devedor_nominal,valor_vencido,parcela_mensal)
                SELECT id_cliente,chave_contrato_canonica,?,?,saldo_devedor_nominal,valor_vencido,parcela_mensal
                FROM {tabela} WHERE ativo=1""", (fonte, dia.isoformat()))


def marcar_vencidas(db, dia):
    """Parcela que passou do vencimento vira ATRASADA e o contrato, INADIMPLENTE."""
    db.execute("UPDATE parcelas_emprestimo SET status_parcela='ATRASADA' WHERE status_parcela='PENDENTE' AND data_vencimento<?", (dia.isoformat(),))
    db.execute("""UPDATE emprestimos SET status_emprestimo='INADIMPLENTE' WHERE status_emprestimo='APROVADO'
                  AND EXISTS (SELECT 1 FROM parcelas_emprestimo p WHERE p.id_emprestimo=emprestimos.id_emprestimo AND p.status_parcela='ATRASADA')""")
