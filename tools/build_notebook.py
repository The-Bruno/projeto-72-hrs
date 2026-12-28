"""Gera o notebook determinístico em UTF-8, sem outputs de execução."""
import json
from pathlib import Path

cells=[]


def add(kind,text):
    cell=dict(cell_type=kind,metadata={},source=text.strip().splitlines(keepends=True))
    if kind=='code':cell.update(execution_count=None,outputs=[])
    cells.append(cell)


add('markdown','''
# Simulador Banestes • App e Raio-X da API (Resoluções BCB nº 601, 602 e 603)
Dados 100% fictícios. Para subir tudo de uma vez, clique em **Ambiente de execução → Executar tudo** e mantenha esta aba aberta durante a apresentação.

### Pipeline em 4 etapas principais + URL pública Cloudflare
1. **Baixar e preparar** o repositório (`main`), dependências Python e Chart.js local.
2. **Configurar o SQLite** (com backup opcional no Google Drive).
3. **Iniciar e verificar** o servidor FastAPI/Uvicorn em segundo plano na porta `8000`.
4. **Abrir o simulador** no próprio Colab.
5. **Túnel público Cloudflare (`trycloudflare.com`)** — habilitado por padrão para gerar uma URL externa compartilhável com o grupo.

### O que já está pronto para demonstrar
- **Res. BCB nº 602 e 603:** popup seletivo individual de Preferência de Ofertas (com data `01/07/2027` na barra superior), tela **Preferências de Ofertas** com histórico auditável de 5 anos e opção condicional de **Cartão de crédito no Pix** (bloqueio `403` sem consentimento).
- **Res. BCB nº 601 — Painel de Dívidas Consolidadas (capacidade reutilizável):** consulta sob demanda a **Open Finance** e **SCR (Banco Central)** com consentimento/revogação, pipeline **Medallion (Bronze → Silver com deduplicação → Gold)**, detalhamento com filtros, **gráficos Chart.js** de evolução e **simulador de custos/comprometimento com alerta de 40%** e ciência formal.
- **Modalidade #1 — Saque FGTS completa:** consulta e bloqueio externo simulado na **Caixa (`↗ EXTERNO · Caixa`)**, simulação integrada ao Painel de Dívidas, contratação atômica com crédito em conta e parcelas anuais.
- **Perfis em Trocar:** **Carlos Devedor** (comprometido 50% + atraso), **Mariana Boa Pagadora** (10%, `CLT_PUBLICO` Banestes) e **Pedro Poupador** (4%, R$ 50.000,00 em poupança). Use **Opções → Resetar Demo** se quiser restaurar o estado inicial a qualquer momento.

Para atualizar para um novo commit: **Ambiente de execução → Reiniciar sessão**, depois **Executar tudo**.
''')
add('code','''
# CÉLULA 1 — Baixar o projeto do GitHub, instalar dependências e preparar o Chart.js local
from pathlib import Path
import subprocess, sys, os

# Evita misturar código antigo na memória se o notebook for reexecutado após uma atualização.
if any(name == 'app' or name.startswith('app.') or name == 'tools.colab_runtime' for name in sys.modules):
    raise RuntimeError('Use Ambiente de execução → Reiniciar sessão, depois Executar tudo. O banco será preservado.')
if sys.version_info < (3, 11):
    raise RuntimeError('Use um runtime com Python 3.11 ou superior.')

def executar(*comando):
    subprocess.run(comando, check=True)

REPO = 'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git'
PROJECT = Path('/content/desafio-72-hrs-v2')

# Clona o repositório na primeira execução ou atualiza via fast-forward.
if not (PROJECT / '.git').exists():
    executar('git', 'clone', '--branch', 'main', REPO, str(PROJECT))
else:
    executar('git', '-C', str(PROJECT), 'pull', '--ff-only')

os.chdir(PROJECT)
executar(sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements.txt')
executar(sys.executable, 'tools/check_colab_dependencies.py')
executar(sys.executable, 'tools/fetch_vendor.py')  # Baixa Chart.js para renderização 100% inline.
print('Projeto pronto! Commit ativo:', subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], text=True).strip())
''')
add('code','''
# CÉLULA 2 — Configurar o banco SQLite local (com backup opcional no Google Drive)
from tools.colab_runtime import configurar_banco

PERSISTIR_NO_DRIVE = False #@param {type:"boolean"}
LOCAL_DB = Path('/content/simulador.db')

# Preserva bancos compatíveis existentes; bancos legados incompatíveis nunca são apagados.
BACKUP_DB = configurar_banco(LOCAL_DB, persistir_no_drive=PERSISTIR_NO_DRIVE)
print('SQLite local:', LOCAL_DB, '· Backup no Drive:', bool(BACKUP_DB))
''')
add('code','''
# CÉLULA 3 — Subir o backend FastAPI/Uvicorn em segundo plano e validar prontidão
import os, threading, uvicorn
from app.main import create_app
from tools.colab_runtime import aguardar_servidor

# Opcional: link privado da documentação no Confluence (aparece em Opções).
# Recomendado: salve o segredo BANESTES_CONFLUENCE_URL no ícone de chave (Secrets) à esquerda do Colab.
CONFLUENCE_URL = "" #@param {type:"string"}
_confluence = CONFLUENCE_URL.strip()
if not _confluence:
    try:
        from google.colab import userdata
        _confluence = (userdata.get('BANESTES_CONFLUENCE_URL') or '').strip()
    except Exception:
        _confluence = ''
if _confluence:
    os.environ['BANESTES_CONFLUENCE_URL'] = _confluence
    print('Documentação (Confluence) habilitada no menu Opções (link protegido fora do GitHub).')
else:
    os.environ.pop('BANESTES_CONFLUENCE_URL', None)

if not globals().get('banestes_thread') or not banestes_thread.is_alive():
    banestes_app = create_app(
        str(LOCAL_DB),
        backup_path=str(BACKUP_DB) if BACKUP_DB else None,
        internal_base_url='http://127.0.0.1:8000',
    )
    banestes_server = uvicorn.Server(uvicorn.Config(banestes_app, host='0.0.0.0', port=8000, log_level='warning'))
    banestes_thread = threading.Thread(target=banestes_server.run, daemon=True)
    banestes_thread.start()

# Aguarda o endpoint /api/v1/saude responder HTTP 200 antes de liberar o acesso.
aguardar_servidor(banestes_server, banestes_thread)
print('Servidor FastAPI pronto na porta 8000.')
''')
add('code','''
# CÉLULA 4 — Abrir o simulador diretamente em uma janela do Google Colab
from google.colab import output
output.serve_kernel_port_as_window(8000)
print('Simulador aberto no Colab. Para enviar ao grupo, use a URL pública Cloudflare da célula abaixo.')
''')
add('markdown','''
## Compartilhamento externo (Cloudflare) e testes opcionais
- **Célula 5 (ativada por padrão):** abre um túnel público temporário **Cloudflare (`trycloudflare.com`)** sem necessidade de cadastro e imprime o link clicável pronto para enviar ao grupo. Mantenha o Colab conectado enquanto o grupo estiver testando.
- **Célula 6 (opcional):** executa a suíte completa de testes BDD e Playwright.
''')
add('code','''
# CÉLULA 5 (COMPARTILHAMENTO) — Gerar URL pública temporária via Cloudflare Tunnel
from tools.colab_runtime import iniciar_tunel_cloudflare

TUNEL_PUBLICO = True #@param {type:"boolean"}
if TUNEL_PUBLICO:
    # Reutiliza o túnel já ativo se esta célula for executada novamente.
    if not globals().get('banestes_tunnel') or banestes_tunnel.poll() is not None:
        banestes_tunnel, banestes_public_url = iniciar_tunel_cloudflare(porta=8000, timeout=30)
    print('=' * 68)
    print('URL PÚBLICA PARA ENVIAR AO GRUPO:', banestes_public_url)
    print('Documentação OpenAPI (/docs):    ', f'{banestes_public_url}/docs')
    print('=' * 68)
    print('Somente dados 100% fictícios. Mantenha esta aba do Colab ativa durante a reunião.')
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
