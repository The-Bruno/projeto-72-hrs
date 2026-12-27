"""Gera o notebook determinístico em UTF-8, sem outputs de execução."""
import json
from pathlib import Path

cells=[]


def add(kind,text):
    cell=dict(cell_type=kind,metadata={},source=text.strip().splitlines(keepends=True))
    if kind=='code':cell.update(execution_count=None,outputs=[])
    cells.append(cell)


add('markdown','''
# Banestes • Simulador de App e Raio-X da API
Dados 100% fictícios. Use **Ambiente de execução → Executar tudo**. Quatro células principais; Drive, túnel e testes são opcionais. Mantenha o runtime ativo.

Para atualizar uma sessão já usada: **Ambiente de execução → Reiniciar sessão** (não excluir arquivos), depois **Executar tudo**. Isso recarrega módulos/servidor com o commit novo; SQLite existente é migrado sem reset. Ative Drive para persistir além da vida do runtime. Evidências regulatórias só são geradas para procedimentos com fundamento identificado; acessos e leituras comuns não recebem guarda automática de cinco anos.

Modo demonstrativo: carência de crédito no Pix abreviada de 24h para 0h. Limiares de risco são política demonstrativa. Evidências das áreas ainda pendentes.
''')
add('code','''
from pathlib import Path
import subprocess, sys, os
if any(name == 'app' or name.startswith('app.') for name in sys.modules):
    raise RuntimeError('Para atualizar com segurança, use Ambiente de execução → Reiniciar sessão, depois Executar tudo. Não é necessário excluir os arquivos; o SQLite existente será preservado e migrado.')
if sys.version_info < (3, 11):
    raise RuntimeError('Esta versão do simulador requer Python 3.11 ou superior. Selecione um runtime compatível.')
REPO = 'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git'
PROJECT = Path('/content/desafio-72-hrs-v2')
if not (PROJECT / '.git').exists():
    subprocess.run(['git', 'clone', '--branch', 'main', REPO, str(PROJECT)], check=True)
else:
    subprocess.run(['git', '-C', str(PROJECT), 'pull', '--ff-only'], check=True)
os.chdir(PROJECT)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements.txt'], check=True)
subprocess.run([sys.executable, 'tools/check_colab_dependencies.py'], check=True)
from importlib.metadata import version
print('Stack:', {name: version(name) for name in ('fastapi', 'starlette', 'httpx2', 'pydantic')})
subprocess.run([sys.executable, 'tools/fetch_vendor.py'], check=True)
print('Repositório:', REPO)
print('Commit:', subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip())
''')
add('code','''
import sqlite3
PERSISTIR_NO_DRIVE = False #@param {type:"boolean"}
MODE = 'DEMONSTRACAO' #@param ["DEMONSTRACAO", "REFERENCIA"]
LOCAL_DB = Path('/content/banestes-runtime/simulador.db')
LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
BACKUP_DB = None
if PERSISTIR_NO_DRIVE:
    from google.colab import drive
    drive.mount('/content/drive')
    BACKUP_DB = Path('/content/drive/MyDrive/BanestesDemo/simulador.db')
    if BACKUP_DB.exists() and not LOCAL_DB.exists():
        with sqlite3.connect(BACKUP_DB) as source, sqlite3.connect(LOCAL_DB) as target:
            source.backup(target)
os.environ['BANESTES_DB_PATH'] = str(LOCAL_DB)
if BACKUP_DB: os.environ['BANESTES_BACKUP_PATH'] = str(BACKUP_DB)
else: os.environ.pop('BANESTES_BACKUP_PATH', None)
print('SQLite local:', LOCAL_DB, '· Drive:', bool(BACKUP_DB))
''')
add('code','''
import threading, time, urllib.request
import uvicorn
from app.main import create_app
if not globals().get('banestes_thread') or not banestes_thread.is_alive():
    # A comunicação entre serviços usa a mesma porta, pelo loopback do kernel.
    banestes_app = create_app(str(LOCAL_DB), mode=MODE, backup_path=str(BACKUP_DB) if BACKUP_DB else None, internal_base_url='http://127.0.0.1:8000')
    banestes_server = uvicorn.Server(uvicorn.Config(banestes_app, host='0.0.0.0', port=8000, log_level='warning'))
    banestes_thread = threading.Thread(target=banestes_server.run, daemon=True)
    banestes_thread.start()
for attempt in range(60):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8000/api/v1/saude', timeout=1) as response:
            assert response.status == 200
        break
    except Exception:
        time.sleep(0.25)
else:
    raise RuntimeError('O servidor não iniciou. Verifique a saída da célula.')
print('FastAPI pronto na porta 8000; APIs entre serviços via TCP loopback; recursos inline/base64.')
''')
add('code','''
from google.colab import output
output.serve_kernel_port_as_window(8000)
print('Se a janela não abrir automaticamente, clique no link acima. Mantenha o runtime ativo.')
''')
add('markdown','''
## Opcionais
As células abaixo só executam quando habilitadas. O túnel não é necessário para o fluxo padrão.
''')
add('code','''
TUNEL_PUBLICO = False #@param {type:"boolean"}
if TUNEL_PUBLICO:
    import urllib.request
    binary = Path('/content/cloudflared')
    if not binary.exists():
        urllib.request.urlretrieve('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64', binary)
        binary.chmod(0o755)
    banestes_tunnel = subprocess.Popen([str(binary), 'tunnel', '--url', 'http://127.0.0.1:8000', '--no-autoupdate'])
    print('URL do túnel na saída do processo; somente dados fictícios.')
''')
add('code','''
EXECUTAR_TESTES = False #@param {type:"boolean"}
if EXECUTAR_TESTES:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements-test.txt'], check=True)
    subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True)
    for command in ([sys.executable, '-m', 'pytest', '-q'], [sys.executable, 'tools/validate_runtime.py']):
        result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout)
        result.check_returncode()
''')
notebook=dict(cells=cells,metadata=dict(colab={'provenance':[]},kernelspec={'display_name':'Python 3','name':'python3'},language_info={'name':'python'}),nbformat=4,nbformat_minor=5)
destination=Path(__file__).resolve().parents[1]/'colab/simulador_banestes.ipynb'
destination.parent.mkdir(exist_ok=True)
destination.write_text(json.dumps(notebook,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
