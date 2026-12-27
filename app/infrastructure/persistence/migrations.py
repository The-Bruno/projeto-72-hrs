"""Migrações administrativas atômicas; nunca reescrevem a versão inicial."""
import hashlib
import sqlite3
from pathlib import Path

from app.infrastructure.persistence.database import insert, stamp, ClosingConnection


def statements(script):
    pending = ''
    for line in script.splitlines(True):
        pending += line
        if sqlite3.complete_statement(pending):
            yield pending
            pending = ''
    if pending.strip() and not all(line.lstrip().startswith('--') for line in pending.splitlines()):
        raise ValueError('Migração SQL incompleta')


def migrate(store):
    from app.modules.pix.catalog import DEFAULT_RECIPIENT
    from app.modules.cartoes.seed import ensure_cards
    scripts = [(2, 'CHG-22: catálogo CNPJ sintético v1'),
               (3, Path(__file__).with_name('migrations_sql').joinpath('003_cartao_pix.sql').read_text(encoding='utf-8')),
               (4, Path(__file__).with_name('migrations_sql').joinpath('004_silver_instrumentos.sql').read_text(encoding='utf-8')),
               (5, Path(__file__).with_name('migrations_sql').joinpath('005_catalogo_cnpj.sql').read_text(encoding='utf-8')),
               (6, Path(__file__).with_name('migrations_sql').joinpath('006_audit_marcos.sql').read_text(encoding='utf-8'))]
    with store.connect() as source:
        versions = {r['versao']: r['checksum_sha256'] for r in source.execute('SELECT * FROM schema_migrations')}
    pending = [(version, sql) for version, sql in scripts if version not in versions]
    for version, sql in scripts:
        if version in versions and versions[version] != hashlib.sha256(sql.encode()).hexdigest():
            raise RuntimeError(f'Checksum divergente da migração {version}')
    if not pending:
        return
    # Backup SQLite consistente antes da primeira alteração, inclusive em banco antigo.
    backup = Path(store.path).with_suffix(f'.before-v{pending[0][0]}.sqlite3')
    with store.connect() as source, sqlite3.connect(backup, factory=ClosingConnection) as target:
        source.backup(target)
    with store.transaction() as db:
        columns = 'pix_id,sessao_id,conta_id,consulta_id,forma_pagamento,valor_centavos,valor_recebido_centavos,contrato_id,criada_em,correlation_id'
        old_pix = [tuple(r) for r in db.execute(f'SELECT {columns} FROM pix_transacoes ORDER BY pix_id')]
        audit = [tuple(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY evidencia_id')]
        silver = [tuple(r) for r in db.execute('SELECT * FROM datalake_silver_dividas ORDER BY silver_id')]
        lineage = [tuple(r) for r in db.execute('SELECT * FROM silver_linhagem_bronze ORDER BY silver_id,bronze_id,caminho_json')]
        for version, sql in pending:
            if version == 2:
                # Congelada tal como foi aplicada pelo servidor com reload nesta evolução.
                insert(db, 'pix_destinatarios', dict(DEFAULT_RECIPIENT,chave_ficticia='78429163000108'))
            else:
                for statement in statements(sql):
                    db.execute(statement)
                if version==3:ensure_cards(db, store.clock(), [(r['sessao_id'], r['conta_id']) for r in db.execute('SELECT sessao_id,conta_id FROM contas')])
            insert(db, 'schema_migrations', dict(versao=version, aplicada_em=stamp(store.clock()),
                checksum_sha256=hashlib.sha256(sql.encode()).hexdigest()))
        columns = 'pix_id,sessao_id,conta_id,consulta_id,forma_pagamento,valor_centavos,valor_recebido_centavos,contrato_id,criada_em,correlation_id'
        if old_pix != [tuple(r) for r in db.execute(f'SELECT {columns} FROM pix_transacoes ORDER BY pix_id')]:
            raise RuntimeError('Migração alterou pagamentos históricos')
        if audit != [tuple(r) for r in db.execute('SELECT * FROM audit_evidencias ORDER BY evidencia_id')]:
            raise RuntimeError('Migração alterou evidências históricas')
        if silver != [tuple(r) for r in db.execute('SELECT * FROM datalake_silver_dividas ORDER BY silver_id')]:
            raise RuntimeError('Migração alterou dados Silver históricos')
        if lineage != [tuple(r) for r in db.execute('SELECT * FROM silver_linhagem_bronze ORDER BY silver_id,bronze_id,caminho_json')]:
            raise RuntimeError('Migração alterou linhagem histórica')
        if db.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Migração violou integridade referencial')
