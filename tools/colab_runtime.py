"""Backup opcional, prontidão do servidor e túnel público Cloudflare usados no Colab."""
import os
import re
import subprocess
import threading
from contextlib import closing
from pathlib import Path
import sqlite3
import time
from urllib.request import urlopen, urlretrieve


def configurar_banco(local_db, persistir_no_drive=False, drive_root='/content/drive'):
    local_db = Path(local_db)
    local_db.parent.mkdir(parents=True, exist_ok=True)
    backup_db = None
    if persistir_no_drive:
        from google.colab import drive
        drive.mount(str(drive_root))
        backup_db = Path(drive_root) / 'MyDrive/SimuladorBanestes/simulador.db'
        # O banco local em uso tem prioridade sobre o backup do Drive.
        if backup_db.exists() and not local_db.exists():
            from app.database import check_schema
            with closing(sqlite3.connect(f'{backup_db.resolve().as_uri()}?mode=ro',uri=True)) as source:
                if not check_schema(source):
                    raise RuntimeError('Backup incompatível com o simulador. Nenhum banco foi restaurado ou apagado.')
            temporary = local_db.with_suffix('.restore.tmp')
            try:
                with closing(sqlite3.connect(backup_db)) as source, closing(sqlite3.connect(temporary)) as target:
                    source.backup(target)
                temporary.replace(local_db)
            finally:
                temporary.unlink(missing_ok=True)
    if local_db.exists():
        from app.database import check_schema
        with closing(sqlite3.connect(f'{local_db.resolve().as_uri()}?mode=ro',uri=True)) as source:
            if not check_schema(source):
                raise RuntimeError('Banco legado incompatível com o simulador. Escolha um caminho novo; nenhum dado foi apagado.')
    os.environ['BANESTES_DB_PATH'] = str(local_db)
    if backup_db:
        os.environ['BANESTES_BACKUP_PATH'] = str(backup_db)
    else:
        os.environ.pop('BANESTES_BACKUP_PATH', None)
    return backup_db


def aguardar_servidor(servidor, thread, timeout=15):
    """Confirma o bind/startup desta instância antes de consultar sua saúde."""
    deadline = time.monotonic() + timeout
    url = f'http://127.0.0.1:{servidor.config.port}/api/v1/saude'
    while time.monotonic() < deadline:
        if not thread.is_alive():
            raise RuntimeError('O servidor não iniciou ou encerrou. Verifique o erro acima e a porta 8000.')
        if servidor.started and not servidor.should_exit:
            try:
                with urlopen(url, timeout=min(1, max(.01, deadline - time.monotonic()))) as response:
                    if response.status == 200 and thread.is_alive() and not servidor.should_exit:
                        return
            except OSError:
                pass  # A porta pode estar vinculada antes de a aplicação responder.
        time.sleep(.1)
    servidor.should_exit = True
    raise RuntimeError('O servidor não ficou pronto no prazo. Verifique a saída da célula 3.')


def iniciar_tunel_cloudflare(
    porta=8000,
    timeout=30,
    binario='/content/cloudflared',
    downloader=None,
    launcher=None,
):
    """Baixa (se ausente) e inicia um túnel rápido Cloudflare, retornando (processo, url)."""
    binary = Path(binario)
    if not binary.exists():
        binary.parent.mkdir(parents=True, exist_ok=True)
        if downloader is None:
            urlretrieve(
                'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64',
                binary,
            )
            binary.chmod(0o755)
        else:
            downloader(binary)
    cmd = [
        str(binary), 'tunnel',
        '--protocol', 'http2',
        '--url', f'http://127.0.0.1:{porta}',
        '--no-autoupdate',
    ]
    proc = launcher(cmd) if launcher else subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    pattern = re.compile(r'https://[a-z0-9-]+\.trycloudflare\.com')
    found = {'url': None}
    ready = threading.Event()
    recent = []

    def reader():
        stream = getattr(proc, 'stdout', None)
        if stream is None:
            ready.set()
            return
        try:
            for line in stream:
                if len(recent) < 30:
                    recent.append(line.strip())
                if found['url'] is None:
                    match = pattern.search(line)
                    if match:
                        found['url'] = match.group(0)
                        ready.set()
        finally:
            ready.set()

    threading.Thread(target=reader, daemon=True).start()
    ready.wait(timeout)
    if not found['url']:
        try:
            proc.terminate()
        except Exception:
            pass
        tail = ' | '.join(recent[-4:]) if recent else 'sem saída do processo'
        raise RuntimeError(f'Não foi possível obter a URL pública do Cloudflare em {timeout}s ({tail}).')
    return proc, found['url']
