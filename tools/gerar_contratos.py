"""Gera docs/contratos-dos-squads.md a partir das respostas reais da API. Rode depois de mudar um formato."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.nucleo.cenarios import CENARIOS, PIX_E2E, POR_CLIENTE  # noqa: E402
from tests.conftest import running  # noqa: E402
import httpx2 as httpx  # noqa: E402

PARTES = [
    ('Squad 1 · Preferências do cliente', 'Squad 4', 107, 'GET', 'clientes/107/preferencias-ofertas', None,
     'Pronto. Falta o Squad 1 incluir cartão, renegociação e a validade de 12 meses (`valida_ate`, já no banco).', ('itens', 'historico')),
    ('Squad 2 · Avaliação do cliente', 'Squads 1 e 4', 105, 'GET', 'capacidades/avaliacao/105', None,
     'Resposta de exemplo. O Squad 2 troca pela regra real em `app/squads/s2_perfil/avaliacao.py`.', ()),
    ('Squad 3 · Simulação no Painel', 'Squads 2, 4, 5 e modalidades', 110, 'POST', 'capacidades/painel-dividas/110/simular',
     {'codigo_modalidade': 'CREDITO_PESSOAL', 'valor_solicitado': '2000.00', 'quantidade_parcelas': 12},
     'Pronto. Guarde o `id_simulacao`: ele é exigido na contratação.', ('evolucao_futura',)),
    ('Squad 4 · Decisão de oferta', 'App, e-mail e gerente', 105, 'POST', 'capacidades/ofertas/105/decidir', POR_CLIENTE[105]['oferta'],
     'Resposta de exemplo. O Squad 4 troca pela regra real em `app/squads/s4_ofertas/decisao.py`.', ()),
    ('Squad 5 · Devolução de Pix', 'Squad 3', 112, 'POST', 'pix/devolucoes', {'codigo_e2e_pix': PIX_E2E, 'valor': '500.00', 'motivo': 'MED'},
     'Resposta de exemplo. O Squad 5 troca pela regra real em `app/squads/s5_contratos/pix_credito.py`.', ()),
]


def bloco(valor):
    return '```json\n' + json.dumps(valor, ensure_ascii=False, indent=2) + '\n```\n'


def main():
    linhas = ['# Formato combinado entre os squads\n',
              'Gerado por `python tools/gerar_contratos.py` com respostas reais. Toda resposta vem em `{"dados": ..., "erro": ..., "meta": ...}`; abaixo aparece só `dados`.\n',
              'Resposta com `"exemplo": true` ainda não tem a regra real. O formato já vale: quem depende dela pode programar agora. Ao concluir, o squad dono devolve `false` e os testes de aceite passam a cobrar o resultado.\n',
              'Mudança de formato se combina antes com quem consome.\n']
    with tempfile.TemporaryDirectory() as pasta, running(Path(pasta), cenarios=True) as server, httpx.Client(base_url=server.url, trust_env=False, timeout=10) as client:
        for titulo, consome, quem, metodo, rota, corpo, nota, encurtar in PARTES:
            resposta = client.request(metodo, '/api/v1/' + rota, headers={'X-Cliente-ID': str(quem)}, json=corpo)
            assert resposta.status_code < 300, resposta.text
            dados = resposta.json()['dados']
            for campo in encurtar:
                dados[campo] = dados[campo][:1] + (['...'] if len(dados[campo]) > 1 else [])
            linhas += [f'\n## {titulo}\n', f'Quem usa: {consome}. {nota}\n', f'`{metodo} /api/v1/{rota}` com `X-Cliente-ID: {quem}`\n']
            linhas += (['Envio:\n', bloco(corpo)] if corpo else []) + ['Resposta:\n', bloco(dados)]
    linhas += ['\n## Clientes de teste e resultado esperado\n', '| Cliente | Situação | Vulnerável | Decisão | Motivo |', '| --- | --- | --- | --- | --- |']
    linhas += [f"| {c['id_cliente']} | {c['nome'].split(' · ')[1]} | {'Sim' if c['vulneravel'] else 'Não'} | {c['decisao'].capitalize()} | `{c['motivo']}` ({c['artigo']}) |" for c in CENARIOS]
    (ROOT / 'docs/contratos-dos-squads.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
