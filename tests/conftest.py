"""Servidor TCP real e banco temporário; nunca usa runtime/simulador.db."""
import socket
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace
import httpx2 as httpx
import pytest
import uvicorn
from app.main import create_app

@contextmanager
def running(folder,cenarios=False):
    sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    app=create_app(str(folder/'test.db'),internal_base_url=url,cenarios=cenarios)
    host=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='error'))
    thread=threading.Thread(target=lambda:host.run(sockets=[sock]),daemon=True);thread.start()
    for _ in range(150):
        if host.started:break
        time.sleep(.02)
    assert host.started
    try:yield SimpleNamespace(app=app,url=url,database=app.state.database)
    finally:host.should_exit=True;thread.join(5);sock.close()

@pytest.fixture(scope='module')
def server(tmp_path_factory):
    with running(tmp_path_factory.mktemp('basic')) as value:yield value

@pytest.fixture(scope='module')
def scenario_server(tmp_path_factory):
    with running(tmp_path_factory.mktemp('cenarios'),cenarios=True) as value:yield value

@pytest.fixture
def api(scenario_server):
    """Clientes de teste 101 a 112. Uso: api(107,'GET','capacidades/avaliacao/107')."""
    scenario_server.database.reset()
    with httpx.Client(base_url=scenario_server.url,trust_env=False,timeout=10) as client:
        def call(who,method,path,body=None,status=None):
            result=client.request(method,'/api/v1/'+path,headers={'X-Cliente-ID':str(who)},json=body)
            assert status is None or result.status_code==status,result.text
            return result.json()['dados'] if result.status_code<400 else result.json()['erro']
        call.database=scenario_server.database
        yield call

@pytest.fixture
def demo(server):
    server.database.reset();server.app.state.trace.clear()
    with httpx.Client(base_url=server.url,headers={'X-Cliente-ID':'1'},trust_env=False,timeout=10) as client:
        yield SimpleNamespace(client=client,app=server.app,database=server.database,url=server.url)


@pytest.fixture
def without_account(demo):
    """Cenário isolado do CHG-30, fora dos três perfis publicados."""
    with demo.database.transaction() as db:
        db.execute("DELETE FROM chaves_pix WHERE id_conta=4")
        db.execute("DELETE FROM transacoes WHERE id_conta=4")
        db.execute("DELETE FROM contas WHERE id_conta=4")
        db.execute("UPDATE emprestimos SET id_cliente=3, id_conta_destino=NULL WHERE id_emprestimo=2")
