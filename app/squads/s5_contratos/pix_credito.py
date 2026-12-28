"""Squad 5 · Pix pago no crédito: consulta dos contratos e devolução que abate a dívida (603).

CONSULTA pronta: lê os contratos reais em `emprestimos` (codigo_modalidade = CREDITO_NO_PIX).
DEVOLUÇÃO é RESPOSTA DE EXEMPLO. Para concluir, troque o corpo de `devolver_pix` e devolva 'exemplo': False.

Regra da devolução (603, art. 41-A): o valor devolvido abate a dívida inteiro e na hora, sem o cliente pedir,
inclusive quando vem do MED. Se passar do saldo devedor, a sobra vai para a conta.
Numa transação só: parcelas_emprestimo (abatimento), emprestimos (quitação), cartoes_credito (limite volta),
conta de quem recebeu o Pix (sai o valor) e devolucoes_pix (registro que nunca é alterado).

Falta também: em `transfer` (regras.py), o Pix no cartão ainda não cria contrato. Use o caminho de
app/nucleo/contratos.py com codigo='CREDITO_NO_PIX', creditar_em_conta=False, codigo_e2e_pix e db=db,
para gravar na mesma transação do Pix. PixTransfer já aceita id_simulacao, quantidade_parcelas e ciente_condicoes.
"""
from app.database import many, one, stamp
from app.models import cents, reais
from app.nucleo.comum import dto, require


class PixCredito:
    def _saldo_devedor(self, db, id_emprestimo):
        return one(db, 'SELECT COALESCE(SUM(valor_total-valor_pago),0) AS saldo FROM parcelas_emprestimo WHERE id_emprestimo=?', (id_emprestimo,))['saldo']

    def pix_credit_contracts(self, client):
        with self.db.connect() as db:
            self.client(db, client)
            contratos = many(db, "SELECT * FROM emprestimos WHERE id_cliente=? AND codigo_modalidade='CREDITO_NO_PIX' ORDER BY id_emprestimo DESC", (client,))
            return {'itens': [{
                **dto(c),
                'saldo_devedor': reais(self._saldo_devedor(db, c['id_emprestimo'])),
                'parcelas': [dto(p) for p in many(db, 'SELECT * FROM parcelas_emprestimo WHERE id_emprestimo=? ORDER BY numero_parcela', (c['id_emprestimo'],))],
                'devolucoes': [dto(d) for d in many(db, 'SELECT * FROM devolucoes_pix WHERE id_emprestimo=? ORDER BY id_devolucao', (c['id_emprestimo'],))],
            } for c in contratos]}

    def devolver_pix(self, client, body):
        with self.db.connect() as db:
            self.client(db, client)
            contrato = one(db, 'SELECT * FROM emprestimos WHERE codigo_e2e_pix=?', (body.codigo_e2e_pix,))
            require(contrato, 404, 'PIX_AUSENTE', 'Não há contrato de crédito para este Pix.')
            require(contrato['id_cliente'] == client, 403, 'TITULAR_DIVERGENTE', 'O Pix não pertence ao cliente selecionado.')
            saldo = self._saldo_devedor(db, contrato['id_emprestimo'])
        devolvido = cents(body.valor)
        abatido = min(devolvido, saldo)
        return {
            'exemplo': True,
            'id_emprestimo': contrato['id_emprestimo'],
            'codigo_e2e_pix': body.codigo_e2e_pix,
            'motivo': body.motivo,
            'valor_devolvido': reais(devolvido),
            'valor_abatido': reais(abatido),
            'valor_creditado_em_conta': reais(devolvido - abatido),
            'saldo_devedor_antes': reais(saldo),
            'saldo_devedor_depois': reais(saldo - abatido),
            'devolvida_em': stamp(),
        }
