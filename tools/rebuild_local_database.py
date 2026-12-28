"""Reconstrução CHG-30 explicitamente aprovada, restrita ao banco local da demo."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def rebuild():
    directory=ROOT/'runtime'
    if directory.resolve()!=directory:raise RuntimeError('Diretório runtime redirecionado; exclusão cancelada.')
    target=directory/'simulador.db'
    files=[Path(str(target)+suffix) for suffix in ('','-wal','-shm','-journal')]
    for file in files:
        if file.is_symlink() or file.resolve().parent!=directory:raise RuntimeError('Alvo fora do runtime; exclusão cancelada.')
    import socket
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1',8000))==0:raise RuntimeError('Pare o servidor na porta 8000 antes de reconstruir.')
    for file in files:file.unlink(missing_ok=True)
    from app.database import Database,ALL_TABLES
    database=Database(target)
    with database.connect() as db:
        actual={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert actual==ALL_TABLES
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    print('Banco local recriado: todas as tabelas, seeds fictícios, integridade e FKs válidas.')


if __name__=='__main__':rebuild()
