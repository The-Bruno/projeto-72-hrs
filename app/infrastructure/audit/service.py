"""Serviços de aplicação e domínio · auditoria."""
from app.infrastructure.audit import repository as auditoria_repo
from app.infrastructure.service import UseCases

class ServicoAuditoria(UseCases):

    async def consultar_evidencias(self, ctx, sessao_id, conta_id, correlation_id, acao, apos_sequencia, limite):
        return lambda db: auditoria_repo.consultar_pagina_de_evidencias_por_filtros(db, sessao_id, conta_id, correlation_id, acao, apos_sequencia, limite)
