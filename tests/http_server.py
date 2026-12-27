"""Cliente de testes com Uvicorn e TCP real, inclusive nas dependências internas."""
import socket
import threading
import time
import httpx2
import uvicorn


class LiveClient(httpx2.Client):
    def __init__(self, app, **kwargs):
        self.app=app
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        self.url=f'http://127.0.0.1:{port}'
        # Configuração explícita antes do lifespan; cada teste possui sua porta e banco.
        app.state.transport.base_url=self.url
        self.server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='error'))
        self.thread=threading.Thread(target=self.server.run,daemon=True)
        super().__init__(base_url=self.url,trust_env=False,timeout=25)

    def __enter__(self):
        self.thread.start()
        for _ in range(200):
            if self.server.started:return super().__enter__()
            if not self.thread.is_alive():raise RuntimeError('Uvicorn não iniciou.')
            time.sleep(.025)
        raise RuntimeError('Prazo de inicialização do Uvicorn excedido.')

    def __exit__(self,*args):
        super().__exit__(*args)
        self.server.should_exit=True;self.thread.join(5)
        if self.thread.is_alive():raise RuntimeError('Servidor não encerrou.')
        if not self.app.state.transport.client.is_closed:raise RuntimeError('Cliente HTTP interno não encerrou.')
