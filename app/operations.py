"""Operações do modelo básico; sem motor ou estruturas regulatórias antecipadas."""
from datetime import date, datetime, timezone
from uuid import uuid4
from decimal import Decimal
from app.database import one, many
from app.models import cents, reais, MAX_MONEY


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
            fgts=one(db,'SELECT * FROM saldos_fgts WHERE id_cliente=?',(client,))
            ir=one(db,'SELECT * FROM restituicoes_ir WHERE id_cliente=?',(client,))
            value['dados_profissionais']=dto(prof) if prof else None
            value['saldo_fgts']=dto(fgts) if fgts else None
            value['restituicao_ir']=dto(ir) if ir else None
            return value

    def professional_data(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            prof=one(db,'SELECT * FROM dados_profissionais WHERE id_cliente=?',(client,))
            require(prof,404,'DADOS_PROFISSIONAIS_AUSENTES','Dados profissionais não cadastrados para este cliente.')
            return dto(prof)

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
            return {'id_chave_pix':record['id_chave_pix'],'id_conta_destino':record['id_conta'],'destinatario':{'id_cliente':record['id_cliente'],'nome_completo':record['nome_completo']},'ativa':True}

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
            require(source['saldo_atual']>=value,422,'SALDO_INSUFICIENTE','Saldo insuficiente; nenhum Pix foi feito.')
            require(destination['saldo_atual']+value<=MAX_MONEY,422,'LIMITE_MONETARIO','O saldo de destino ultrapassaria o limite do modelo.')
            e2e=str(uuid4());source_balance=source['saldo_atual']-value;destination_balance=destination['saldo_atual']+value
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?',(source_balance,source['id_conta']))
            db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?',(destination_balance,destination['id_conta']))
            debit=self.db.ledger(db,source['id_conta'],'PIX_ENVIADO','DEBITO',value,source_balance,e2e,body.chave_pix_destino)
            own_key=one(db,'SELECT valor_chave FROM chaves_pix WHERE id_conta=? AND ativa=1 ORDER BY id_chave_pix LIMIT 1',(source['id_conta'],))
            credit=self.db.ledger(db,destination['id_conta'],'PIX_RECEBIDO','CREDITO',value,destination_balance,e2e,own_key['valor_chave'] if own_key else None)
        return {'codigo_e2e_pix':e2e,'debito':dto(debit),'credito':dto(credit),'saldo_origem':reais(source_balance)}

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

    def loan_modalities(self,prof,fgts_data,ir_data=None):
        vinculo=prof.get('tipo_vinculo') if prof else None
        fgts_obj=(fgts_data or {}).get('fgts')
        has_fgts=bool((fgts_data or {}).get('possui_fgts') and fgts_obj and fgts_obj.get('saque_aniversario_ativo') and cents(fgts_obj.get('saldo_disponivel','0.00'))>0)
        antecipacao=self._evaluate_anticipation(prof,ir_data)
        with self.db.connect() as db:
            rows=many(db,'SELECT * FROM modalidades_emprestimo WHERE ativa=1 ORDER BY ordem_exibicao,id_modalidade')
        items=[]
        for row in rows:
            code=row['codigo'];elegivel=True;diferenciada=False;motivo=None;detalhes=None
            if code=='CONSIGNADO':
                elegivel=vinculo in ('CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS')
                diferenciada=vinculo=='CLT_PUBLICO'
                if not elegivel:motivo='Requer vínculo elegível ao consignado'
            elif code=='EMPRESTIMO_CLT':
                elegivel=vinculo in ('CLT_PRIVADO','CLT_PUBLICO')
                diferenciada=vinculo=='CLT_PUBLICO'
                if not elegivel:motivo='Disponível apenas para vínculo CLT'
            elif code=='ANTECIPACAO_CREDITO':
                elegivel=antecipacao['decimo_terceiro']['elegivel'] or antecipacao['restituicao_ir']['elegivel']
                detalhes=antecipacao
                if not elegivel:motivo=f"13º: {antecipacao['decimo_terceiro']['motivo_indisponibilidade']} · IR: {antecipacao['restituicao_ir']['motivo_indisponibilidade']}"
            elif code=='SAQUE_FGTS':
                elegivel=has_fgts
                if not elegivel:motivo='Sem saldo FGTS elegível'
            item={'id_modalidade':row['id_modalidade'],'codigo':code,'nome':row['nome'],'descricao':row['descricao'],'elegivel':elegivel,'condicao_diferenciada':diferenciada,'motivo_indisponibilidade':motivo}
            if detalhes is not None:item['detalhes']=detalhes
            items.append(item)
        return {'itens':items}
