"""Serviços de aplicação e domínio · demo."""
from app.infrastructure.demo import repository as demo_repo
from app.infrastructure.service import UseCases
from app.shared.finance import stamp

class ServicoDemo(UseCases):

    async def verificar_saude(self, ctx):
        return {'status': 'ok', 'schema_versao': 1, 'contrato_versao': '1.0.0'}

    async def consultar_estado(self, ctx):
        store = self.store
        return store.active() | dict(conta_padrao='ACC-01', ultimo_backup_em=store.last_backup, backup_status=store.backup_status)

    async def resetar_demo(self, ctx, body):
        store = self.store

        def restart(db):
            demo_repo.encerrar_sessao(db, (stamp(), ctx.session))
            new = store.seed_session(db)
            return dict(sessao_anterior_id=ctx.session, nova_sessao_id=new, preservou_evidencias=True)
        return restart
