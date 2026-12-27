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

1. **Baixar e preparar** o projeto.
2. **Configurar o banco** (Drive opcional).
3. **Iniciar e verificar** o servidor.
4. **Abrir o simulador**.

Para atualizar: **Ambiente de execução → Reiniciar sessão**, depois **Executar tudo**. Não exclua arquivos: o banco existente é preservado. Com Drive desligado, ele dura somente enquanto os arquivos do runtime existirem.

**Perfis em Trocar** · Carlos Devedor tem uma parcela em atraso. Mariana Boa Pagadora quitou o empréstimo. Pedro Poupador tem R$ 50.000,00 na poupança e nenhum empréstimo. Se aparecerem os clientes da versão anterior, use **Opções → Resetar Demo** para carregar os novos perfis. A confirmação substitui o extrato fictício da sessão e atualiza o backup se o Drive estiver habilitado.

Modelo **BASICO_1**: contas, saldo/extrato, depósito, saque, Pix com saldo e consulta de cartões/empréstimos. Funções BCB serão adicionadas em incrementos futuros. O banco legado não é importado; Drive usa uma pasta nova e valida o schema antes de restaurar.
''')
add('code','''
# CÉLULA 1 — Baixar o projeto e instalar as dependências
from pathlib import Path
import subprocess, sys, os
if any(name == 'app' or name.startswith('app.') or name == 'tools.colab_runtime' for name in sys.modules):
    raise RuntimeError('Use Ambiente de execução → Reiniciar sessão, depois Executar tudo. O banco será preservado.')
if sys.version_info < (3, 11):
    raise RuntimeError('Use um runtime com Python 3.11 ou superior.')
def executar(*comando):
    subprocess.run(comando, check=True)
REPO = 'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git'
PROJECT = Path('/content/desafio-72-hrs-v2')
if not (PROJECT / '.git').exists():
    executar('git', 'clone', '--branch', 'main', REPO, str(PROJECT))
else:
    executar('git', '-C', str(PROJECT), 'pull', '--ff-only')
os.chdir(PROJECT)
executar(sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements.txt')
executar(sys.executable, 'tools/check_colab_dependencies.py')
executar(sys.executable, 'tools/fetch_vendor.py')
print('Commit:', subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip())
''')
add('code','''
# CÉLULA 2 — Configurar o banco, sem apagar os dados existentes
from tools.colab_runtime import configurar_banco
PERSISTIR_NO_DRIVE = False #@param {type:"boolean"}
LOCAL_DB = Path('/content/banestes-basico1/simulador.db')
BACKUP_DB = configurar_banco(LOCAL_DB, persistir_no_drive=PERSISTIR_NO_DRIVE)
print('SQLite local:', LOCAL_DB, '· Drive:', bool(BACKUP_DB))
''')
add('code','''
# CÉLULA 3 — Criar a aplicação, iniciar o servidor e verificar se está pronto
import threading, uvicorn
from app.main import create_app
from tools.colab_runtime import aguardar_servidor
if not globals().get('banestes_thread') or not banestes_thread.is_alive():
    banestes_app = create_app(str(LOCAL_DB), backup_path=str(BACKUP_DB) if BACKUP_DB else None, internal_base_url='http://127.0.0.1:8000')
    banestes_server = uvicorn.Server(uvicorn.Config(banestes_app, host='0.0.0.0', port=8000, log_level='warning'))
    banestes_thread = threading.Thread(target=banestes_server.run, daemon=True)
    banestes_thread.start()
aguardar_servidor(banestes_server, banestes_thread)
print('Servidor pronto na porta 8000. Execute a célula 4.')
''')
add('code','''
# CÉLULA 4 — Abrir o simulador em uma nova janela
from google.colab import output
output.serve_kernel_port_as_window(8000)
print('Se a janela não abrir automaticamente, clique no link acima. Mantenha o runtime ativo.')
''')
add('markdown','''
## Opcionais
As células abaixo ficam desligadas por padrão. Para compartilhar com amigos, habilite **TUNEL_PUBLICO** e mantenha o runtime ativo. Para verificar os critérios de aceite, habilite **EXECUTAR_TESTES**. Drive é habilitado na célula 2; o auxiliar restaura o backup somente quando ainda não existe banco local e configura os próximos backups.
''')
add('code','''
# OPCIONAL — Criar um link público temporário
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
# OPCIONAL — Instalar e executar a suíte de testes
EXECUTAR_TESTES = False #@param {type:"boolean"}
if EXECUTAR_TESTES:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements-test.txt'], check=True)
    subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True)
    for command in ([sys.executable, '-m', 'pytest', '-q'], [sys.executable, 'tools/capture_basic_demo.py', '--test-server']):
        result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout)
        result.check_returncode()
''')
notebook=dict(cells=cells,metadata=dict(colab={'provenance':[]},kernelspec={'display_name':'Python 3','name':'python3'},language_info={'name':'python'}),nbformat=4,nbformat_minor=5)
destination=Path(__file__).resolve().parents[1]/'colab/simulador_banestes.ipynb'
destination.parent.mkdir(exist_ok=True)
destination.write_text(json.dumps(notebook,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
