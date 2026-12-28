"""Clientes, contas, extrato e relógio da demonstração. Mantido pelo Tech Lead."""
from datetime import timedelta
from app.database import one, many
from app.models import reais
from app.nucleo import relogio
from app.nucleo.comum import dto, require
from app.nucleo.dividas import fechar_mes, marcar_vencidas

DEMO_BASE_TIME = relogio.BASE


class Nucleo:
    def __init__(self, database):
        self.db = database

    def demo_clock(self):
        return {'data_referencia': relogio.hoje().isoformat(), 'agora_simulado': relogio.agora_iso(), 'offset_horas': relogio.horas()}

    def advance_demo_clock(self, horas=24):
        """Avança o relógio, fecha os meses que passaram e marca as parcelas vencidas no caminho."""
        inicio = relogio.hoje()
        with self.db.transaction() as db:
            total = one(db, 'SELECT offset_horas FROM relogio_demo WHERE id=1')['offset_horas'] + horas
            db.execute('UPDATE relogio_demo SET offset_horas=? WHERE id=1', (total,))
            fim = (relogio.BASE + timedelta(hours=total)).date()
            for dia in relogio.fechamentos_entre(inicio, fim):
                fechar_mes(db, dia)
            marcar_vencidas(db, fim)
        relogio.definir(total)
        return self.demo_clock()

    def regra(self, db, codigo):
        """Valor de uma regra configurável (tabela parametros_regras), como número inteiro."""
        return one(db, 'SELECT valor FROM parametros_regras WHERE codigo=?', (codigo,))['valor']

    def rules(self):
        with self.db.connect() as db:
            return {'itens': many(db, 'SELECT * FROM parametros_regras ORDER BY situacao,codigo')}

    def client(self, db, client):
        value = one(db,'SELECT * FROM clientes WHERE id_cliente=?',(client,))
        require(value,404,'CLIENTE_AUSENTE','Cliente fictício não encontrado.')
        return value

    def account(self, db, account, client, active=False):
        value = one(db,'SELECT c.*,a.numero_agencia,t.codigo AS tipo_conta FROM contas c JOIN agencias a USING(id_agencia) JOIN tipos_contas t USING(id_tipo_conta) WHERE id_conta=?',(account,))
        require(value,404,'CONTA_AUSENTE','Conta fictícia não encontrada.')
        require(value['id_cliente']==client,403,'TITULAR_DIVERGENTE','A conta não pertence ao cliente selecionado.')
        if active:
            require(self.client(db,client)['status_cadastro']=='ATIVO',409,'CLIENTE_INATIVO','O cadastro não está ativo.')
            require(value['status_conta']=='ATIVA',409,'CONTA_INATIVA','A conta não está ativa.')
        return value

    def clients(self):
        with self.db.connect() as db:return {'itens':many(db,'SELECT id_cliente,nome_completo,status_cadastro FROM clientes ORDER BY id_cliente')}

    def client_details(self,client):
        with self.db.connect() as db:
            value=self.client(db,client)
            value['endereco']=one(db,'SELECT * FROM enderecos WHERE id_endereco=?',(value['id_endereco'],))
            prof=one(db,'SELECT * FROM dados_profissionais WHERE id_cliente=?',(client,))
            value['dados_profissionais']=dto(prof) if prof else None
            return value

    def professional_data(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            prof=one(db,'SELECT * FROM dados_profissionais WHERE id_cliente=?',(client,))
            require(prof,404,'DADOS_PROFISSIONAIS_AUSENTES','Dados profissionais não cadastrados para este cliente.')
            return dto(prof)

    def validate_active_account(self,client,account_id):
        with self.db.connect() as db:
            return dto(self.account(db,account_id,client,active=True))

    def tax_refund(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            record=one(db,'SELECT * FROM restituicoes_ir WHERE id_cliente=?',(client,))
            return {'possui_restituicao':bool(record),'restituicao':dto(record) if record else None}

    def accounts(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            ids=many(db,'SELECT id_conta FROM contas WHERE id_cliente=? ORDER BY id_conta',(client,))
            return {'itens':[dto(self.account(db,r['id_conta'],client)) for r in ids]}

    def default_account(self,client,preferred_id=None):
        with self.db.connect() as db:
            self.client(db,client)
            if preferred_id is not None:
                row=one(db,'SELECT id_conta FROM contas WHERE id_conta=? AND id_cliente=?',(preferred_id,client))
                require(row,403,'TITULAR_DIVERGENTE','Escolha uma conta do cliente selecionado.')
                return dto(self.account(db,row['id_conta'],client))
            row=one(db,"SELECT id_conta FROM contas WHERE id_cliente=? AND status_conta='ATIVA' ORDER BY id_conta LIMIT 1",(client,))
            return dto(self.account(db,row['id_conta'],client)) if row else None

    def account_details(self,account,client):
        with self.db.connect() as db:return dto(self.account(db,account,client))

    def statement(self,account,client,limit):
        with self.db.connect() as db:
            value=self.account(db,account,client)
            return {'id_conta':account,'saldo_atual':reais(value['saldo_atual']),'itens':[dto(r) for r in many(db,'SELECT * FROM transacoes WHERE id_conta=? ORDER BY ocorrida_em DESC,id_transacao DESC LIMIT ?',(account,limit))]}

    def keys(self,account,client):
        with self.db.connect() as db:
            self.account(db,account,client)
            return {'itens':many(db,'SELECT * FROM chaves_pix WHERE id_conta=? ORDER BY id_chave_pix',(account,))}
