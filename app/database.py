"""Banco SQLite: conexão fechada por operação, transações curtas, carga fictícia e atualização de bancos antigos."""
import shutil
import sqlite3
import threading
from contextlib import contextmanager, closing
from datetime import date, timedelta
from pathlib import Path
from app.nucleo import relogio
from app.nucleo.dividas import registrar_posicoes_core

TABLES = {'enderecos','agencias','clientes','tipos_contas','contas','chaves_pix',
          'transacoes','cartoes_credito','emprestimos','parcelas_emprestimo'}
ALL_TABLES = TABLES | {
    'dados_profissionais','saldos_fgts','modalidades_emprestimo','restituicoes_ir',
    'autorizacoes_servicos_externos','consentimentos_ofertas',
    'obrigacoes_open_finance','carteira_scr','datalake_bronze_raw',
    'datalake_silver_dividas','semantic_painel_dividas','evidencias_painel_dividas',
    'parametros_regras','relogio_demo','avisos_cliente','faturas_cartao','avaliacoes_cliente',
    'posicoes_divida','ofertas','decisoes_oferta','bloqueios_fgts','devolucoes_pix',
}
# Valor PROVISORIO precisa do aval da área indicada em `fonte` antes de virar regra.
PARAMETROS = [
    ('ALERTA_COMPROMETIMENTO', 4000, 'BPS', 'Comprometimento da renda que dispara o alerta', 'NORMA', 'Res. BCB 601, art. 7º, IV'),
    ('GUARDA_EVIDENCIA', 5, 'ANOS', 'Prazo mínimo de guarda dos registros', 'NORMA', 'Res. BCB 601, art. 8º; Res. BCB 602, art. 9º'),
    ('FATURAS_ROTATIVO', 3, 'FATURAS', 'Faturas no rotativo ou parceladas que indicam persistência', 'NORMA', 'Res. BCB 602, art. 6º, parágrafo único, I'),
    ('JANELA_ROTATIVO', 6, 'MESES', 'Período em que as faturas são contadas', 'NORMA', 'Res. BCB 602, art. 6º, parágrafo único, I'),
    ('ATRASO_PERSISTENTE', 90, 'DIAS', 'Dias de saldo vencido que indicam persistência', 'NORMA', 'Res. BCB 602, art. 6º, parágrafo único, II'),
    ('RENOVACAO_AUTORIZACAO', 12, 'MESES', 'Validade da autorização do cliente vulnerável', 'NORMA', 'Res. BCB 602, art. 5º, § 2º'),
    ('AVISO_REVOGACAO', 6, 'MESES', 'Intervalo do aviso sobre o direito de revogar', 'NORMA', 'Res. BCB 602, art. 7º, parágrafo único'),
    ('CARENCIA_PIX', 24, 'HORAS', 'Espera entre autorizar e usar crédito no Pix', 'NORMA', 'Res. BCB 603, art. 15-F'),
    ('MINIMO_EXISTENCIAL', 60_000, 'CENTAVOS', 'Renda livre mínima depois de despesas e parcelas', 'PROVISORIO', 'Decreto 11.567/2023; validar com Riscos e Compliance'),
    ('IDADE_ATENCAO', 60, 'ANOS', 'Idade a partir da qual se verifica fragilidade', 'PROVISORIO', 'A norma cita idade sem fixar número; validar com Compliance'),
    ('VALIDADE_SIMULACAO', 24, 'HORAS', 'Prazo para contratar a partir de uma simulação', 'PROVISORIO', 'Proposta da equipe; validar com GECRE'),
]
# (cliente, contrato, fontes, [(saldo, vencido, parcela) de fev a jun/2027]); None = contrato ainda não existia.
HISTORICO_EXTERNO = [
    (1, 'SICOOB-FIN-001', ('OPEN_FINANCE', 'SCR_BACEN'), [(1_675_000, 0, 95_000), (1_580_000, 0, 95_000), (1_485_000, 0, 95_000), (1_390_000, 0, 95_000), (1_295_000, 0, 95_000)]),
    (1, 'SICOOB-CC-002', ('OPEN_FINANCE',), [(90_000, 0, 15_000), (110_000, 0, 20_000), (130_000, 0, 30_000), (150_000, 0, 35_000), (175_000, 60_000, 45_000)]),
    (1, 'SICOOB-CE-003', ('OPEN_FINANCE',), [None, None, (30_000, 0, 10_000), (55_000, 0, 15_000), (78_000, 25_000, 25_000)]),
    (1, 'FINANCEIRA-CP-004', ('SCR_BACEN',), [(225_000, 0, 25_000), (200_000, 0, 25_000), (175_000, 0, 25_000), (175_000, 25_000, 25_000), (150_000, 50_000, 25_000)]),
    (2, 'SICOOB-CARTAO-201', ('OPEN_FINANCE', 'SCR_BACEN'), [(320_000, 0, 40_000), (280_000, 0, 40_000), (240_000, 0, 40_000), (200_000, 0, 40_000), (160_000, 0, 40_000)]),
    (2, 'CONSORCIO-202', ('SCR_BACEN',), [(320_000, 0, 20_000), (300_000, 0, 20_000), (280_000, 0, 20_000), (260_000, 0, 20_000), (240_000, 0, 20_000)]),
    (3, 'SICOOB-CARTAO-301', ('OPEN_FINANCE', 'SCR_BACEN'), [(28_000, 0, 28_000), (41_000, 0, 41_000), (35_000, 0, 35_000), (30_000, 0, 30_000), (32_000, 0, 32_000)]),
]
FECHAMENTOS = [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30), date(2027, 5, 31), date(2027, 6, 30)]
VENCIDO_DESDE = {'SICOOB-CC-002': '2027-06-10', 'SICOOB-CE-003': '2027-06-20', 'FINANCEIRA-CP-004': '2027-05-17'}
OPEN_FINANCE_SEED = [
    (1, 1, 'SICOOB-FIN-001', 'SICOOB', 'OPERACAO_CREDITO', 'FINANCIAMENTO_VEICULOS_BENS', 1_200_000, 1_200_000, 0, 95_000, 14, '2027-07-01', 1),
    (2, 1, 'SICOOB-CC-002', 'SICOOB', 'CARTAO_POS_PAGO', 'CARTAO_CREDITO', 180_000, 120_000, 60_000, 45_000, 4, '2027-07-01', 1),
    (3, 1, 'SICOOB-CE-003', 'SICOOB', 'CHEQUE_ESPECIAL', 'CHEQUE_ESPECIAL', 80_000, 0, 80_000, 25_000, 0, '2027-07-01', 1),
    (4, 2, 'SICOOB-CARTAO-201', 'SICOOB', 'CARTAO_POS_PAGO', 'CARTAO_CREDITO', 120_000, 120_000, 0, 40_000, 3, '2027-07-01', 1),
    (5, 3, 'SICOOB-CARTAO-301', 'SICOOB', 'CARTAO_POS_PAGO', 'CARTAO_CREDITO', 32_000, 32_000, 0, 32_000, 1, '2027-07-01', 1),
]
SCR_SEED = [
    (1, 1, 'SICOOB-FIN-001', 'SICOOB', 'OPERACAO_CREDITO', 'FINANCIAMENTO_VEICULOS_BENS', 1_295_000, 1_295_000, 0, 0, 95_000, 15, '2027-06-30', 1),
    (2, 1, 'FINANCEIRA-CP-004', 'FINANCEIRA_ALPHA_DEMO', 'OPERACAO_CREDITO', 'CREDITO_PESSOAL', 150_000, 100_000, 50_000, 45, 25_000, 4, '2027-06-30', 1),
    (3, 2, 'SICOOB-CARTAO-201', 'SICOOB', 'CARTAO_POS_PAGO', 'CARTAO_CREDITO', 160_000, 160_000, 0, 0, 40_000, 4, '2027-06-30', 1),
    (4, 2, 'CONSORCIO-202', 'BANCO_PARCEIRO_DEMO', 'OUTROS_CREDITOS', 'FINANCIAMENTO_VEICULOS_BENS', 240_000, 240_000, 0, 0, 20_000, 12, '2027-06-30', 1),
    (5, 3, 'SICOOB-CARTAO-301', 'SICOOB', 'CARTAO_POS_PAGO', 'CARTAO_CREDITO', 32_000, 32_000, 0, 0, 32_000, 1, '2027-06-30', 1),
]
MODALITIES = [
    (1, 'CONSIGNADO', 'Consignado', 'Desconto em folha ou benefício previdenciário', 1, 1),
    (2, 'EMPRESTIMO_CLT', 'Empréstimo CLT', 'Crédito consignado para trabalhadores CLT', 2, 1),
    (3, 'CREDITO_PESSOAL', 'Crédito Pessoal', 'Crédito sem garantia com contratação rápida', 3, 1),
    (4, 'ANTECIPACAO_CREDITO', 'Antecipação de Crédito', 'Antecipação de recebíveis (13º / IR)', 4, 1),
    (5, 'CREDITO_IMOBILIARIO', 'Crédito Imobiliário', 'Financiamento com garantia de imóvel', 5, 1),
    (6, 'FINANCIAMENTO_VEICULOS_BENS', 'Financiamento de Veículos/Bens', 'Aquisição de veículos ou bens duráveis', 6, 1),
    (7, 'SAQUE_FGTS', 'Saque FGTS', 'Antecipação do Saque-Aniversário FGTS', 7, 1),
    # Fora do catálogo do app (ativa=0), mas aceitas em contratos dos Squads 2 e 5.
    (8, 'RENEGOCIACAO', 'Renegociação', 'Novas condições para uma dívida que já existe', 8, 0),
    (9, 'CREDITO_NO_PIX', 'Crédito no Pix', 'Pix pago com cartão de crédito', 9, 0),
]


def stamp():
    """Data e hora de negócio (relógio simulado). Hora real da gravação: relogio.agora_real()."""
    return relogio.agora_iso()


def one(db, sql, args=()):
    result = db.execute(sql,args).fetchone()
    return dict(result) if result else None


def many(db, sql, args=()):
    return [dict(r) for r in db.execute(sql,args)]


def check_schema(db):
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return TABLES.issubset(tables)


class Database:
    def __init__(self, path, backup_path=None, cenarios=False):
        self.path = Path(path)
        self.cenarios = cenarios
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lock = threading.RLock()
        self.backup_path = Path(backup_path) if backup_path else None
        schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        relogio.definir(0)
        self.migrate(schema)
        with self.connect() as db:
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if not tables:
                db.executescript(schema)
                self.seed(db)
            elif not check_schema(db):
                raise RuntimeError('Banco legado incompatível com o simulador. Não foi apagado nem migrado. Use um caminho novo ou a reconstrução local autorizada.')
            else:
                db.executescript(schema)
                self.seed_modalities(db)
                self.seed_external_debts(db)
                relogio.definir(one(db,'SELECT offset_horas FROM relogio_demo WHERE id=1')['offset_horas'])
            self.seed_scenarios(db)
        if self.backup_path and self.backup_path.exists():
            with closing(sqlite3.connect(f'{self.backup_path.resolve().as_uri()}?mode=ro',uri=True)) as db:
                if not check_schema(db):
                    raise RuntimeError('Backup legado incompatível com o simulador. Escolha outro destino.')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path,timeout=5)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @contextmanager
    def transaction(self):
        with self.lock, self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            yield db

    def migrate(self, schema):
        """Leva um banco antigo ao desenho do schema.sql sem perder linhas. Guarda uma cópia antes de mexer."""
        with closing(sqlite3.connect(self.path,timeout=5,isolation_level=None)) as db, closing(sqlite3.connect(':memory:')) as modelo:
            query = "SELECT name,sql FROM sqlite_master WHERE type='table'"
            atual = dict(db.execute(query))
            if not check_schema(db):
                return
            modelo.executescript(schema)
            # Tabela já renomeada guarda o nome entre aspas; isso não conta como diferença.
            mudou = {n: sql for n, sql in modelo.execute(query) if n in atual and atual[n].replace(f'"{n}"', n, 1) != sql}
            if not mudou:
                return
            versao = db.execute('PRAGMA user_version').fetchone()[0]
            copia = self.path.with_name(f'{self.path.stem}.antes-da-atualizacao-v{versao}.db')
            if not copia.exists():
                shutil.copy2(self.path, copia)
            db.execute('PRAGMA foreign_keys=OFF')
            db.execute('PRAGMA legacy_alter_table=ON')
            db.execute('BEGIN IMMEDIATE')
            try:
                for (gatilho,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
                    db.execute(f'DROP TRIGGER "{gatilho}"')
                for nome, sql in mudou.items():
                    antigas = {r[1] for r in db.execute(f'PRAGMA table_info({nome})')}
                    colunas = ','.join(r[1] for r in modelo.execute(f'PRAGMA table_info({nome})') if r[1] in antigas)
                    db.execute(sql.replace(nome, f'nova_{nome}', 1))
                    db.execute(f'INSERT INTO nova_{nome}({colunas}) SELECT {colunas} FROM {nome}')
                    db.execute(f'DROP TABLE {nome}')
                    db.execute(f'ALTER TABLE nova_{nome} RENAME TO {nome}')
                if db.execute('PRAGMA foreign_key_check').fetchall():
                    raise RuntimeError('A atualização deixaria vínculos quebrados; o banco ficou como estava.')
                db.execute('COMMIT')
            except BaseException:
                db.execute('ROLLBACK')
                raise

    def seed_modalities(self, db):
        db.executemany(
            'INSERT OR IGNORE INTO modalidades_emprestimo VALUES(?,?,?,?,?,?)',
            MODALITIES,
        )
        db.executemany(
            'INSERT OR IGNORE INTO parametros_regras(codigo,valor,unidade,descricao,situacao,fonte) VALUES(?,?,?,?,?,?)',
            PARAMETROS,
        )
        db.execute('INSERT OR IGNORE INTO relogio_demo VALUES(1,0)')

    def seed_external_debts(self, db):
        existing_clients = {r[0] for r in db.execute('SELECT id_cliente FROM clientes')}
        if not existing_clients:
            return
        if db.execute('SELECT COUNT(*) FROM obrigacoes_open_finance').fetchone()[0] == 0:
            db.executemany(
                'INSERT OR IGNORE INTO obrigacoes_open_finance(id_obrigacao_of,id_cliente,chave_contrato_canonica,instituicao,tipo_obrigacao,codigo_modalidade,saldo_devedor_nominal,valor_vincendo,valor_vencido,parcela_mensal,parcelas_vincendas,data_posicao,ativo) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                [row for row in OPEN_FINANCE_SEED if row[1] in existing_clients],
            )
        if db.execute('SELECT COUNT(*) FROM carteira_scr').fetchone()[0] == 0:
            db.executemany(
                'INSERT OR IGNORE INTO carteira_scr(id_registro_scr,id_cliente,chave_contrato_canonica,instituicao,tipo_obrigacao,codigo_modalidade,saldo_devedor_nominal,valor_vincendo,valor_vencido,dias_atraso,parcela_mensal,parcelas_vincendas,data_base,ativo) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                [row for row in SCR_SEED if row[1] in existing_clients],
            )
        for chave, desde in VENCIDO_DESDE.items():
            for tabela in ('obrigacoes_open_finance', 'carteira_scr'):
                db.execute(f'UPDATE {tabela} SET vencido_desde=? WHERE chave_contrato_canonica=? AND vencido_desde IS NULL AND valor_vencido>0', (desde, chave))
        if db.execute('SELECT COUNT(*) FROM posicoes_divida').fetchone()[0] == 0:
            for cid, chave, fontes, meses in HISTORICO_EXTERNO:
                if cid not in existing_clients:
                    continue
                for dia, posicao in zip(FECHAMENTOS, meses):
                    for fonte in fontes if posicao else ():
                        db.execute(
                            'INSERT INTO posicoes_divida(id_cliente,chave_contrato_canonica,fonte,data_base,saldo_devedor_nominal,valor_vencido,parcela_mensal) VALUES(?,?,?,?,?,?,?)',
                            (cid, chave, fonte, dia.isoformat(), *posicao))
            for dia in FECHAMENTOS:
                registrar_posicoes_core(db, dia)

    def seed_scenarios(self, db):
        """Clientes de teste 101 a 112, ligados por BANESTES_CENARIOS=1."""
        if self.cenarios and not one(db, 'SELECT 1 FROM clientes WHERE id_cliente=101'):
            from app.nucleo.cenarios import carregar
            carregar(self, db)

    def seed(self, db):
        now = relogio.BASE
        self.seed_modalities(db)

        def days_ago(days):
            return (now - timedelta(days=days)).isoformat().replace('+00:00', 'Z')

        opened = days_ago(150)
        db.execute("INSERT INTO enderecos VALUES(1,'Rua da Demonstração','0',NULL,'Bairro Fictício','Cidade Demo','ES','00000000',?)",(opened,))
        db.executemany('INSERT INTO tipos_contas VALUES(?,?,?,?,?)',[(1,'CORRENTE','Conta corrente',0,0),(2,'POUPANCA','Poupança',0,1)])
        db.execute("INSERT INTO agencias VALUES(1,1,'900','Agência demonstrativa','ATIVA',?)",(opened,))
        for i, name in [(1, 'Carlos Devedor'), (2, 'Mariana Boa Pagadora'), (3, 'Pedro Poupador')]:
            db.execute("INSERT INTO clientes(id_cliente,id_endereco,nome_completo,cpf,email,telefone,data_nascimento,status_cadastro,criado_em) VALUES(?,1,?,?,?,NULL,?,'ATIVO',?)",
                       (i,name,f'{i:011}',f'cliente{i}@example.invalid','2000-01-01',opened))

        db.executemany(
            "INSERT INTO dados_profissionais(id_dado_profissional,id_cliente,tipo_vinculo,empresa_orgao,cargo_ocupacao,salario_mensal,banco_recebimento_salario,data_admissao,atualizado_em) VALUES(?,?,?,?,?,?,?,?,?)",
            [
                (1, 1, 'CLT_PRIVADO', 'Transportadora Horizonte Demo Ltda', 'Analista de Logística', 400_000, 'BANESTES', '2022-03-10', opened),
                (2, 2, 'CLT_PUBLICO', 'Banestes Demo S.A.', 'Analista Bancária', 600_000, 'BANESTES', '2019-08-01', opened),
                (3, 3, 'SERVIDOR_ESTATUTARIO', 'Secretaria Estadual Demo', 'Auditor Fiscal Demo', 800_000, 'OUTRO_BANCO', '2016-05-15', opened),
            ],
        )
        db.executemany(
            "INSERT INTO saldos_fgts VALUES(?,?,?,?,?,?)",
            [
                (1, 1, 450_000, 450_000, 1, opened),
                (2, 2, 1_800_000, 1_800_000, 1, opened),
            ],
        )
        db.executemany(
            "INSERT INTO restituicoes_ir VALUES(?,?,?,?,?,?,?,?)",
            [
                (1, 1, 2027, 120_000, 'SICOOB', 'A_RECEBER', '2027-08-31', opened),
                (2, 2, 2027, 250_000, 'BANESTES', 'A_RECEBER', '2027-09-30', opened),
                (3, 3, 2027, 380_000, 'BANESTES', 'A_RECEBER', '2027-07-31', opened),
            ],
        )

        # O saldo parte do depósito e evolui pelos mesmos lançamentos do extrato.
        for account, client, kind, opening in [
            (1, 1, 1, 70_000), (2, 1, 2, 50_000),
            (3, 2, 1, 200_000), (4, 3, 2, 5_000_000),
        ]:
            db.execute("INSERT INTO contas(id_conta,id_cliente,id_agencia,id_tipo_conta,numero_conta,saldo_atual,status_conta,aberta_em) VALUES(?,?,1,?,?,?,'ATIVA',?)",
                       (account, client, kind, f'90000{account}-0', opening, opened))
            self.ledger(db, account, 'DEPOSITO', 'CREDITO', opening, opening, occurred=opened)

        for i,account,email in [(1,1,'carlos.demo@example.invalid'),(2,3,'mariana.demo@example.invalid'),(3,4,'pedro.demo@example.invalid')]:
            db.execute("INSERT INTO chaves_pix VALUES(?,?,'EMAIL',?,1,?)",(i,account,email,stamp()))
        db.executemany("INSERT INTO cartoes_credito VALUES(?,?,?,'VISA',?,?,'ATIVO',?)",[(1,1,'1001',300000,300000,stamp()),(2,3,'3003',500000,500000,stamp()),(3,2,'2002',400000,400000,stamp())])

        # Parcelas a cada 30 dias. A primeira de Carlos venceu há 10 dias, Mariana quitou há 31.
        for loan, client, account, status, age in [
            (1, 1, 1, 'INADIMPLENTE', 40),
            (2, 2, 3, 'QUITADO', 120),
        ]:
            issued = days_ago(age)
            db.execute("INSERT INTO emprestimos(id_emprestimo,id_cliente,id_conta_destino,codigo_modalidade,valor_solicitado,valor_liberado,taxa_juros_mensal,quantidade_parcelas,valor_parcela,status_emprestimo,contratado_em) VALUES(?,?,?,'CREDITO_PESSOAL',30000,30000,0,3,10000,?,?)",
                       (loan, client, account, status, issued))
            balance = one(db, 'SELECT saldo_atual FROM contas WHERE id_conta=?', (account,))['saldo_atual'] + 30_000
            self.ledger(db, account, 'EMPRESTIMO_CREDITO', 'CREDITO', 30_000, balance, occurred=issued)
            for number in range(1, 4):
                days_overdue = age - 30 * number
                due = (now.date() - timedelta(days=days_overdue)).isoformat()
                paid_at = days_ago(days_overdue + 1) if status == 'QUITADO' else None
                situation = 'ATRASADA' if days_overdue > 0 else 'PENDENTE'
                if paid_at:
                    situation = 'PAGA'
                    balance -= 10_000
                    self.ledger(db, account, 'PAGAMENTO_PARCELA', 'DEBITO', 10_000, balance, occurred=paid_at)
                db.execute("""INSERT INTO parcelas_emprestimo
                    (id_emprestimo,numero_parcela,data_vencimento,valor_principal,valor_juros,
                     valor_total,valor_pago,pago_em,status_parcela)
                    VALUES(?,?,?,10000,0,10000,?,?,?)""",
                    (loan, number, due, 10_000 if paid_at else 0, paid_at, situation))
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?', (balance, account))
        # Por último: o histórico mensal lê os contratos gravados acima.
        self.seed_external_debts(db)

    def ledger(self, db, account, operation, nature, value, balance, e2e=None, key=None, *, occurred=None):
        cursor = db.execute("INSERT INTO transacoes(id_conta,tipo_operacao,natureza,valor,saldo_apos_operacao,codigo_e2e_pix,chave_pix_contraparte,descricao,status_transacao,ocorrida_em) VALUES(?,?,?,?,?,?,?,?, 'CONCLUIDA',?)",
                            (account,operation,nature,value,balance,e2e,key,operation.replace('_',' ').capitalize()+' demonstrativo',occurred or stamp()))
        return one(db,'SELECT * FROM transacoes WHERE id_transacao=?',(cursor.lastrowid,))

    def reset(self):
        """Volta à carga inicial em uma transação só. Tabelas criadas pelos squads fora do schema não são tocadas."""
        with self.transaction() as db:
            db.execute('PRAGMA defer_foreign_keys=ON')
            travas = many(db, "SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE '%_no_delete'")
            for trava in travas:
                db.execute(f"DROP TRIGGER {trava['name']}")
            for table in sorted(ALL_TABLES):
                db.execute(f'DELETE FROM {table}')
            for trava in travas:
                db.execute(trava['sql'])
            relogio.definir(0)
            self.seed(db)
            self.seed_scenarios(db)

    def backup(self):
        if not self.backup_path:return
        self.backup_path.parent.mkdir(parents=True,exist_ok=True)
        temporary = self.backup_path.with_suffix('.tmp')
        with self.lock, self.connect() as source, closing(sqlite3.connect(temporary)) as target:
            source.backup(target)
        temporary.replace(self.backup_path)
