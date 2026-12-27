"""Mede 30 ações via HTTP/Chromium com SQLite temporário e somente dados fictícios."""
import json
import math
import os
import platform
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import httpx2
import uvicorn
from playwright.sync_api import sync_playwright
from app.main import create_app


def validate():
    output=Path('artifacts/runtime');output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app=create_app(str(Path(directory)/'probe.db'))
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        app.state.transport.base_url=f'http://127.0.0.1:{port}'
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='error'))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            if not server.started:raise RuntimeError('Servidor não iniciou')
            base=f'http://127.0.0.1:{port}'
            with httpx2.Client(base_url=base) as client:
                session=client.get('/api/v1/demo/estado').json()['dados']['sessao_id']
                client.headers.update({'X-Demo-Session-ID':session,'X-Conta-ID':'ACC-02'})
                client.post('/api/v1/consentimentos/open-finance/ACC-02',json={'autorizar':True,'versao_esperada':0}).raise_for_status()
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch()
                try:
                    page=browser.new_page(viewport={'width':1440,'height':900})
                    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
                    page.goto(base);page.wait_for_function('state.rules !== null')
                    page.screenshot(path=str(output/'login.png'),full_page=True)
                    page.get_by_role('button',name='Trocar',exact=True).click()
                    page.locator('[data-account=ACC-02]').click()
                    page.get_by_role('button',name='Entrar',exact=True).click()
                    page.get_by_role('button',name='Continuar',exact=True).click()
                    page.get_by_role('button',name='Salvar minhas escolhas').click()
                    page.get_by_role('button',name='Ir para o início').click()
                    page.locator('.home-top').wait_for()
                    page.screenshot(path=str(output/'home.png'),full_page=True)
                    page.locator('[data-action=debts]').click()
                    page.wait_for_function('state.charts.length === 2')
                    page.screenshot(path=str(output/'debts.png'),full_page=True)
                    samples=page.evaluate('''async () => {
                      const result=[];
                      for(let i=0;i<31;i++){
                        localFlow('Amostra de validação');
                        const start=performance.now();
                        const r=await api('api/v1/emprestimos/simular','POST',{
                          conta_id:'ACC-02',modalidade:'CREDITO_PESSOAL',valor_brl:1000,prazo_meses:12});
                        if(!r.ok)throw new Error('Simulação recusada: '+r.status);
                        if(i)result.push({frontend_ms:performance.now()-start,backend_ms:r.body.meta.duracao_ms});
                      }return result;
                    }''')
                    if errors:raise RuntimeError(str(errors))
                    report={'ambiente':'COLAB_KERNEL_LOCALHOST' if 'COLAB_RELEASE_TAG' in os.environ else 'LOCAL_WINDOWS' if sys.platform=='win32' else 'LOCAL_LINUX',
                            'python':platform.python_version(),'sistema':platform.platform(),
                            'amostras':len(samples),'aquecimento':1,'transporte':'HTTP localhost + Chromium; proxy Google não incluído',
                            'p95_ms':{key:round(sorted(s[key] for s in samples)[math.ceil(.95*len(samples))-1],2) for key in ['frontend_ms','backend_ms']},
                            'erros_javascript':errors,'samples':samples}
                    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                    print(json.dumps({k:v for k,v in report.items() if k!='samples'},ensure_ascii=False))
                finally:browser.close()
        finally:
            server.should_exit=True;thread.join(5)


if __name__=='__main__':validate()
