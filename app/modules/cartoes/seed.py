"""Bootstrap do owner Cartões; limites não equivalem a aprovação de risco."""
from app.infrastructure.persistence.database import insert, uid
from app.shared.finance import stamp


def ensure_cards(db, today, accounts):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='cartoes_credito'").fetchone():
        return
    policy = 'CARTAO-PIX-DEMO-1'
    if not db.execute('SELECT 1 FROM cartoes_politicas_pix WHERE versao=?', (policy,)).fetchone():
        insert(db, 'cartoes_politicas_pix', dict(versao=policy, taxa_uma_parcela_decimal='0',
            taxa_parcelada_decimal='0.02', prazo_min=1, prazo_max=12, valor_min_centavos=1,
            validade_simulacao_segundos=600, dia_fechamento=5, dia_vencimento=10,
            metodo='PRICE', criada_em=stamp(today)))
    for session, identifier in accounts:
        if not db.execute('SELECT 1 FROM cartoes_credito WHERE sessao_id=? AND conta_id=?', (session, identifier)).fetchone():
            insert(db, 'cartoes_credito', dict(cartao_id=uid(), sessao_id=session, conta_id=identifier,
                alias_ficticio='Cartão Demo', final_ficticio={'ACC-01':'1001','ACC-02':'2002','ACC-03':'3003'}[identifier],
                limite_total_centavos={'ACC-01':100000,'ACC-02':600000,'ACC-03':1000000}[identifier],
                status='ATIVO', politica_versao=policy, versao=1, criado_em=stamp(today), atualizado_em=stamp(today)))


def registrar(db, table, values):
    return insert(db, table, values)
