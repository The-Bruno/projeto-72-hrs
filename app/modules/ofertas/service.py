"""Serviços de aplicação e domínio · ofertas."""
from app.modules.ofertas import repository as ofertas_repo
from app.infrastructure.service import UseCases
from app.infrastructure.http.context import Outcome
from app.shared.errors import require
from app.shared.finance import stamp
from app.infrastructure.persistence.database import PRODUCTS, canonical, uid

class ServicoOfertas(UseCases):

    async def disparar_oferta(self, ctx, body):
        from app.modules.ofertas.clients import ClienteServicos
        client = ClienteServicos(self.http)
        evaluation = await client.solicitar_avaliacao_credito(ctx, body.modalidade, 'OFERTA_ATIVA', body.valor_brl, body.prazo_meses)
        decision = evaluation['dados']
        recusa = decision['motivos'][0] if not decision['aprovada'] else None
        def send(db):
            offer_id, created = uid(), stamp()
            ofertas_repo.registrar_avaliacao_de_oferta(db, dict(oferta_id=offer_id, sessao_id=ctx.session,
                conta_id=ctx.account, produto_id=body.modalidade, produto_versao='PROD-1',
                resultado='BLOQUEADA' if recusa else 'PERMITIDA',
                motivo=recusa['mensagem'] if recusa else 'Oferta autorizada; crédito sujeito à simulação.',
                motor_json=canonical(ctx.motor), criada_em=created, correlation_id=ctx.correlation))
            if recusa:
                return Outcome({'oferta_id':offer_id,'permitida':False},
                    422 if recusa['codigo']=='PRO_FORMA_EXCEDE_CAPACIDADE' else 403, recusa['codigo'],recusa['mensagem'])
            return dict(oferta_id=offer_id, permitida=True, notificacao=dict(oferta_id=offer_id,
                modalidade=body.modalidade, titulo=PRODUCTS[body.modalidade][0],
                mensagem='Oferta autorizada. Crédito sujeito à avaliação e simulação.',criada_em=created,lida_em=None))
        return send

    async def listar_notificacoes_da_conta(self, ctx, conta_id, limite):
        return lambda db: {'itens': [dict(oferta_id=r['oferta_id'], modalidade=r['produto_id'], titulo=PRODUCTS[r['produto_id']][0], mensagem=r['motivo'], criada_em=r['criada_em'], lida_em=r['lida_em']) for r in ofertas_repo.listar_ofertas_da_conta_por_resultado(db, (ctx.session, ctx.account, 'PERMITIDA', limite))]}

    async def marcar_notificacao_como_lida(self, ctx, conta_id, oferta_id):

        def read(db):
            require(ofertas_repo.buscar_oferta_da_conta_por_id(db, (oferta_id, ctx.session, ctx.account)), 404, 'RECURSO_NAO_ENCONTRADO', 'Notificação não encontrada.')
            ofertas_repo.marcar_oferta_como_lida(db, (stamp(), oferta_id))
            return ofertas_repo.consultar_leitura_da_oferta(db, (oferta_id,))
        return read
