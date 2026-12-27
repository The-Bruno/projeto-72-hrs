import hashlib
import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from app.shared.finance import calendar_add, schedule, stamp, utcnow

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
        from app.infrastructure.persistence.migrations import migrate
        migrate(self)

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

    def seed_globals(self,db):
        from app.infrastructure.persistence.bootstrap import seed_globals
        return seed_globals(self,db)

    def seed_session(self,db):
        from app.infrastructure.persistence.bootstrap import seed_session
        return seed_session(self,db)
