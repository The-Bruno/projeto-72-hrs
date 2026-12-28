"""Squad 4 · Decisão de oferta: permitir, suprimir ou alertar.

RESPOSTA DE EXEMPLO. Para concluir, troque o corpo de `decidir_oferta` pela regra real e devolva 'exemplo': False.

Ordem sugerida das perguntas (a primeira que barrar define o motivo):
  1. O cliente procurou o banco? Então nunca suprimir: no máximo alertar (601, art. 7º; 602, art. 4º).
  2. É vulnerável (Squad 2)? Só passa com autorização específica e válida (Squad 1), em renegociação,
     portabilidade ou migração mais vantajosa, sem dinheiro novo (602, art. 5º).
  3. Recusou ou revogou esta modalidade? Suprimir (602, arts. 4º e 7º).
  4. É crédito no Pix? Exige autorização e 24 horas de espera (603, art. 15-F).
  5. Está fora do perfil ou não cabe na renda? Suprimir (602, art. 8º).
  6. Chega a 40% da renda ou há dívida vencida? Alertar, sem bloquear (601, art. 7º).
Grave a oferta em `ofertas` e a decisão em `decisoes_oferta`, inclusive quando suprimir. Guarda de 5 anos.
O canal entra no registro, mas nunca muda o resultado.
"""
from uuid import uuid4
from app.database import stamp
from app.nucleo.cenarios import POR_CLIENTE


class DecisaoOferta:
    def decidir_oferta(self, client, body):
        with self.db.connect() as db:
            self.client(db, client)
        caso = POR_CLIENTE.get(client, {})
        return {
            'exemplo': True,
            'id_decisao': str(uuid4()),
            'id_cliente': client,
            'tipo_oferta': body.tipo_oferta,
            'canal': body.canal,
            'resultado': caso.get('decisao', 'PERMITIR'),
            'motivo': caso.get('motivo', 'SEM_IMPEDIMENTO'),
            'artigo': caso.get('artigo', 'Res. BCB 602, art. 8º'),
            'mensagem': caso.get('explicacao', 'Resposta de exemplo: nenhum impedimento.'),
            'versao_regra': 'EXEMPLO',
            'decidida_em': stamp(),
        }
