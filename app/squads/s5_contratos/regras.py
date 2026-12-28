"""Squad 5 · Contratos, parcelas, Pix e bloqueio do FGTS."""
from uuid import uuid4
from app.database import one, many, stamp
from app.models import cents, reais, MAX_MONEY
from app.nucleo.comum import BusinessError, dto, require


class Contratos:
    def fgts(self,client):
        with self.db.connect() as db:
            self.client(db,client)
            record=one(db,'SELECT * FROM saldos_fgts WHERE id_cliente=?',(client,))
            return {'possui_fgts':bool(record),'fgts':dto(record) if record else None}

    def block_caixa_fgts(self,client,valor_bloqueio_str,referencia=None):
        """Repetir o pedido com a mesma referência devolve o bloqueio já feito, sem descontar o FGTS de novo."""
        referencia=referencia or str(uuid4())
        block_cents=cents(valor_bloqueio_str)
        require(0<block_cents<=MAX_MONEY,422,'VALOR_INVALIDO','Informe um valor de bloqueio válido.')
        with self.db.transaction() as db:
            self.client(db,client)
            record=one(db,'SELECT * FROM saldos_fgts WHERE id_cliente=?',(client,))
            feito=one(db,'SELECT * FROM bloqueios_fgts WHERE referencia=?',(referencia,))
            if feito:
                require(feito['id_cliente']==client and feito['valor_bloqueado']==block_cents,409,'BLOQUEIO_DIVERGENTE','Já existe um bloqueio com esta referência e outro valor.')
                return self._bloqueio_dto(feito,record['saldo_disponivel'],record['saldo_total'])
            require(record and record['saque_aniversario_ativo']==1,422,'FGTS_INELEGIVEL','Cliente sem adesão ativa ao Saque-Aniversário FGTS na Caixa.')
            require(record['saldo_disponivel']>=block_cents,422,'SALDO_FGTS_INSUFICIENTE','Saldo FGTS disponível na Caixa insuficiente para o bloqueio solicitado.')
            new_avail=record['saldo_disponivel']-block_cents
            db.execute('UPDATE saldos_fgts SET saldo_disponivel=?,atualizado_em=? WHERE id_cliente=?',(new_avail,stamp(),client))
            db.execute('INSERT INTO bloqueios_fgts(id_cliente,referencia,codigo_trava_caixa,valor_bloqueado,ocorrido_em) VALUES(?,?,?,?,?)',(client,referencia,'TRV-FGTS-'+str(uuid4())[:8].upper(),block_cents,stamp()))
            feito=one(db,'SELECT * FROM bloqueios_fgts WHERE referencia=?',(referencia,))
        return self._bloqueio_dto(feito,new_avail,record['saldo_total'])

    def _bloqueio_dto(self,bloqueio,disponivel,total):
        return {
            'id_cliente':bloqueio['id_cliente'],
            'codigo_trava_caixa':bloqueio['codigo_trava_caixa'],
            'valor_bloqueado':reais(bloqueio['valor_bloqueado']),
            'saldo_disponivel_restante':reais(disponivel),
            'saldo_total':reais(total),
        }

    def lookup(self,key,client):
        with self.db.connect() as db:
            record=one(db,'SELECT p.*,c.id_cliente,c.status_conta,l.nome_completo,l.status_cadastro FROM chaves_pix p JOIN contas c USING(id_conta) JOIN clientes l USING(id_cliente) WHERE p.valor_chave=? AND p.ativa=1',(key,))
            require(record,404,'CHAVE_AUSENTE','Chave fictícia inexistente ou inativa.')
            require(record['id_cliente']!=client,422,'MESMO_TITULAR','Não é permitido enviar Pix para o próprio titular.')
            require(record['status_conta']=='ATIVA' and record['status_cadastro']=='ATIVO',409,'DESTINO_INATIVO','O destino não está ativo.')
            pix_state=self.pix_credit_consent_status(db,client)
            card=one(db,"SELECT * FROM cartoes_credito WHERE id_cliente=? AND status_cartao='ATIVO' ORDER BY id_cartao LIMIT 1",(client,)) if pix_state['autorizado'] else None
            return {
                'id_chave_pix':record['id_chave_pix'],
                'id_conta_destino':record['id_conta'],
                'destinatario':{'id_cliente':record['id_cliente'],'nome_completo':record['nome_completo']},
                'ativa':True,
                'data_referencia':pix_state['data_referencia'],
                'credito_no_pix_autorizado':pix_state['autorizado'],
                'credito_no_pix_em_carencia':pix_state['em_carencia'],
                'credito_no_pix_liberado':pix_state['liberado'],
                'carencia_ate':pix_state['carencia_ate'],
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
                pix_state=self.pix_credit_consent_status(db,client)
                require(pix_state['autorizado'],403,'CREDITO_NO_PIX_NAO_AUTORIZADO','Autorize ofertas de crédito no Pix (Res. BCB nº 603) em Preferências de Ofertas para usar o cartão no Pix.')
                if pix_state['em_carencia']:
                    release_br='/'.join(reversed(pix_state['carencia_ate'][:10].split('-')))
                    raise BusinessError(403,'CARENCIA_24H_ATIVA',f'Carência obrigatória de 24 horas ativa (Res. BCB nº 603). O cartão de crédito no Pix será liberado em {release_br}.')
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
