"""Coordenação durável do Pix no cartão; incerteza nunca libera reservas."""
import hashlib
from app.infrastructure.http.client import ClienteHTTP
from app.infrastructure.http.contracts import comprovado
from app.infrastructure.http.context import Outcome
from app.infrastructure.http.runtime import current
from app.infrastructure.persistence.database import canonical
from app.modules.pix import repository as repo
from app.shared.errors import DomainError, require
from app.shared.finance import stamp, brl


class CardSaga:
    def save_flow(self,ctx,identifier,**values):
        with self.store.transaction() as db:
            repo.update_flow(db,ctx,identifier,dict(values,atualizada_em=stamp(self.store.clock())))

    async def card_payment(self,ctx,body,reconcile=False):
        client=ClienteHTTP(self.http)
        fingerprint=hashlib.sha256(canonical(body.model_dump()).encode()).hexdigest()
        with self.store.connect() as db:previous=repo.flow(db,ctx,body.consulta_id)
        if not previous:
            payment=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
            require(not payment['dados']['efetivado'],409,'CONSULTA_CONSUMIDA','Este Pix já foi pago por outra forma.')
        with self.store.transaction() as db:
            flow=repo.flow(db,ctx,body.consulta_id)
            if flow:
                require(reconcile or flow['request_hash']==fingerprint,409,'IDEMPOTENCIA_CONFLITANTE','Esta consulta já está vinculada a outro comando.')
                require(flow['forma_pagamento']=='CARTAO',409,'CONSULTA_CONSUMIDA','Consulta vinculada a outra forma.')
            else:
                self.consulta(db,ctx,body.consulta_id,True)
                require(body.aceito_condicoes,422,'CIENCIA_NECESSARIA','Confirme as condições do cartão.')
                now=stamp(self.store.clock())
                repo.insert_flow(db,dict(consulta_id=body.consulta_id,sessao_id=ctx.session,conta_id=ctx.account,
                    forma_pagamento='CARTAO',simulacao_id=None,simulacao_cartao_id=body.simulacao_cartao_id,
                    estado='RECEBIDA',chave_idempotencia=current.get().execution.root_request['key'],request_hash=fingerprint,
                    versao=1,criada_em=now,atualizada_em=now,correlation_id=ctx.correlation))
                flow=repo.flow(db,ctx,body.consulta_id)
        require(flow['estado']!='CANCELADA',409,'OPERACAO_CANCELADA','Operação cancelada. Inicie outra consulta Pix.')
        try:
            if not flow['reserva_cartao_id']:
                simulation=await client.get(ctx,f"/api/v1/cartoes/pix/simulacoes/{flow['simulacao_cartao_id']}/contexto")
                saved=simulation['dados']
                require(saved['consulta_id']==body.consulta_id,409,'CONTEXTO_DIVERGENTE','Simulação pertence a outra consulta.')
                if saved.get('reserva_existente'):
                    reservation=saved['reserva_existente']
                    self.save_flow(ctx,body.consulta_id,reserva_capacidade_id=reservation['reserva_capacidade_id'],reserva_cartao_id=reservation['reserva_id'],estado='RESERVADA')
                else:
                    capacity=await client.post(ctx,'/api/v1/motor/capacidade/reservas',dict(conta_id=ctx.account,instrumento='CARTAO_PIX',
                        referencia_simulacao_id=flow['simulacao_cartao_id'],consulta_id=body.consulta_id,avaliacao=saved['avaliacao_comprovada']))
                    self.save_flow(ctx,body.consulta_id,reserva_capacidade_id=capacity['dados']['reserva_capacidade_id'])
                    reservation=(await client.post(ctx,'/api/v1/cartoes/pix/reservas',dict(conta_id=ctx.account,simulacao=comprovado(simulation),
                        capacidade=comprovado(capacity),aceito_condicoes=body.aceito_condicoes)))['dados']
                    self.save_flow(ctx,body.consulta_id,reserva_cartao_id=reservation['reserva_id'],estado='RESERVADA')
            with self.store.connect() as db:flow=repo.flow(db,ctx,body.consulta_id)
            result=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
            if not result['dados']['efetivado']:
                # Um comando já enviado não é reenviado como novo pagamento.
                if previous or reconcile or flow['estado'] in ('PIX_EM_EFETIVACAO','PENDENTE_CONCILIACAO'):
                    if result['dados']['ausencia_definitiva']:
                        await self.cancel_card(ctx,flow,result)
                        raise DomainError(409,'OPERACAO_CANCELADA','Pagamento não ocorreu; reservas liberadas. Inicie outra consulta.')
                    return self.pending(ctx,body.consulta_id,'RESULTADO_A_CONFIRMAR')
                query=await client.get(ctx,f'/api/v1/pix/consultas/{body.consulta_id}/contexto')
                reservation=await client.get(ctx,f"/api/v1/cartoes/pix/reservas/{flow['reserva_cartao_id']}")
                self.save_flow(ctx,body.consulta_id,estado='PIX_EM_EFETIVACAO')
                await client.post(ctx,'/api/v1/operacoes/pix/efetivar',dict(conta_id=ctx.account,consulta=comprovado(query),forma_pagamento='CARTAO',
                    reserva_cartao=comprovado(reservation),aceito_condicoes=True))
                result=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
            require(result['dados']['efetivado'] and result['dados']['reserva_cartao_id']==flow['reserva_cartao_id'],409,'CONSULTA_CONSUMIDA','Consulta paga por outra forma de pagamento.')
            self.save_flow(ctx,body.consulta_id,pix_id=result['dados']['pix_id'],estado='PIX_EFETIVADO')
            operation=await client.post(ctx,f"/api/v1/cartoes/pix/reservas/{flow['reserva_cartao_id']}/confirmar",dict(conta_id=ctx.account,resultado_pix=comprovado(result)))
            await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{flow['reserva_capacidade_id']}/efetivar",dict(conta_id=ctx.account,instrumento='CARTAO_PIX',resultado=comprovado(operation)))
            self.save_flow(ctx,body.consulta_id,operacao_cartao_id=operation['dados']['operacao_cartao_id'],estado='CONCLUIDA',ultimo_erro_codigo=None)
            payment=result['dados']
            return Outcome(dict(pix_id=payment['pix_id'],consulta_id=body.consulta_id,forma_pagamento='CARTAO',contrato_id=None,
                operacao_cartao_id=operation['dados']['operacao_cartao_id'],reserva_cartao_id=flow['reserva_cartao_id'],
                valor_brl=brl(payment['valor_centavos']),valor_recebido_brl=brl(payment['valor_recebido_centavos']),estado='CONCLUIDA'),201)
        except DomainError as exc:
            with self.store.connect() as db:flow=repo.flow(db,ctx,body.consulta_id)
            if flow['estado']=='CANCELADA':raise
            if exc.status<500 and flow['estado']=='PIX_EM_EFETIVACAO' and not flow.get('pix_id'):
                try:
                    proof=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
                    await self.cancel_card(ctx,flow,proof)
                except DomainError:return self.pending(ctx,body.consulta_id,exc.code)
                raise
            if exc.status>=500 or flow.get('pix_id') or flow['estado'] in ('PIX_EM_EFETIVACAO','PIX_EFETIVADO','PENDENTE_CONCILIACAO','CONCLUIDA'):
                return self.pending(ctx,body.consulta_id,exc.code)
            if flow.get('reserva_capacidade_id'):
                try:
                    proof=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
                    await self.cancel_card(ctx,flow,proof)
                except DomainError:return self.pending(ctx,body.consulta_id,exc.code)
            else:self.save_flow(ctx,body.consulta_id,estado='CANCELADA',ultimo_erro_codigo=exc.code)
            raise

    def pending(self,ctx,identifier,code):
        self.save_flow(ctx,identifier,estado='PENDENTE_CONCILIACAO',ultimo_erro_codigo=code)
        return Outcome(dict(consulta_id=identifier,estado='PENDENTE_CONCILIACAO',mensagem='A conclusão está sendo verificada. Não faça outro pagamento.',reconciliar_url=f'api/v1/pix/{identifier}/reconciliar'),202)

    async def cancel_card(self,ctx,flow,proof):
        require(not proof['dados']['efetivado'] and proof['dados']['ausencia_definitiva'],409,'EFEITO_NAO_DESCARTADO','Resultado ainda incerto.')
        client=ClienteHTTP(self.http)
        if flow.get('reserva_cartao_id'):
            await client.post(ctx,f"/api/v1/cartoes/pix/reservas/{flow['reserva_cartao_id']}/cancelar",dict(conta_id=ctx.account,resultado_pix=comprovado(proof)))
        if flow.get('reserva_capacidade_id'):
            await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{flow['reserva_capacidade_id']}/cancelar",dict(conta_id=ctx.account,instrumento='CARTAO_PIX',resultado=comprovado(proof)))
        self.save_flow(ctx,flow['consulta_id'],estado='CANCELADA')

    async def reconcile(self,ctx,identifier):
        from app.modules.pix.schemas import PixPayment
        with self.store.connect() as db:flow=repo.flow(db,ctx,identifier)
        require(flow,404,'RECURSO_NAO_ENCONTRADO','Operação pendente não encontrada nesta conta.')
        body=PixPayment(conta_id=ctx.account,consulta_id=identifier,forma_pagamento='CARTAO',simulacao_cartao_id=flow['simulacao_cartao_id'],aceito_condicoes=True)
        return await self.card_payment(ctx,body,True)
