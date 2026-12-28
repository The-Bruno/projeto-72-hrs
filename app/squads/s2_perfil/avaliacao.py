"""Squad 2 · Avaliação do cliente: vulnerabilidade (602, art. 6º), perfil e capacidade de pagamento (602, art. 8º).

RESPOSTA DE EXEMPLO. O formato já é o combinado; quem consome (Squads 1 e 4) pode usar desde já.
Para concluir, troque o corpo de `avaliar_cliente` pela regra real e devolva 'exemplo': False.

Onde está cada dado:
  I   mínimo existencial    dados_profissionais.salario_mensal e despesas_essenciais + parcelas do Painel
  II  idade e escolaridade  clientes.data_nascimento e clientes.escolaridade
  III rotativo              faturas_cartao.situacao (ROTATIVO ou PARCELADA) nos últimos 6 meses
  IV  atraso no SFN         Painel do Squad 3: maior_atraso_dias
Limites: self.regra(db, 'MINIMO_EXISTENCIAL'), 'IDADE_ATENCAO', 'FATURAS_ROTATIVO', 'JANELA_ROTATIVO', 'ATRASO_PERSISTENTE'.
Grave cada avaliação em avaliacoes_cliente (só insere, nunca altera).
"""
from app.database import stamp
from app.nucleo.cenarios import POR_CLIENTE
from app.squads.s1_consentimento.regras import OFFER_CATALOG

CRITERIOS = {
    'MINIMO_EXISTENCIAL': 'Res. BCB 602, art. 6º, I',
    'IDADE_ESCOLARIDADE': 'Res. BCB 602, art. 6º, II',
    'ROTATIVO_PERSISTENTE': 'Res. BCB 602, art. 6º, III',
    'ATRASO_PERSISTENTE': 'Res. BCB 602, art. 6º, IV',
}


class Avaliacao:
    def avaliar_cliente(self, client):
        with self.db.connect() as db:
            self.client(db, client)
        caso = POR_CLIENTE.get(client, {})
        atendido = caso.get('criterio')
        fora = caso['oferta']['tipo_oferta'] if caso.get('motivo') == 'FORA_DO_PERFIL' else None
        return {
            'exemplo': True,
            'id_cliente': client,
            'avaliada_em': stamp(),
            'versao_regra': 'EXEMPLO',
            'vulneravel': caso.get('vulneravel', False),
            'criterios': [{'codigo': c, 'artigo': artigo, 'indica_vulnerabilidade': c == atendido} for c, artigo in CRITERIOS.items()],
            'adequacao': [{'tipo_oferta': codigo, 'adequado': codigo != fora} for codigo, *_ in OFFER_CATALOG],
        }
