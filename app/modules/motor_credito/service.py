"""Motor proprietário de produtos/regras/fit; calcula, mas não concede crédito."""
from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal
from app.infrastructure.service import UseCases
from app.modules.motor_credito import repository as repo
from app.modules.motor_credito.decision import DecisionEngine
from app.infrastructure.http.contracts import conferir
from app.shared.errors import require
from app.shared.finance import brl, cents, schedule, stamp
from app.modules.motor_credito.capacity import CapacityCommands, CardEvaluation, capacity


class ServicoMotor(UseCases, DecisionEngine, CapacityCommands, CardEvaluation):
    async def listar_regras(self, ctx, versao):
        def get(db):
            version, values = repo.regras(db)
            require(not versao or versao == version, 404, 'RECURSO_NAO_ENCONTRADO', 'Versão de regras não encontrada.')
            return dict(versao=version, parametros=values, produtos=repo.listar_produtos_de_credito(db),
                matriz_fit=repo.listar_matriz_de_adequacao(db), carencia_pix_referencia_horas=24,
                carencia_pix_efetiva_horas=0 if self.store.mode=='DEMONSTRACAO' else 24,
                simplificacoes=['POLITICA_DEMONSTRATIVA'])
        return get

    async def avaliar(self, ctx, body):
        account = conferir(self.http, ctx, body.contexto_conta, 'operacoes_bancarias')
        panel = conferir(self.http, ctx, body.painel, 'painel_dividas')
        authorization = conferir(self.http, ctx, body.autorizacao, 'consentimentos')['dados']
        require(authorization['autorizada'] and authorization['canal']==body.canal
                and authorization['modalidade']==body.modalidade, 403, 'COMPROVANTE_INVALIDO', 'Autorização incompatível.')
        ctx.contexto_conta = account['dados']
        ctx.arch = panel['arquitetura_dados']
        return self.calcular(ctx, body, panel['dados'])

    def calcular(self, ctx, body, panel):
        """Único cálculo de cotação/decisão, compartilhado com a projeção didática."""
        with self.store.connect() as db:
            version, rules = repo.regras(db)
            config = repo.buscar_produto_de_credito_por_id_e_versao(db, (body.modalidade,'PROD-1'))
            ctx.motor = dict(aplicavel=True, resultado='NAO_CONCLUIDA', regras_versao=version,
                fit_versao='FIT-DEMO-1', produto_versao='PROD-1', canal=body.canal,
                flag_vulnerabilidade=None, fit_produto=None, prospectiva={'aplicavel':False},
                trilha_arvore=[dict(ordem=i,no=key,nome=name,status='PASSOU' if i==1 else 'NAO_AVALIADO',
                    regra_chave=key,regra_versao=version,entrada=body.canal if i==1 else None,limite=None,
                    motivo='Autorização confirmada pela API de Consentimentos.' if i==1 else 'Não executado')
                    for i,key,name in [(1,'N1_GOVERNANCA','Governança / Opt-in'),
                    (2,'N2_VULNERABILIDADE','Vulnerabilidade'),(3,'N3_FIT','Adequação PF')]])
            cron, value = [], None
            if body.valor_brl is not None:
                value = cents(body.valor_brl)
                require(body.prazo_meses is not None and config['prazo_min']<=body.prazo_meses<=config['prazo_max']
                    and config['valor_min_centavos']<=value<=config['valor_max_centavos'], 422, 'VALIDACAO', 'Valor ou prazo fora da faixa demonstrativa do produto.')
                cron = schedule(value, config['taxa_mensal_decimal'], body.prazo_meses, self.store.clock())
            # Premissas educativas não incorporam reservas da conta ativa da sessão.
            context=capacity(db,ctx,panel,rules,getattr(body,'referencia_simulacao_id',None)) if panel['execucao_id'] else dict(
                panel=panel,parcela_reservada_centavos=0,margem_centavos=cents(panel['margem_segura_disponivel_brl']),
                flag=panel['flag_vulnerabilidade_semantica'],reservas=[])
            adjusted=dict(panel,parcela_mensal_consolidada_brl=brl(cents(panel['parcela_mensal_consolidada_brl'])+context['parcela_reservada_centavos']),
                margem_segura_disponivel_brl=brl(context['margem_centavos']),flag_vulnerabilidade_semantica=context['flag'])
            decision = self.evaluate(db, ctx, body.modalidade, adjusted, max(r['valor_centavos'] for r in cron) if cron else None)
        prospect = ctx.motor['prospectiva']
        result = dict(instrumento='EMPRESTIMO',aprovada=decision.aprovada, resultado=decision.resultado,
            motivos=[asdict(m) for m in decision.motivos], modalidade=body.modalidade, canal=body.canal,
            revisao_dados=ctx.contexto_conta['revisao_dados'], validade_segundos=rules['validade_simulacao_segundos'],
            regras_versao=version, taxa_mensal_decimal=config['taxa_mensal_decimal'],
            cronograma_centavos=cron, painel_execucao_id=panel['execucao_id'],
            motor_decisao=ctx.motor)
        if cron:
            total=sum(r['valor_centavos'] for r in cron)
            result['simulacao'] = dict(simulacao_id=None, conta_id=ctx.account, modalidade=body.modalidade,
                valor_brl=brl(value), prazo_meses=body.prazo_meses,
                taxa_mensal_pct=float(Decimal(config['taxa_mensal_decimal'])*100),
                parcela_brl=brl(cron[0]['valor_centavos']), parcela_pro_forma_brl=brl(max(r['valor_centavos'] for r in cron)),
                custo_total_simulado_brl=brl(total), total_juros_brl=brl(total-value),
                exclusoes_custo=['IOF','SEGUROS','TARIFAS'], expira_em=None,
                aprovada=decision.aprovada, resultado=decision.resultado, motivos=result['motivos'],
                exige_ciencia_alerta=ctx.motor['fit_produto']=='MEDIO_FIT',
                cronograma=[{k.replace('_centavos','_brl'):brl(v) if k.endswith('_centavos') else v for k,v in r.items()} for r in cron] if prospect['aplicavel'] else [],
                antes=prospect.get('antes'), depois=prospect.get('depois'), parcela_maxima_segura=prospect.get('parcela_maxima_segura'))
            result.update(contexto_capacidade=context,parcela_capacidade_centavos=max(r['valor_centavos'] for r in cron))
        return result

    async def avaliar_cenario(self, ctx, pedido):
        from app.modules.motor_credito.cenarios import preparar
        with self.store.connect() as db:
            body,panel,premise=preparar(ctx,db,pedido.cenario_id,pedido.modalidade,pedido.versao_politica)
            version,_=repo.regras(db)
        if premise['cotacao_aplicavel'] or pedido.cenario_id=='SC-08':
            result=self.calcular(ctx,body,panel)
        else:
            # Entrada, saldo e recusas de autorização não representam aprovação financeira.
            result=dict(resultado='NAO_APLICAVEL',aprovada=False,motivos=[],
                        motor_decisao=ctx.motor,regras_versao=version)
        # Não devolver um DTO operacional: não há simulação, revisão ou cronograma concedível.
        from app.modules.motor_credito.schemas import AvaliacaoCenarioDTO
        return AvaliacaoCenarioDTO.model_validate(dict(finalidade='EDUCACIONAL',cenario_id=pedido.cenario_id,premissas=premise,
            resultado=result['resultado'],aprovada=result['aprovada'],motivos=result['motivos'],
            motor_decisao=result['motor_decisao'],painel=panel,
            cotacao={key:value for key,value in result.get('simulacao',{}).items()
                     if key not in ('simulacao_id','conta_id','expira_em','cronograma')},
            versoes=dict(politica=result['regras_versao'],produto='PROD-1',fit='FIT-DEMO-1',semantica='SEM-1'))).model_dump()
