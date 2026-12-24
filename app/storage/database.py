import hashlib
import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from app.finance import calendar_add, schedule, stamp, utcnow

PRODUCTS = {
    'CONSIGNADO': ('Consignado', '.012', 6, 60, 'consignavel', 1),
    'EMPRESTIMO_CLT': ('Empréstimo CLT', '.018', 6, 48, 'clt', 0),
    'CREDITO_PESSOAL': ('Crédito pessoal', '.03', 3, 36, 'pf', 0),
    'ANTECIPACAO_CREDITO': ('Antecipação de crédito', '.015', 1, 12, 'recebivel', 0),
    'CREDITO_IMOBILIARIO': ('Crédito imobiliário', '.008', 12, 120, 'imovel', 0),
    'FINANCIAMENTO_VEICULOS_BENS': ('Financiamento de Veículos/Bens', '.014', 6, 60, 'bem', 0),
    'SAQUE_FGTS': ('Saque FGTS', '.01', 1, 12, 'fgts', 1),
}
RULES = {'limite_saudavel_pct': 30, 'limite_vulneravel_pct': 35, 'minimo_existencial_centavos': 60000,
         'atraso_scr_dias': 30, 'vedacao_dinheiro_novo_vulneravel': True,
         'carencia_pix_referencia_horas': 24, 'carencia_pix_demo_horas': 0, 'validade_simulacao_segundos': 600}


def uid():
    return str(uuid4())


def canonical(value):
    from decimal import Decimal
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False,
                      default=lambda x: format(x, 'f') if isinstance(x, Decimal) else str(x))


def insert(db, table, values):
    columns = ','.join(values)
    db.execute(f'INSERT INTO {table} ({columns}) VALUES ({",".join("?" for _ in values)})', tuple(values.values()))


def row(db, sql, args=()):
    value = db.execute(sql, args).fetchone()
    return dict(value) if value else None


def rows(db, sql, args=()):
    return [dict(r) for r in db.execute(sql, args)]


class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()


class Store:
    def __init__(self, path, mode='DEMONSTRACAO', clock=utcnow, backup_path=None):
        self.path = str(path)
        self.clock = clock
        self.mode = mode
        self.lock = threading.RLock()
        self.backup_path = Path(backup_path) if backup_path else None
        self.backup_status = 'NAO_CONFIGURADO'
        self.last_backup = None
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='schema_migrations'").fetchone():
                db.executescript(schema)
                insert(db, 'schema_migrations', {'versao': 1, 'aplicada_em': stamp(), 'checksum_sha256': hashlib.sha256(schema.encode()).hexdigest()})
                self.seed_globals(db)
            if not db.execute('SELECT 1 FROM demo_sessoes WHERE ativa=1').fetchone():
                self.seed_session(db)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5, factory=ClosingConnection)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=5000')
        return db

    @contextmanager
    def transaction(self):
        with self.lock:
            db = self.connect()
            try:
                db.execute('BEGIN IMMEDIATE')
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise
            finally:
                db.close()

    def active(self):
        with self.connect() as db:
            return row(db, 'SELECT * FROM demo_sessoes WHERE ativa=1')

    def rules(self, db):
        version = db.execute('SELECT versao FROM regras_motor_decisao ORDER BY vigente_desde DESC,versao DESC LIMIT 1').fetchone()[0]
        return version, {r['chave']: json.loads(r['valor_json']) for r in rows(db, 'SELECT * FROM regras_motor_decisao WHERE versao=?', (version,))}

    def backup(self):
        if not self.backup_path:
            return
        try:
            self.backup_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.backup_path.with_suffix('.tmp')
            with self.lock, self.connect() as source, sqlite3.connect(temporary, factory=ClosingConnection) as target:
                source.backup(target)
            temporary.replace(self.backup_path)
            self.last_backup, self.backup_status = stamp(), 'SALVO'
        except (OSError, sqlite3.Error):
            self.backup_status = 'FALHOU'

    def seed_globals(self, db):
        for key, name, internal in [('BANESTES', 'Banestes', 1), ('SICOOB', 'Banco Sicoob (simulado)', 0)]:
            insert(db, 'instituicoes', {'instituicao_id': key, 'nome': name, 'interna': internal})
        for key, (name, rate, low, high, requirement, moderate) in PRODUCTS.items():
            insert(db, 'produtos_credito', dict(produto_id=key, versao='PROD-1', nome=name, taxa_mensal_decimal=rate,
                   prazo_min=low, prazo_max=high, valor_min_centavos=10000, valor_max_centavos=100000000,
                   requisito_elegibilidade=requirement, permite_moderada=moderate, finalidade='DINHEIRO_NOVO'))
            for profile in ['DEVEDOR', 'BOM_PAGADOR', 'POUPADOR']:
                alert = profile == 'POUPADOR' and key == 'CREDITO_PESSOAL'
                insert(db, 'matriz_fit_produto', dict(fit_versao='FIT-DEMO-1', perfil=profile, produto_id=key,
                       produto_versao='PROD-1', fit='MEDIO_FIT' if alert else 'ALTO_FIT',
                       motivo='Compare o custo do crédito com sua reserva financeira.' if alert else 'Produto elegível no cenário fictício.'))
        for key, value in RULES.items():
            insert(db, 'regras_motor_decisao', dict(versao='POL-DEMO-1', chave=key, valor_json=canonical(value),
                   unidade='centavos' if 'centavos' in key else ('horas' if 'horas' in key else 'politica'),
                   origem_politica='POLITICA_DEMONSTRATIVA_PARAMETRIZAVEL', vigente_desde=stamp()))
        for key, email, name in [('LOJA', 'destino.demo@example.invalid', 'Loja Horizonte Demo'), ('AMIGO', 'amigo.demo@example.invalid', 'Alex Exemplo')]:
            insert(db, 'pix_destinatarios', dict(destinatario_id=key, chave_ficticia=email, nome_ficticio=name,
                   documento_mascarado_ficticio='***.000.000-** (fictício)', instituicao_ficticia='Instituição Demo'))

    def seed_session(self, db):
        session = uid()
        today = self.clock()
        insert(db, 'demo_sessoes', dict(sessao_id=session, criada_em=stamp(), ativa=1, modo=self.mode, seed_versao='SEED-1', revisao_dados=1))
        seeds = [
            ('ACC-01', 'Carlos Devedor', 'DEVEDOR', 400000, 85000, 10000, 1800000, 3000000, 80000, 100000, 45),
            ('ACC-02', 'Mariana Bom Pagador', 'BOM_PAGADOR', 600000, 320000, 800000, 600000, 300000, 40000, 20000, 0),
            ('ACC-03', 'Pedro Poupador', 'POUPADOR', 800000, 550000, 8000000, 400000, 200000, 20000, 12000, 0)]
        for index, (account, name, profile, income, balance, reserve, internal, external, inst_i, inst_e, delay) in enumerate(seeds, 1):
            insert(db, 'contas', dict(sessao_id=session, conta_id=account, nome_ficticio=name, perfil=profile,
                   agencia_ficticia='900', numero_ficticio=f'90000{index}-0', renda_mensal_centavos=income,
                   saldo_centavos=balance, reserva_centavos=reserve,
                   elegibilidades_json=canonical({x: True for x in ['consignavel', 'clt', 'pf', 'recebivel', 'imovel', 'bem', 'fgts']})))
            for institution, total, payment, prefix in [('BANESTES', internal, inst_i, 'INT'), ('SICOOB', external, inst_e, 'EXT')]:
                contract = uid()
                origin = f'{prefix}-{account}-001'
                n = (total + payment - 1) // payment
                insert(db, 'contratos_credito', dict(contrato_id=contract, sessao_id=session, conta_id=account,
                       instituicao_id=institution, contrato_origem_id=origin, produto_id='CREDITO_PESSOAL', produto_versao='PROD-1',
                       origem='CORE_BANESTES' if institution == 'BANESTES' else 'BANCO_SICOOB', principal_centavos=total,
                       saldo_devedor_centavos=total, parcela_mensal_centavos=payment, taxa_mensal_decimal='0',
                       custo_total_centavos=total, prazo_meses=n, atraso_dias_scr=delay if institution == 'SICOOB' else 0,
                       contratado_em=stamp(today), atualizado_em=stamp(today), status='ATIVO', correlation_id=uid()))
                for item in schedule(total, '0', n, today, payment):
                    insert(db, 'parcelas_credito', dict(contrato_id=contract, **item))
                for months in range(-5, 1):
                    for source in (['CORE_BANESTES'] if institution == 'BANESTES' else ['OPEN_FINANCE', 'SCR_BACEN']):
                        insert(db, 'snapshots_dividas_fonte', dict(snapshot_id=uid(), sessao_id=session, conta_id=account,
                               fonte=source, instituicao_id=institution, contrato_origem_id=origin,
                               competencia=calendar_add(today, months=months).strftime('%Y-%m'),
                               saldo_centavos=total * (100 - months * 5) // 100, parcela_centavos=payment,
                               atraso_dias=delay if source == 'SCR_BACEN' else 0, atualizado_em=stamp(today)))
        return session
