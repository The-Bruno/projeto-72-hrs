"""Prints locais da aplicação real; --test-server usa banco temporário."""
import argparse
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def capture(url):
    from playwright.sync_api import sync_playwright,expect
    output=ROOT/'artifacts/chg30';output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch()
        try:
            page=browser.new_page(viewport={'width':1920,'height':1080})
            errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(url);page.wait_for_function('state.clients.length === 3')
            page.screenshot(path=str(output/'login.png'),full_page=True)
            page.get_by_role('button',name='Entrar',exact=True).click()
            page.locator('.home-top').wait_for()
            expect(page.locator('#flow-blocks .flow-block')).to_have_count(3)
            page.screenshot(path=str(output/'tela-final.png'),full_page=True)
            assert errors==[],errors
            print('Print local:',output/'tela-final.png')
        finally:browser.close()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--test-server',action='store_true');args=parser.parse_args()
    if not args.test_server:return capture('http://127.0.0.1:8000/')
    import uvicorn
    from app.main import create_app
    with tempfile.TemporaryDirectory() as directory:
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        app=create_app(str(Path(directory)/'capture.db'),internal_base_url=url)
        server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
        thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.03)
            assert server.started
            capture(url)
        finally:server.should_exit=True;thread.join(5);sock.close()

if __name__=='__main__':main()
