"""Pix mantém consultas; Operações Bancárias confirma todos os efeitos financeiros."""
from datetime import timedelta
from app.infrastructure.service import UseCases
from app.modules.pix import repository as repo
from app.modules.pix.clients import ClienteServicos
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import DomainError, require
from app.shared.finance import brl, cents, stamp, parse_stamp
from app.infrastructure.persistence.database import uid
from app.modules.pix.saga import CardSaga


class ServicoPix(UseCases,CardSaga):
    def consulta(self, db, ctx, identifier, confirmed=False):
        item=repo.buscar_consulta_pix_por_sessao_conta_e_id(db,(identifier,ctx.session,ctx.account))
        require(item,404,'RECURSO_NAO_ENCONTRADO','Consulta Pix não encontrada.')
        require(parse_stamp(item['expira_em'])>self.store.clock(),409,'CONSULTA_EXPIRADA','Refaça a consulta Pix.')
        if confirmed:require(item['confirmada_em'],409,'DESTINATARIO_NAO_CONFIRMADO','Confirme primeiro o destinatário.')
        return item

    async def contexto(self, ctx, identifier):
        return lambda db:self.consulta(db,ctx,identifier,True)

    async def consultar_destinatario_pix(self, ctx, body):
        def query(db):
            recipient=repo.buscar_destinatario_pix_por_chave(db,(body.chave_pix,))
            require(recipient,404,'RECURSO_NAO_ENCONTRADO','Chave Pix não cadastrada no catálogo fictício. Confira a chave informada.')
            identifier=uid();expiry=stamp(self.store.clock()+timedelta(minutes=10))
            repo.registrar_consulta_pix(db,dict(consulta_id=identifier,sessao_id=ctx.session,conta_id=ctx.account,
                destinatario_id=recipient['destinatario_id'],valor_centavos=cents(body.valor_brl),criada_em=stamp(),expira_em=expiry,correlation_id=ctx.correlation))
            return dict(consulta_id=identifier,destinatario=recipient,valor_brl=float(body.valor_brl),confirmado=False,expira_em=expiry)
        return query

    async def confirmar_destinatario_pix(self, ctx, body):
        def confirm(db):
            self.consulta(db,ctx,body.consulta_id)
            repo.registrar_confirmacao_da_consulta_pix(db,(stamp(),body.consulta_id))
            return dict(consulta_id=body.consulta_id,confirmado=True)
        return confirm

    async def consultar_formas_de_pagamento(self, ctx, consulta_id):
        with self.store.connect() as db:query=self.consulta(db,ctx,consulta_id,True)
        client=ClienteServicos(self.http)
        account=(await client.get(ctx,f'/api/v1/operacoes/contas/{ctx.account}/contexto'))['dados']
        forms=[dict(tipo='SALDO',disponivel=True,saldo_brl=brl(account['saldo_centavos']))]
        omitted={};auth=None
        for instrument in ('CARTAO','CREDITO'):
            authorization=await client.post(ctx,'/api/v1/consentimentos/avaliar',dict(conta_id=ctx.account,
                modalidade=None if instrument=='CARTAO' else 'CREDITO_PESSOAL',canal='PIX',
                finalidade='CARTAO_PIX' if instrument=='CARTAO' else 'CREDITO'))
            auth=authorization['dados']
            if not auth['autorizada']:
                omitted[instrument]=auth['motivos'][0]
                continue
            try:
                if instrument=='CREDITO':
                    rules=(await client.get(ctx,'/api/v1/motor/regras'))['dados']
                    product=next(p for p in rules['produtos'] if p['produto_id']=='CREDITO_PESSOAL')
                    if query['valor_centavos']<product['valor_min_centavos']:
                        omitted[instrument]=dict(codigo='VALOR_MINIMO_EMPRESTIMO',mensagem=f"Empréstimo para Pix disponível a partir de R$ {brl(product['valor_min_centavos']):.2f}.")
                        continue
                    result=await client.solicitar_avaliacao_credito(ctx,'CREDITO_PESSOAL','PIX',brl(query['valor_centavos']),product['prazo_max'])
                    decision=result['dados']
                    extra={}
                else:
                    card=(await client.get(ctx,f'/api/v1/cartoes/{ctx.account}/contexto'))['dados']
                    result=await client.post(ctx,'/api/v1/cartoes/pix/simular',dict(conta_id=ctx.account,consulta_id=consulta_id,valor_brl=brl(query['valor_centavos']),prazo_meses=1))
                    decision=result['dados']
                    if not decision['aprovada'] and {r['codigo'] for r in decision['motivos']}=={'PRO_FORMA_EXCEDE_CAPACIDADE'}:
                        result=await client.post(ctx,'/api/v1/cartoes/pix/simular',dict(conta_id=ctx.account,consulta_id=consulta_id,valor_brl=brl(query['valor_centavos']),prazo_meses=min(12,query['valor_centavos'])))
                        decision=result['dados']
                    extra=dict(limite_disponivel_brl=brl(card['limite_disponivel_centavos']),politica_versao=card['politica_versao'])
                if decision['aprovada']:forms.append(dict(tipo=instrument,disponivel=True,exige_simulacao=True,**extra))
                else:omitted[instrument]=decision['motivos'][0]
            except DomainError as exc:
                omitted[instrument]=dict(codigo=exc.code,mensagem=exc.message,indisponibilidade_tecnica=exc.status>=500)
        reason=omitted.get('CREDITO')
        return dict(consulta_id=consulta_id,destinatario_confirmado=True,formas=forms,
            credito_omitido_motivo=reason['mensagem'] if reason else None,credito_omitido_codigo=reason['codigo'] if reason else None,
            motivos_por_instrumento=omitted,autorizar_fontes=any(r['codigo']=='CONSENTIMENTO_OF_AUSENTE' for r in omitted.values()),
            carencia_efetiva_horas=auth['carencia_efetiva_horas'],carencia_referencia_horas=24,modo=self.store.mode)

    async def confirmar_pix(self, ctx, body):
        if body.forma_pagamento=='CARTAO':return await self.card_payment(ctx,body)
        with self.store.connect() as db:
            flow=repo.flow(db,ctx,body.consulta_id)
        require(not flow,409,'CONSULTA_CONSUMIDA','Consulta vinculada ao pagamento no cartão; verifique sua conclusão.')
        client=ClienteServicos(self.http)
        if body.forma_pagamento=='CREDITO':
            await client.consultar_autorizacao(ctx,'CREDITO_PESSOAL','PIX')
        query=await client.get(ctx,f'/api/v1/pix/consultas/{body.consulta_id}/contexto')
        evaluation=None;capacity=None
        if body.forma_pagamento=='CREDITO':
            saved=(await client.get(ctx,f'/api/v1/operacoes/simulacoes/{body.simulacao_id}/contexto'))['dados']
            evaluation=comprovado(await client.solicitar_avaliacao_credito(ctx,saved['produto_id'],'PIX',brl(saved['valor_centavos']),saved['prazo_meses'],body.simulacao_id))
            if evaluation['dados']['aprovada']:
                capacity=await client.post(ctx,'/api/v1/motor/capacidade/reservas',dict(conta_id=ctx.account,instrumento='EMPRESTIMO',
                    referencia_simulacao_id=body.simulacao_id,consulta_id=body.consulta_id,avaliacao=evaluation))
        command=dict(conta_id=ctx.account,consulta=comprovado(query),forma_pagamento=body.forma_pagamento,
            simulacao_id=body.simulacao_id,avaliacao=evaluation,aceito_condicoes=body.aceito_condicoes,ciencia_alerta=body.ciencia_alerta)
        try:result=await client.post(ctx,'/api/v1/operacoes/pix/efetivar',command)
        except DomainError as exc:
            if capacity and exc.status<500:
                proof=await client.get(ctx,f'/api/v1/operacoes/pix/consultas/{body.consulta_id}/resultado')
                await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{capacity['dados']['reserva_capacidade_id']}/cancelar",dict(conta_id=ctx.account,instrumento='EMPRESTIMO',resultado=comprovado(proof)))
            raise
        if capacity and result.get('comprovante'):
            await client.post(ctx,f"/api/v1/motor/capacidade/reservas/{capacity['dados']['reserva_capacidade_id']}/efetivar",dict(conta_id=ctx.account,instrumento='EMPRESTIMO',resultado=comprovado(result)))
        return result['dados']
