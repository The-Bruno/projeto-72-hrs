"""Fixtures sintéticas do domínio para inspeção visual estática, sem simular HTTP aprovado."""
import json
import tempfile
from pathlib import Path
from app.core import Context, Core
from app.storage.database import PRODUCTS, Store, rows


def build():
    with tempfile.TemporaryDirectory() as directory:
        store=Store(Path(directory)/'fixture.db');core=Core(store);ctx=Context(store,account='ACC-02')
        with store.transaction() as db:
            core.save_consent(db,ctx,True,0)
            preferences=core.save_preferences(db,ctx,dict(versao_esperada=0,texto_versao='OFERTAS-1',modalidades={k:True for k in PRODUCTS},ofertas_credito_pix=True))
            accounts=[core.summary(a) for a in rows(db,'SELECT * FROM contas ORDER BY conta_id')]
            consent=core.consent(db,ctx)
            source={f:core.source(db,ctx,f) for f in ['CORE_BANESTES','OPEN_FINANCE','SCR_BACEN']}
            products=rows(db,'SELECT * FROM produtos_credito')
        panel=core.pipeline(ctx,source)
        with store.transaction() as db:
            core.governance(db,ctx,'CREDITO_PESSOAL','SOLICITACAO_CLIENTE')
            simulation=core.simulation(db,ctx,dict(modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12,canal='SOLICITACAO_CLIENTE'),panel).data
        return dict(account='ACC-02',accounts=accounts,preferences=preferences,consent=consent,debts=panel,simulation=simulation,
                    product='CREDITO_PESSOAL',rules={'produtos':products},menuExpanded=True,
                    query={'consulta_id':'00000000-0000-4000-8000-000000000001','valor_brl':50,'destinatario':{'nome_ficticio':'Loja Horizonte Demo','documento_mascarado_ficticio':'***.000.000-** (fictício)','instituicao_ficticia':'Instituição Demo'}},
                    forms={'modo':'DEMONSTRACAO','formas':[{'tipo':'SALDO','saldo_brl':3200}]})


if __name__=='__main__':
    path=Path('artifacts/preview-fixture.json');path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(build(),ensure_ascii=False),encoding='utf-8')
