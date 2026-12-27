"""Dependências HTTP explícitas deste módulo; nenhum acesso a serviços ou SQL vizinhos."""
from app.infrastructure.http.client import ClienteHTTP
from app.infrastructure.http.contracts import comprovado
from app.shared.errors import require

class ClienteServicos(ClienteHTTP):
    async def consultar_autorizacao(self, ctx, product=None, channel='SOLICITACAO_CLIENTE', required=True):
        result = await self.post(ctx, '/api/v1/consentimentos/avaliar',
            dict(conta_id=ctx.account, modalidade=product, canal=channel, finalidade='FONTES' if channel=='FONTES' else 'CREDITO'))
        if required:
            ctx.audit_authorization=result['dados']
            ctx.motor=result['document']['motor_decisao']
            reason = result['dados']['motivos']
            require(result['dados']['autorizada'], 403, reason[0]['codigo'] if reason else 'CONSENTIMENTO_OF_AUSENTE',
                    reason[0]['mensagem'] if reason else 'Autorização necessária.')
        return result

    async def solicitar_avaliacao_credito(self, ctx, product, channel, amount=None, months=None, reference=None):
        # A autorização precede qualquer consulta às fontes financeiras.
        authorization = await self.consultar_autorizacao(ctx, product, channel)
        account = await self.get(ctx, f'/api/v1/operacoes/contas/{ctx.account}/contexto')
        panel = await self.get(ctx, f'/api/v1/capacidades/painel-dividas/{ctx.account}?consumidor=MOTOR_CREDITO_RISCO')
        result = await self.post(ctx, '/api/v1/motor/avaliacoes', dict(conta_id=ctx.account,
            modalidade=product, canal=channel, valor_brl=amount, prazo_meses=months,
            contexto_conta=comprovado(account), painel=comprovado(panel), autorizacao=comprovado(authorization), referencia_simulacao_id=reference))
        ctx.motor = result['document']['motor_decisao']
        ctx.arch = panel['document']['arquitetura_dados']
        ctx.external = panel['document']['chamadas_externas']
        return result
