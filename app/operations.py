"""Operações do modelo básico; sem motor ou estruturas regulatórias antecipadas."""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from decimal import Decimal
from app.database import one, many, stamp
from app.models import cents, reais, MAX_MONEY

EXTERNAL_TERMS = {
    'CAIXA_FGTS': {
        'entidade': 'Caixa',
        'titulo': 'Consulta de Saldo FGTS (Caixa)',
        'versao_termo': 'TERMO_CAIXA_FGTS_V1',
        'finalidade': 'Autorizo o Banestes a consultar meu saldo disponível do FGTS e adesão ao Saque-Aniversário junto à Caixa para avaliar elegibilidade ao Saque FGTS.',
    },
    'RECEITA_IRPF': {
        'entidade': 'Receita Federal',
        'titulo': 'Consulta de Restituição IRPF (Receita Federal)',
        'versao_termo': 'TERMO_RECEITA_IRPF_V1',
        'finalidade': 'Autorizo o Banestes a consultar a situação e o valor da minha restituição de Imposto de Renda junto à Receita Federal para avaliar elegibilidade à Antecipação de Crédito.',
    },
    'OPEN_FINANCE': {
        'entidade': 'Bacen',
        'titulo': 'Compartilhamento Open Finance',
        'versao_termo': 'TERMO_OPEN_FINANCE_V1',
        'finalidade': 'Autorizo o Banestes a consultar minhas obrigações financeiras via Open Finance para composição do Painel de Dívidas.',
    },
    'SCR': {
        'entidade': 'Bacen',
        'titulo': 'Consulta ao SCR (Banco Central)',
        'versao_termo': 'TERMO_SCR_BACEN_V1',
        'finalidade': 'Autorizo o Banestes a consultar minha carteira de crédito no Sistema de Informações de Crédito (SCR) do Banco Central.',
    },
}


OFFER_CATALOG = (
    ('CONSIGNADO', 'Consignado', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Empréstimo Consignado (Res. BCB nº 602).'),
    ('EMPRESTIMO_CLT', 'Empréstimo CLT', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Empréstimo CLT (Res. BCB nº 602).'),
    ('CREDITO_PESSOAL', 'Crédito Pessoal', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Crédito Pessoal (Res. BCB nº 602).'),
    ('ANTECIPACAO_CREDITO', 'Antecipação de Crédito', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Antecipação de Crédito (13º / IR) (Res. BCB nº 602).'),
    ('CREDITO_IMOBILIARIO', 'Crédito Imobiliário', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Crédito Imobiliário (Res. BCB nº 602).'),
    ('FINANCIAMENTO_VEICULOS_BENS', 'Financiamento de Veículos/Bens', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Financiamento de Veículos/Bens (Res. BCB nº 602).'),
    ('SAQUE_FGTS', 'Saque FGTS', 'BCB_602', 'TERMO_OFERTAS_602_V1', 'Manifestação individual sobre o recebimento de ofertas de Saque FGTS (Res. BCB nº 602).'),
    ('CREDITO_NO_PIX', 'Ofertas de crédito no Pix (Cartão de crédito)', 'BCB_603', 'TERMO_OFERTAS_603_PIX_V1', 'Manifestação específica e individual sobre ofertas de crédito na iniciação do Pix (Res. BCB nº 603).'),
)
OFFER_BY_CODE = {
    code: {'tipo_oferta': code, 'nome': name, 'norma_referencia': norm, 'versao_termo': term, 'finalidade': purpose}
    for code, name, norm, term, purpose in OFFER_CATALOG
}


def five_years_later(iso_utc):
    dt = datetime.fromisoformat(iso_utc.replace('Z', '+00:00'))
    try:
        future = dt.replace(year=dt.year + 5)
    except ValueError:
        future = dt.replace(year=dt.year + 5, day=28)
    return future.isoformat().replace('+00:00', 'Z')


def twenty_four_hours_later(iso_utc):
    dt = datetime.fromisoformat(iso_utc.replace('Z', '+00:00'))
    return (dt + timedelta(hours=24)).isoformat().replace('+00:00', 'Z')


def authorization_hash(payload):
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


class BusinessError(Exception):
    def __init__(self,status,code,message):
        self.status,self.code,self.message = status,code,message


def require(condition,status,code,message):
    if not condition:raise BusinessError(status,code,message)


def dto(record):
    fields={'saldo_atual','limite_cheque_especial','valor','saldo_apos_operacao','limite_total','limite_disponivel','valor_solicitado','valor_liberado','valor_parcela','valor_principal','valor_juros','valor_total','valor_pago','salario_mensal','saldo_total','saldo_disponivel','valor_restituicao'}
    return {key:reais(value) if key in fields else bool(value) if key=='saque_aniversario_ativo' else format(Decimal(value)/10000,'.4f') if key=='taxa_juros_mensal' else value for key,value in record.items()}


class Operations:
    def __init__(self, database):
        self.db = database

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

    def has_active_authorization(self,db,client,servico):
        latest=one(db,'SELECT acao FROM autorizacoes_servicos_externos WHERE id_cliente=? AND servico_externo=? ORDER BY id_autorizacao DESC LIMIT 1',(client,servico))
        return bool(latest and latest['acao']=='CONCEDIDA')

    def _offer_consent_state(self,db,client):
        rows=many(db,'SELECT * FROM consentimentos_ofertas WHERE id_cliente=? ORDER BY id_consentimento DESC',(client,))
        latest={}
        for row in rows:
            if row['tipo_oferta'] not in latest:
                latest[row['tipo_oferta']]=row
        return rows,latest

    def has_offer_authorization(self,db,client,tipo_oferta):
        latest=one(db,'SELECT acao FROM consentimentos_ofertas WHERE id_cliente=? AND tipo_oferta=? ORDER BY id_consentimento DESC LIMIT 1',(client,tipo_oferta))
        return bool(latest and latest['acao']=='AUTORIZADA')

    def offer_preferences_flags(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows,latest=self._offer_consent_state(db,client)
            pix_row=latest.get('CREDITO_NO_PIX')
            return {
                'preferencias_ofertas_pendentes':len(rows)==0,
                'credito_no_pix_autorizado':bool(pix_row and pix_row['acao']=='AUTORIZADA'),
            }

    def get_offer_preferences(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows,latest=self._offer_consent_state(db,client)
        itens=[]
        for code,name,norm,term,purpose in OFFER_CATALOG:
            row=latest.get(code)
            status=row['acao'] if row else 'NAO_CONFIGURADA'
            itens.append({
                'tipo_oferta':code,'nome':name,'norma_referencia':norm,'versao_termo':term,'finalidade':purpose,
                'status_atual':status,'autorizada':status=='AUTORIZADA',
                'atualizado_em':row['ocorrido_em'] if row else None,
                'carencia_ate':row['carencia_ate'] if row and status=='AUTORIZADA' else None,
                'evidencia_id':row['evidencia_id'] if row else None,
            })
        historico=[{**row,'nome':OFFER_BY_CODE[row['tipo_oferta']]['nome']} for row in rows]
        pix_ok=bool(latest.get('CREDITO_NO_PIX') and latest['CREDITO_NO_PIX']['acao']=='AUTORIZADA')
        return {
            'data_referencia':'2027-07-01',
            'vigencia_resolucoes':{'bcb_602':'2027-03-31','bcb_603':'2027-07-01','em_vigor':True},
            'pendente_configuracao_inicial':len(rows)==0,
            'credito_no_pix_autorizado':pix_ok,
            'caminho_alteracao':'Menu → Preferências de Ofertas',
            'itens':itens,
            'historico':historico,
        }

    def record_offer_preferences(self,client,escolhas,correlation_id,ip_origem,user_agent):
        ip=(ip_origem or '127.0.0.1')[:64];ua=(user_agent or 'desconhecido')[:180]
        canal='APP_BANESTES';metodo='SESSAO_APP_DEMO'
        recorded=[]
        with self.db.transaction() as db:
            self.client(db,client)
            _,latest=self._offer_consent_state(db,client)
            for item in escolhas:
                code=item.tipo_oferta;meta=OFFER_BY_CODE.get(code)
                require(meta,422,'TIPO_OFERTA_INVALIDO','Modalidade de oferta inválida.')
                prev=latest.get(code)
                prev_action=prev['acao'] if prev else None
                if prev_action is None:
                    acao='AUTORIZADA' if item.autorizada else 'RECUSADA'
                elif prev_action=='AUTORIZADA' and not item.autorizada:
                    acao='REVOGADA'
                elif prev_action!='AUTORIZADA' and item.autorizada:
                    acao='AUTORIZADA'
                else:
                    continue
                evidencia_id=str(uuid4());ocorrido_em=stamp();retencao_ate=five_years_later(ocorrido_em)
                carencia_ate=twenty_four_hours_later(ocorrido_em) if code=='CREDITO_NO_PIX' and acao=='AUTORIZADA' else None
                digest=authorization_hash({
                    'evidencia_id':evidencia_id,'correlation_id':correlation_id,'id_cliente':client,
                    'tipo_oferta':code,'norma_referencia':meta['norma_referencia'],'acao':acao,
                    'carencia_ate':carencia_ate,'versao_termo':meta['versao_termo'],'finalidade':meta['finalidade'],
                    'canal':canal,'metodo_autenticacao':metodo,'ip_origem':ip,'user_agent':ua,
                    'ocorrido_em':ocorrido_em,'retencao_ate':retencao_ate,
                })
                cursor=db.execute(
                    """INSERT INTO consentimentos_ofertas
                       (evidencia_id,correlation_id,id_cliente,tipo_oferta,norma_referencia,acao,carencia_ate,versao_termo,finalidade,canal,metodo_autenticacao,ip_origem,user_agent,ocorrido_em,retencao_ate,hash_sha256)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (evidencia_id,correlation_id,client,code,meta['norma_referencia'],acao,carencia_ate,meta['versao_termo'],meta['finalidade'],canal,metodo,ip,ua,ocorrido_em,retencao_ate,digest),
                )
                saved=one(db,'SELECT * FROM consentimentos_ofertas WHERE id_consentimento=?',(cursor.lastrowid,))
                recorded.append({**saved,'nome':meta['nome']})
        state_data=self.get_offer_preferences(client)
        state_data['eventos_registrados']=recorded
        return state_data

    def require_external_authorization(self,client,servico):
        term=EXTERNAL_TERMS.get(servico)
        require(term,422,'SERVICO_EXTERNO_INVALIDO','Serviço externo inválido.')
        with self.db.connect() as db:
            self.client(db,client)
            require(self.has_active_authorization(db,client,servico),403,'AUTORIZACAO_EXTERNA_NECESSARIA',f"É necessária sua autorização prévia para consultar {term['titulo']}.")

    def list_external_authorizations(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            rows=many(db,'SELECT * FROM autorizacoes_servicos_externos WHERE id_cliente=? ORDER BY id_autorizacao DESC',(client,))
        latest_by_service={}
        for row in rows:
            if row['servico_externo'] not in latest_by_service:
                latest_by_service[row['servico_externo']]=row
        ativas=[]
        for servico,row in latest_by_service.items():
            if row['acao']=='CONCEDIDA':
                term=EXTERNAL_TERMS[servico]
                ativas.append({**row,'entidade':term['entidade'],'titulo':term['titulo']})
        historico=[{**row,'entidade':EXTERNAL_TERMS[row['servico_externo']]['entidade'],'titulo':EXTERNAL_TERMS[row['servico_externo']]['titulo']} for row in rows]
        catalogo=[{'servico_externo':k,'entidade':v['entidade'],'titulo':v['titulo'],'versao_termo':v['versao_termo'],'finalidade':v['finalidade'],'ativa':k in latest_by_service and latest_by_service[k]['acao']=='CONCEDIDA'} for k,v in EXTERNAL_TERMS.items() if k in ('CAIXA_FGTS','RECEITA_IRPF')]
        return {'ativas':ativas,'historico':historico,'catalogo':catalogo}

    def record_external_authorization(self,client,servico,acao,correlation_id,ip_origem,user_agent):
        term=EXTERNAL_TERMS.get(servico)
        require(term,422,'SERVICO_EXTERNO_INVALIDO','Serviço externo inválido.')
        evidencia_id=str(uuid4());ocorrido_em=stamp();retencao_ate=five_years_later(ocorrido_em)
        ip=(ip_origem or '127.0.0.1')[:64];ua=(user_agent or 'desconhecido')[:180]
        canal='APP_BANESTES';metodo='SESSAO_APP_DEMO'
        digest=authorization_hash({
            'evidencia_id':evidencia_id,'correlation_id':correlation_id,'id_cliente':client,
            'servico_externo':servico,'acao':acao,'versao_termo':term['versao_termo'],
            'finalidade':term['finalidade'],'canal':canal,'metodo_autenticacao':metodo,
            'ip_origem':ip,'user_agent':ua,'ocorrido_em':ocorrido_em,'retencao_ate':retencao_ate,
        })
        with self.db.transaction() as db:
            self.client(db,client)
            active=self.has_active_authorization(db,client,servico)
            if acao=='CONCEDIDA':
                require(not active,409,'AUTORIZACAO_JA_ATIVA','Este serviço externo já está autorizado para o cliente.')
            else:
                require(active,409,'AUTORIZACAO_INATIVA','Não há autorização ativa deste serviço para revogar.')
            cursor=db.execute(
                """INSERT INTO autorizacoes_servicos_externos
                   (evidencia_id,correlation_id,id_cliente,servico_externo,acao,versao_termo,finalidade,canal,metodo_autenticacao,ip_origem,user_agent,ocorrido_em,retencao_ate,hash_sha256)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (evidencia_id,correlation_id,client,servico,acao,term['versao_termo'],term['finalidade'],canal,metodo,ip,ua,ocorrido_em,retencao_ate,digest),
            )
            saved=one(db,'SELECT * FROM autorizacoes_servicos_externos WHERE id_autorizacao=?',(cursor.lastrowid,))
        return {**saved,'entidade':term['entidade'],'titulo':term['titulo']}

    def fgts(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            record=one(db,'SELECT * FROM saldos_fgts WHERE id_cliente=?',(client,))
            return {'possui_fgts':bool(record),'fgts':dto(record) if record else None}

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

    def lookup(self,key,client):
        with self.db.connect() as db:
            record=one(db,'SELECT p.*,c.id_cliente,c.status_conta,l.nome_completo,l.status_cadastro FROM chaves_pix p JOIN contas c USING(id_conta) JOIN clientes l USING(id_cliente) WHERE p.valor_chave=? AND p.ativa=1',(key,))
            require(record,404,'CHAVE_AUSENTE','Chave fictícia inexistente ou inativa.')
            require(record['id_cliente']!=client,422,'MESMO_TITULAR','Não é permitido enviar Pix para o próprio titular.')
            require(record['status_conta']=='ATIVA' and record['status_cadastro']=='ATIVO',409,'DESTINO_INATIVO','O destino não está ativo.')
            pix_credit_ok=self.has_offer_authorization(db,client,'CREDITO_NO_PIX')
            card=one(db,"SELECT * FROM cartoes_credito WHERE id_cliente=? AND status_cartao='ATIVO' ORDER BY id_cartao LIMIT 1",(client,)) if pix_credit_ok else None
            return {
                'id_chave_pix':record['id_chave_pix'],
                'id_conta_destino':record['id_conta'],
                'destinatario':{'id_cliente':record['id_cliente'],'nome_completo':record['nome_completo']},
                'ativa':True,
                'credito_no_pix_autorizado':pix_credit_ok,
                'cartao_credito_disponivel':dto(card) if card else None,
            }

    def transfer(self,client,body,identified):
        value=cents(body.valor)
        require(0<value<=MAX_MONEY,422,'VALOR_INVALIDO','Informe valor positivo, dentro do limite permitido.')
        require(identified['id_conta_destino']==body.id_conta_destino_confirmada,409,'DESTINO_ALTERADO','Confira novamente o destinatário.')
        require(identified['destinatario']['id_cliente']!=client,422,'MESMO_TITULAR','Não é permitido enviar Pix para o próprio titular.')
        require(body.id_conta_origem!=body.id_conta_destino_confirmada,422,'MESMA_CONTA','Escolha uma conta de destino diferente.')
        with self.db.transaction() as db:
            # Releitura dentro da transação evita troca de chave/estado após a consulta HTTP.
            key=one(db,'SELECT * FROM chaves_pix WHERE id_chave_pix=? AND ativa=1',(identified['id_chave_pix'],))
            require(key and key['id_conta']==body.id_conta_destino_confirmada and key['valor_chave']==body.chave_pix_destino,409,'DESTINO_ALTERADO','Confira novamente o destinatário.')
            source=self.account(db,body.id_conta_origem,client,True)
            destination=self.account(db,key['id_conta'],identified['destinatario']['id_cliente'],True)
            require(destination['id_cliente']!=client,422,'MESMO_TITULAR','Não é permitido enviar Pix para o próprio titular.')
            require(destination['saldo_atual']+value<=MAX_MONEY,422,'LIMITE_MONETARIO','O saldo de destino ultrapassaria o limite do modelo.')
            e2e=str(uuid4());destination_balance=destination['saldo_atual']+value
            own_key=one(db,'SELECT valor_chave FROM chaves_pix WHERE id_conta=? AND ativa=1 ORDER BY id_chave_pix LIMIT 1',(source['id_conta'],))
            if body.forma_pagamento=='CARTAO_CREDITO':
                require(self.has_offer_authorization(db,client,'CREDITO_NO_PIX'),403,'CREDITO_NO_PIX_NAO_AUTORIZADO','Autorize ofertas de crédito no Pix (Res. BCB nº 603) em Preferências de Ofertas para usar o cartão no Pix.')
                if body.id_cartao is not None:
                    card=one(db,'SELECT * FROM cartoes_credito WHERE id_cartao=?',(body.id_cartao,))
                    require(card,404,'CARTAO_AUSENTE','Cartão de crédito não encontrado.')
                    require(card['id_cliente']==client,403,'TITULAR_DIVERGENTE','O cartão não pertence ao cliente selecionado.')
                else:
                    card=one(db,"SELECT * FROM cartoes_credito WHERE id_cliente=? AND status_cartao='ATIVO' ORDER BY id_cartao LIMIT 1",(client,))
                    require(card,404,'CARTAO_AUSENTE','Nenhum cartão de crédito ativo encontrado para este cliente.')
                require(card['status_cartao']=='ATIVO',409,'CARTAO_INATIVO','O cartão de crédito não está ativo.')
                require(card['limite_disponivel']>=value,422,'LIMITE_CARTAO_INSUFICIENTE','Limite disponível no cartão insuficiente; nenhum Pix foi feito.')
                new_limit=card['limite_disponivel']-value
                db.execute('UPDATE cartoes_credito SET limite_disponivel=? WHERE id_cartao=?',(new_limit,card['id_cartao']))
                db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?',(destination_balance,destination['id_conta']))
                credit=self.db.ledger(db,destination['id_conta'],'PIX_RECEBIDO','CREDITO',value,destination_balance,e2e,own_key['valor_chave'] if own_key else None)
                updated_card=one(db,'SELECT * FROM cartoes_credito WHERE id_cartao=?',(card['id_cartao'],))
                return {'codigo_e2e_pix':e2e,'forma_pagamento':'CARTAO_CREDITO','debito':None,'credito':dto(credit),'saldo_origem':reais(source['saldo_atual']),'cartao':dto(updated_card)}
            require(source['saldo_atual']>=value,422,'SALDO_INSUFICIENTE','Saldo insuficiente; nenhum Pix foi feito.')
            source_balance=source['saldo_atual']-value
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?',(source_balance,source['id_conta']))
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?',(destination_balance,destination['id_conta']))
            debit=self.db.ledger(db,source['id_conta'],'PIX_ENVIADO','DEBITO',value,source_balance,e2e,body.chave_pix_destino)
            credit=self.db.ledger(db,destination['id_conta'],'PIX_RECEBIDO','CREDITO',value,destination_balance,e2e,own_key['valor_chave'] if own_key else None)
        return {'codigo_e2e_pix':e2e,'forma_pagamento':'SALDO_CONTA','debito':dto(debit),'credito':dto(credit),'saldo_origem':reais(source_balance)}

    def products(self,client,kind):
        with self.db.connect() as db:
            self.client(db,client)
            table,order=('cartoes_credito','id_cartao') if kind=='cartoes' else ('emprestimos','id_emprestimo')
            return {'itens':[dto(r) for r in many(db,f'SELECT * FROM {table} WHERE id_cliente=? ORDER BY {order}',(client,))]}

    def installments(self,loan,client):
        with self.db.connect() as db:
            value=one(db,'SELECT * FROM emprestimos WHERE id_emprestimo=?',(loan,))
            require(value,404,'EMPRESTIMO_AUSENTE','Empréstimo fictício não encontrado.')
            require(value['id_cliente']==client,403,'TITULAR_DIVERGENTE','O empréstimo não pertence ao cliente selecionado.')
            return {'id_emprestimo':loan,'itens':[dto(r) for r in many(db,'SELECT * FROM parcelas_emprestimo WHERE id_emprestimo=? ORDER BY numero_parcela',(loan,))]}

    def _evaluate_anticipation(self,prof,ir_data):
        today=datetime.now(timezone.utc).date()
        vinculo=prof.get('tipo_vinculo') if prof else None
        banco_sal=prof.get('banco_recebimento_salario') if prof else None
        dec_ok=False;avos=0;dec_teto='0.00';dec_motivo=None
        if not prof or vinculo not in ('CLT_PRIVADO','CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS'):
            dec_motivo='Vínculo sem direito a 13º salário'
        elif banco_sal!='BANESTES':
            dec_motivo='Salário recebido em outro banco'
        else:
            admissao_raw=prof.get('data_admissao')
            try:admissao=date.fromisoformat(admissao_raw) if admissao_raw else None
            except ValueError:admissao=None
            if not admissao or (today-admissao).days<90:
                dec_motivo='Requer mínimo de 90 dias de admissão'
            else:
                avos=12 if admissao.year<today.year else max(0,12-admissao.month+(1 if admissao.day<=15 else 0))
                if avos<=0:dec_motivo='Sem avos de 13º no ano corrente'
                else:
                    dec_ok=True
                    dec_teto=reais(int((Decimal(cents(prof['salario_mensal']))*Decimal(avos)/Decimal(12)*Decimal('0.70')).quantize(Decimal('1'))))
        decimo={'elegivel':dec_ok,'avos_13':avos,'teto_estimado':dec_teto,'motivo_indisponibilidade':dec_motivo}
        rest=(ir_data or {}).get('restituicao')
        ir_ok=False;ir_teto='0.00';ir_motivo=None
        if not (ir_data or {}).get('possui_restituicao') or not rest or cents(rest.get('valor_restituicao','0.00'))<=0:
            ir_motivo='Sem restituição de IR a receber'
        elif rest.get('status_lote')!='A_RECEBER':
            ir_motivo='Restituição já paga ou em malha fina'
        elif rest.get('banco_destino_restituicao')!='BANESTES':
            ir_motivo=f"Restituição direcionada para {rest.get('banco_destino_restituicao')}"
        else:
            ir_ok=True
            ir_teto=reais(int((Decimal(cents(rest['valor_restituicao']))*Decimal('0.70')).quantize(Decimal('1'))))
        ir={'elegivel':ir_ok,'teto_estimado':ir_teto,'motivo_indisponibilidade':ir_motivo}
        if dec_ok and ir_ok:resumo='13º Salário e Restituição IR disponíveis'
        elif dec_ok:resumo=f'13º Salário disponível · IR: {ir_motivo}'
        elif ir_ok:resumo=f'Restituição IR disponível · 13º: {dec_motivo}'
        else:resumo=None
        return {'decimo_terceiro':decimo,'restituicao_ir':ir,'resumo':resumo}

    def catalog_loan_modalities(self):
        with self.db.connect() as db:
            rows=many(db,'SELECT id_modalidade,codigo,nome,descricao,ordem_exibicao FROM modalidades_emprestimo WHERE ativa=1 ORDER BY ordem_exibicao,id_modalidade')
        return {'itens':rows}

    def get_modality(self,codigo):
        with self.db.connect() as db:
            row=one(db,'SELECT id_modalidade,codigo,nome,descricao,ordem_exibicao FROM modalidades_emprestimo WHERE codigo=? AND ativa=1',(codigo,))
        require(row,404,'MODALIDADE_AUSENTE','Modalidade de empréstimo não encontrada.')
        return row

    def loan_modality_eligibility(self,codigo,prof=None,fgts_data=None,ir_data=None):
        row=self.get_modality(codigo)
        vinculo=prof.get('tipo_vinculo') if prof else None
        elegivel=True;diferenciada=False;motivo=None;detalhes=None;dados_externos=None
        if codigo=='CONSIGNADO':
            elegivel=vinculo in ('CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS')
            diferenciada=vinculo=='CLT_PUBLICO'
            if not elegivel:motivo='Requer vínculo elegível ao consignado'
        elif codigo=='EMPRESTIMO_CLT':
            elegivel=vinculo in ('CLT_PRIVADO','CLT_PUBLICO')
            diferenciada=vinculo=='CLT_PUBLICO'
            if not elegivel:motivo='Disponível apenas para vínculo CLT'
        elif codigo=='ANTECIPACAO_CREDITO':
            antecipacao=self._evaluate_anticipation(prof,ir_data)
            elegivel=antecipacao['decimo_terceiro']['elegivel'] or antecipacao['restituicao_ir']['elegivel']
            detalhes=antecipacao
            dados_externos={'restituicao_ir':ir_data}
            if not elegivel:motivo=f"13º: {antecipacao['decimo_terceiro']['motivo_indisponibilidade']} · IR: {antecipacao['restituicao_ir']['motivo_indisponibilidade']}"
        elif codigo=='SAQUE_FGTS':
            fgts_obj=(fgts_data or {}).get('fgts')
            has_fgts=bool((fgts_data or {}).get('possui_fgts') and fgts_obj and fgts_obj.get('saque_aniversario_ativo') and cents(fgts_obj.get('saldo_disponivel','0.00'))>0)
            elegivel=has_fgts
            dados_externos={'fgts':fgts_data}
            if not elegivel:motivo='Sem saldo FGTS elegível'
        result={
            'id_modalidade':row['id_modalidade'],'codigo':codigo,'nome':row['nome'],'descricao':row['descricao'],
            'elegivel':elegivel,'condicao_diferenciada':diferenciada,'motivo_indisponibilidade':motivo,
        }
        if detalhes is not None:result['detalhes']=detalhes
        if dados_externos is not None:result['dados_externos']=dados_externos
        return result
