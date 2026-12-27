"""Bootstrap administrativo; lista fechada, sem uso nos serviços de negócio."""
import importlib
from app.shared.finance import calendar_add,schedule,stamp
from app.infrastructure.persistence.database import PRODUCTS,RULES,canonical,uid,insert

OWNERS = {'operacoes_bancarias': ['instituicoes', 'contas', 'simulacoes_credito', 'contratos_credito', 'parcelas_credito', 'pix_transacoes'], 'consentimentos': ['consentimentos_ofertas', 'consentimentos_ofertas_itens', 'consentimentos_open_finance'], 'motor_credito': ['produtos_credito', 'regras_motor_decisao', 'matriz_fit_produto'], 'painel_dividas': ['pipeline_execucoes', 'datalake_bronze_raw', 'datalake_silver_dividas', 'silver_linhagem_bronze', 'semantic_painel_dividas', 'semantic_evolucao_mensal'], 'ofertas': ['ofertas_eventos'], 'pix': ['pix_destinatarios', 'pix_consultas'], 'fontes_externas': ['snapshots_dividas_fonte'], 'infrastructure': ['schema_migrations', 'demo_sessoes', 'idempotencia_requisicoes', 'trace_eventos', 'audit_evidencias'], 'emprestimos': []}

# Evolução CHG-23: propriedade explícita das oito tabelas novas.
OWNERS['cartoes']=['cartoes_politicas_pix','cartoes_credito','cartoes_simulacoes_pix','cartoes_reservas_pix','cartoes_operacoes_pix','cartoes_parcelas_pix']
OWNERS['motor_credito'].append('motor_reservas_capacidade')
OWNERS['pix'].append('pix_financiamentos_fluxos')

def seedar(db,table,values):
    owner=next((owner for owner,tables in OWNERS.items() if table in tables),None)
    if owner=='infrastructure':
        return insert(db,table,values)
    if owner is None:raise ValueError('Tabela fora do bootstrap aprovado.')
    module=importlib.import_module('app.modules.'+owner+'.seed')
    return module.registrar(db,table,values)

def seed_globals(self, db):
    for key, name, internal in [('BANESTES', 'Banestes', 1), ('SICOOB', 'Banco Sicoob (simulado)', 0)]:
        seedar(db, 'instituicoes', {'instituicao_id': key, 'nome': name, 'interna': internal})
    for key, (name, rate, low, high, requirement, moderate) in PRODUCTS.items():
        seedar(db, 'produtos_credito', dict(produto_id=key, versao='PROD-1', nome=name, taxa_mensal_decimal=rate,
               prazo_min=low, prazo_max=high, valor_min_centavos=10000, valor_max_centavos=100000000,
               requisito_elegibilidade=requirement, permite_moderada=moderate, finalidade='DINHEIRO_NOVO'))
        for profile in ['DEVEDOR', 'BOM_PAGADOR', 'POUPADOR']:
            alert = profile == 'POUPADOR' and key == 'CREDITO_PESSOAL'
            seedar(db, 'matriz_fit_produto', dict(fit_versao='FIT-DEMO-1', perfil=profile, produto_id=key,
                   produto_versao='PROD-1', fit='MEDIO_FIT' if alert else 'ALTO_FIT',
                   motivo='Compare o custo do crédito com sua reserva financeira.' if alert else 'Produto elegível no cenário fictício.'))
    for key, value in RULES.items():
        seedar(db, 'regras_motor_decisao', dict(versao='POL-DEMO-1', chave=key, valor_json=canonical(value),
               unidade='centavos' if 'centavos' in key else ('horas' if 'horas' in key else 'politica'),
               origem_politica='POLITICA_DEMONSTRATIVA_PARAMETRIZAVEL', vigente_desde=stamp()))
    for key, email, name in [('LOJA', 'destino.demo@example.invalid', 'Loja Horizonte Demo'), ('AMIGO', 'amigo.demo@example.invalid', 'Alex Exemplo')]:
        seedar(db, 'pix_destinatarios', dict(destinatario_id=key, chave_ficticia=email, nome_ficticio=name,
               documento_mascarado_ficticio='***.000.000-** (fictício)', instituicao_ficticia='Instituição Demo'))

def seed_session(self, db):
    session = uid()
    today = self.clock()
    seedar(db, 'demo_sessoes', dict(sessao_id=session, criada_em=stamp(), ativa=1, modo=self.mode, seed_versao='SEED-1', revisao_dados=1))
    seeds = [
        ('ACC-01', 'Carlos Devedor', 'DEVEDOR', 400000, 85000, 10000, 1800000, 3000000, 80000, 100000, 45),
        ('ACC-02', 'Mariana Bom Pagador', 'BOM_PAGADOR', 600000, 320000, 800000, 600000, 300000, 40000, 20000, 0),
        ('ACC-03', 'Pedro Poupador', 'POUPADOR', 800000, 550000, 8000000, 400000, 200000, 20000, 12000, 0)]
    for index, (account, name, profile, income, balance, reserve, internal, external, inst_i, inst_e, delay) in enumerate(seeds, 1):
        seedar(db, 'contas', dict(sessao_id=session, conta_id=account, nome_ficticio=name, perfil=profile,
               agencia_ficticia='900', numero_ficticio=f'90000{index}-0', renda_mensal_centavos=income,
               saldo_centavos=balance, reserva_centavos=reserve,
               elegibilidades_json=canonical({x: True for x in ['consignavel', 'clt', 'pf', 'recebivel', 'imovel', 'bem', 'fgts']})))
        for institution, total, payment, prefix in [('BANESTES', internal, inst_i, 'INT'), ('SICOOB', external, inst_e, 'EXT')]:
            contract = uid()
            origin = f'{prefix}-{account}-001'
            n = (total + payment - 1) // payment
            seedar(db, 'contratos_credito', dict(contrato_id=contract, sessao_id=session, conta_id=account,
                   instituicao_id=institution, contrato_origem_id=origin, produto_id='CREDITO_PESSOAL', produto_versao='PROD-1',
                   origem='CORE_BANESTES' if institution == 'BANESTES' else 'BANCO_SICOOB', principal_centavos=total,
                   saldo_devedor_centavos=total, parcela_mensal_centavos=payment, taxa_mensal_decimal='0',
                   custo_total_centavos=total, prazo_meses=n, atraso_dias_scr=delay if institution == 'SICOOB' else 0,
                   contratado_em=stamp(today), atualizado_em=stamp(today), status='ATIVO', correlation_id=uid()))
            for item in schedule(total, '0', n, today, payment):
                seedar(db, 'parcelas_credito', dict(contrato_id=contract, **item))
            for months in range(-5, 1):
                for source in (['CORE_BANESTES'] if institution == 'BANESTES' else ['OPEN_FINANCE', 'SCR_BACEN']):
                    seedar(db, 'snapshots_dividas_fonte', dict(snapshot_id=uid(), sessao_id=session, conta_id=account,
                           fonte=source, instituicao_id=institution, contrato_origem_id=origin,
                           competencia=calendar_add(today, months=months).strftime('%Y-%m'),
                           saldo_centavos=total * (100 - months * 5) // 100, parcela_centavos=payment,
                           atraso_dias=delay if source == 'SCR_BACEN' else 0, atualizado_em=stamp(today)))
    from app.modules.cartoes.seed import ensure_cards
    ensure_cards(db, today, [(r['sessao_id'], r['conta_id']) for r in db.execute('SELECT sessao_id,conta_id FROM contas')])
    return session
