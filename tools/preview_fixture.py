"""Fixtures sintéticas do domínio para inspeção visual estática, sem simular HTTP aprovado."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from app.main import create_app
from app.storage.database import PRODUCTS
from tests.http_server import LiveClient

def build():
    with tempfile.TemporaryDirectory() as directory:
        app=create_app(Path(directory)/'fixture.db')
        with LiveClient(app) as client:
            session=client.get('/api/v1/demo/estado').json()['dados']['sessao_id']
            client.headers.update({'X-Demo-Session-ID':session,'X-Conta-ID':'ACC-02'})
            def data(path,method='GET',body=None):
                response=client.request(method,path,json=body);response.raise_for_status()
                return response.json()['dados']
            consent=data('/api/v1/consentimentos/open-finance/ACC-02','POST',dict(autorizar=True,versao_esperada=0))
            preferences=data('/api/v1/consentimentos/ofertas/ACC-02','PUT',dict(versao_esperada=0,modalidades={key:True for key in PRODUCTS},ofertas_credito_pix=True))
            accounts=data('/api/v1/contas')['itens']
            panel=data('/api/v1/capacidades/painel-dividas/ACC-02?consumidor=APP_PF_BANESTES')
            simulation=data('/api/v1/emprestimos/simular','POST',dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12))
            rules=data('/api/v1/motor/regras')
        return dict(account='ACC-02',accounts=accounts,preferences=preferences,consent=consent,debts=panel,
            simulation=simulation,product='CREDITO_PESSOAL',rules=rules,menuExpanded=True,
            query={'consulta_id':'00000000-0000-4000-8000-000000000001','valor_brl':50,
            'destinatario':{'nome_ficticio':'Loja Horizonte Demo','documento_mascarado_ficticio':'***.000.000-** (fictício)','instituicao_ficticia':'Instituição Demo'}},
            forms={'modo':'DEMONSTRACAO','formas':[{'tipo':'SALDO','saldo_brl':3200}]})

if __name__=='__main__':
    path=Path('artifacts/preview-fixture.json');path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(build(),ensure_ascii=False),encoding='utf-8')
