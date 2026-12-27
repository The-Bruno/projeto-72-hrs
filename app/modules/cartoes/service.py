"""Cartões mantém limite e parcelas; Pix coordena o pagamento por HTTP."""
import json
from datetime import timedelta
from app.infrastructure.service import UseCases
from app.infrastructure.persistence.database import uid, canonical
from app.infrastructure.http.contracts import conferir
from app.modules.cartoes import repository as repo
from app.modules.cartoes.finance import quote, public
from app.modules.cartoes.clients import ClienteCartoes
from app.shared.finance import cents, stamp, parse_stamp, calendar_add
from app.shared.errors import require


class ServicoCartoes(UseCases):
    def context(self,db,ctx):
        item=repo.card(db,ctx)
        require(item,404,'RECURSO_NAO_ENCONTRADO','Cartão fictício não encontrado.')
        return dict(item,**repo.limits(db,item),politica=repo.policy(db,item['politica_versao']))

    async def contexto(self,ctx):return lambda db:self.context(db,ctx)
    async def regras(self,ctx):return lambda db:dict(repo.policy(db),exclusoes_custo=['IOF','SEGUROS','TARIFAS'],limite_comprometido='TOTAL_FINANCIADO_COM_JUROS')

    def saved(self,db,ctx,identifier,valid=True):
        item=repo.simulation(db,ctx,identifier)
        require(item,404,'RECURSO_NAO_ENCONTRADO','Simulação de cartão não encontrada nesta conta.')
        if valid:require(parse_stamp(item['expira_em'])>self.store.clock(),409,'SIMULACAO_EXPIRADA','Refaça a simulação do cartão.')
        return item

    async def simular(self,ctx,body):
        client=ClienteCartoes(self.http)
        query=(await client.get(ctx,f'/api/v1/pix/consultas/{body.consulta_id}/contexto'))['dados']
        require(query['valor_centavos']==cents(body.valor_brl),409,'CONTEXTO_DIVERGENTE','Valor diferente da consulta Pix confirmada.')
        with self.store.connect() as db:card=self.context(db,ctx)
        cotacao=quote(query['valor_centavos'],body.prazo_meses,card['politica'],self.store.clock())
        evaluation=await client.evaluate(ctx,{k:cotacao[k] for k in ('parcela_maxima_centavos','total_financiado_centavos','politica_versao')})
        decision=evaluation['dados']
        def write(db):
            current=self.context(db,ctx)
            require(current['versao']==card['versao'] and decision['revisao_dados']==ctx.revisao(db),409,'VERSAO_CONCORRENTE','Dados mudaram durante a simulação.')
            now=self.store.clock();identifier=uid();expiry=stamp(now+timedelta(seconds=card['politica']['validade_simulacao_segundos']))
            repo.save_simulation(db,dict(simulacao_cartao_id=identifier,cartao_id=card['cartao_id'],sessao_id=ctx.session,
                conta_id=ctx.account,consulta_id=body.consulta_id,**{k:v for k,v in cotacao.items() if k!='cronograma'},
                cronograma_json=canonical(cotacao['cronograma']),aprovada=int(decision['aprovada']),avaliacao_json=canonical(decision),
                versoes_contexto_json=canonical(dict(cartao=card['versao'],revisao=ctx.revisao(db))),criada_em=stamp(now),expira_em=expiry,correlation_id=ctx.correlation))
            return dict(public(cotacao),simulacao_cartao_id=identifier,aprovada=decision['aprovada'],resultado=decision['resultado'],
                motivos=decision['motivos'],antes=ctx.motor['prospectiva']['antes'],depois=ctx.motor['prospectiva']['depois'],
                parcela_maxima_segura=ctx.motor['prospectiva']['parcela_maxima_segura'],limite=public(repo.limits(db,current)),
                limite_apos_brl=round((current['limite_disponivel_centavos']-cotacao['total_financiado_centavos'])/100,2),expira_em=expiry)
        return write

    async def simulacao_contexto(self,ctx,identifier):
        with self.store.connect() as db:
            item=self.saved(db,ctx,identifier,False)
            existing=repo.reservation_query(db,ctx,item['consulta_id'])
        if existing:
            require(existing['simulacao_cartao_id']==identifier and existing['estado']!='CANCELADA',409,'RESERVA_CONFLITANTE','Reserva encerrada ou divergente.')
            return dict(item,reserva_existente=existing)
        require(parse_stamp(item['expira_em'])>self.store.clock(),409,'SIMULACAO_EXPIRADA','Refaça a simulação do cartão.')
        require(item['aprovada'],422,'SIMULACAO_NEGADA','Simulação de cartão não aprovada.')
        client=ClienteCartoes(self.http)
        await client.get(ctx,f"/api/v1/pix/consultas/{item['consulta_id']}/contexto")
        with self.store.connect() as db:
            card=self.context(db,ctx)
            require(card['politica_versao']==item['politica_versao'],409,'VERSAO_CONCORRENTE','A política do cartão mudou. Refaça a simulação.')
            policy=repo.policy(db,item['politica_versao'])
        # Política histórica não pode ser trocada silenciosamente na confirmação.
        cotacao=quote(item['valor_pix_centavos'],item['prazo_meses'],policy,parse_stamp(item['criada_em']))
        require(cotacao['total_financiado_centavos']==item['total_financiado_centavos'] and cotacao['taxa_mensal_decimal']==item['taxa_mensal_decimal'] and canonical(cotacao['cronograma'])==item['cronograma_json'],409,'VERSAO_CONCORRENTE','Política da cotação mudou.')
        result=await client.evaluate(ctx,dict({k:item[k] for k in ('parcela_maxima_centavos','total_financiado_centavos','politica_versao')},referencia_simulacao_id=identifier))
        if not result['dados']['aprovada']:
            reason=result['dados']['motivos'][0]
            require(False,422,reason['codigo'],reason['mensagem'])
        return dict(item,avaliacao_comprovada=dict(dados=result['dados'],comprovante=result['comprovante']))

    async def reservar(self,ctx,body):
        item=conferir(self.http,ctx,body.simulacao,'cartoes')['dados']
        capacity=conferir(self.http,ctx,body.capacidade,'motor_credito')['dados']
        require(body.aceito_condicoes,422,'CIENCIA_NECESSARIA','Confirme os custos e condições do cartão.')
        require(capacity['estado']=='ATIVA' and capacity['instrumento']=='CARTAO_PIX' and capacity['referencia_simulacao_id']==item['simulacao_cartao_id'],403,'COMPROVANTE_INVALIDO','Reserva de capacidade incompatível.')
        def write(db):
            saved=self.saved(db,ctx,item['simulacao_cartao_id'])
            existing=repo.reservation_query(db,ctx,saved['consulta_id'])
            if existing:
                require(existing['simulacao_cartao_id']==saved['simulacao_cartao_id'] and existing['estado']!='CANCELADA',409,'RESERVA_CONFLITANTE','Consulta já vinculada a outra reserva.')
                return existing
            card=self.context(db,ctx)
            require(card['politica_versao']==saved['politica_versao'],409,'VERSAO_CONCORRENTE','A política do cartão mudou.')
            require(card['status']=='ATIVO' and saved['total_financiado_centavos']<=card['limite_disponivel_centavos'],422,'LIMITE_CARTAO_INSUFICIENTE','Limite insuficiente para o total financiado.')
            now=stamp(self.store.clock())
            require(repo.advance_version(db,card['cartao_id'],card['versao'],now),409,'VERSAO_CONCORRENTE','Limite alterado por outra operação.')
            record=dict(reserva_id=uid(),cartao_id=card['cartao_id'],sessao_id=ctx.session,conta_id=ctx.account,
                consulta_id=saved['consulta_id'],simulacao_cartao_id=saved['simulacao_cartao_id'],reserva_capacidade_id=capacity['reserva_capacidade_id'],
                total_reservado_centavos=saved['total_financiado_centavos'],estado='RESERVADA',pix_id=None,
                chave_idempotencia='CARTAO:'+saved['consulta_id'],versao=1,criada_em=now,expira_em=saved['expira_em'],atualizada_em=now,correlation_id=ctx.correlation)
            repo.save_reservation(db,record)
            return record
        return write

    async def reserva(self,ctx,identifier):
        def read(db):
            item=repo.reservation(db,ctx,identifier)
            require(item,404,'RECURSO_NAO_ENCONTRADO','Reserva não encontrada nesta conta.')
            return item
        return read

    async def concluir(self,ctx,identifier,body,confirm):
        proof=conferir(self.http,ctx,body.resultado_pix,'operacoes_bancarias')['dados']
        def write(db):
            reservation=repo.reservation(db,ctx,identifier)
            require(reservation,404,'RECURSO_NAO_ENCONTRADO','Reserva não encontrada.')
            require(proof.get('consulta_id')==reservation['consulta_id'],403,'COMPROVANTE_INVALIDO','Resultado pertence a outra consulta.')
            existing=repo.operation_reservation(db,ctx,identifier)
            if confirm:
                require(proof.get('efetivado') and proof.get('forma_pagamento')=='CARTAO' and proof.get('reserva_cartao_id')==identifier,403,'COMPROVANTE_INVALIDO','Pagamento do cartão não comprovado.')
                require(reservation['estado']!='CANCELADA',409,'RESERVA_ENCERRADA','Reserva cancelada.')
                if existing:return existing
                saved=self.saved(db,ctx,reservation['simulacao_cartao_id'],False)
                require(proof['valor_centavos']==saved['valor_pix_centavos'],403,'COMPROVANTE_INVALIDO','Valor do pagamento divergente.')
                operation=uid();now=stamp(self.store.clock())
                record=dict(operacao_cartao_id=operation,cartao_id=saved['cartao_id'],sessao_id=ctx.session,conta_id=ctx.account,
                    consulta_id=saved['consulta_id'],reserva_id=identifier,simulacao_cartao_id=saved['simulacao_cartao_id'],pix_id=proof['pix_id'],
                    identificador_divida_canonico='CARTAO_PIX:'+operation,**{k:saved[k] for k in ('valor_pix_centavos','juros_centavos','total_financiado_centavos','prazo_meses','taxa_mensal_decimal','politica_versao')},
                    criada_em=now,correlation_id=ctx.correlation)
                repo.save_operation(db,record)
                for parcel in json.loads(saved['cronograma_json']):repo.save_parcel(db,dict(operacao_cartao_id=operation,**parcel))
                repo.transition(db,identifier,'CONFIRMADA',proof['pix_id'],now)
                ctx.incrementar_revisao(db)
                return record
            require(not existing and not proof.get('efetivado') and proof.get('ausencia_definitiva'),409,'EFEITO_NAO_DESCARTADO','Pagamento efetivado ou incerto não permite cancelamento.')
            repo.transition(db,identifier,'CANCELADA',None,stamp(self.store.clock()))
            return dict(reservation,estado='CANCELADA')
        return write

    async def operacoes(self,ctx):
        return lambda db:dict(itens=[public(item) for item in repo.operations(db,ctx)],limite=public(repo.limits(db,self.context(db,ctx))))

    async def parcelas(self,ctx,identifier):
        def read(db):
            item=repo.operation(db,ctx,identifier)
            require(item,404,'RECURSO_NAO_ENCONTRADO','Operação não encontrada nesta conta.')
            return dict(operacao=public(item),parcelas=[public(p) for p in repo.parcels(db,identifier)],limite=public(repo.limits(db,self.context(db,ctx))))
        return read

    async def exposicoes(self,ctx):
        def read(db):
            records=[];projections={}
            for item in repo.operations(db,ctx):
                parcels=repo.parcels(db,item['operacao_cartao_id'])
                open_items=[p for p in parcels if p['saldo_aberto_centavos']>0]
                if not open_items:continue
                records.append(dict(instituicao_id='BANESTES',contrato_origem_id='CARTAO_PIX:'+item['operacao_cartao_id'],
                    contrato_id=item['operacao_cartao_id'],produto_id='CARTAO_PIX',natureza='CARTAO_PIX',instrumento='CARTAO_PIX',
                    referencia_simulacao_id=item['simulacao_cartao_id'],competencia=self.store.clock().strftime('%Y-%m'),
                    saldo_centavos=sum(p['saldo_aberto_centavos'] for p in open_items),parcela_centavos=max(p['valor_centavos'] for p in open_items),
                    atraso_dias=0,atualizado_em=item['criada_em']))
                remaining=sum(p['saldo_aberto_centavos'] for p in open_items)
                for parcel in open_items:
                    remaining-=parcel['saldo_aberto_centavos']
                    projections.setdefault(parcel['competencia_fatura'],[]).append(dict(valor_centavos=parcel['saldo_aberto_centavos'],saldo_apos_centavos=remaining))
            return dict(registros=records,projecoes=projections,revisao_dados=ctx.revisao(db))
        return read
