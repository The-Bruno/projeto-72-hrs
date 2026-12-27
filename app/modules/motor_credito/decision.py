"""Regras locais do Motor: recebe contexto obtido por APIs e não lê outro domínio."""
import json
from app.modules.motor_credito import repository as motor_repo
from app.engine.resultados import DecisaoCredito, MotivoDecisao
from app.shared.finance import brl, cents, percentage

class DecisionEngine:
    def evaluate(self, db, ctx, product, panel, new_payment=None):
        account = ctx.contexto_conta
        config = motor_repo.buscar_produto_de_credito_por_id_e_versao(db, (product, 'PROD-1'))
        _, rules = motor_repo.regras(db)
        # A classificação já considera as dívidas consolidadas, sem duplicar Open Finance e SCR.
        flag = panel['flag_vulnerabilidade_semantica']
        ctx.motor['flag_vulnerabilidade'] = flag
        node = ctx.motor['trilha_arvore'][1]
        allowed = not (flag == 'ALTA' and rules['vedacao_dinheiro_novo_vulneravel']) and (flag != 'MODERADA' or config['permite_moderada'])
        node.update(status=('ALERTA' if flag == 'MODERADA' else 'PASSOU') if allowed else 'BLOQUEADO', entrada=panel['indice_comprometimento_renda_pct'], limite=rules['limite_vulneravel_pct'], motivo='Capacidade atual avaliada com fontes consolidadas.' if allowed else 'Dinheiro novo indisponível para este risco na política da demonstração.')
        if not allowed:
            ctx.motor['resultado'] = 'NEGADO'
            codigo = 'VULNERABILIDADE_ALTA' if flag == 'ALTA' else 'MODALIDADE_INCOMPATIVEL_RISCO'
            return DecisaoCredito('NEGADO', (MotivoDecisao(codigo, node['motivo'], node['no']),))
        fitrow = motor_repo.buscar_adequacao_por_perfil_produto_e_versoes(db, ('FIT-DEMO-1', account['perfil'], product, 'PROD-1'))
        fit = fitrow['fit'] if json.loads(account['elegibilidades_json']).get(config['requisito_elegibilidade']) else 'SEM_FIT'
        ctx.motor['fit_produto'] = fit
        node = ctx.motor['trilha_arvore'][2]
        node.update(status={'ALTO_FIT': 'PASSOU', 'MEDIO_FIT': 'ALERTA', 'SEM_FIT': 'BLOQUEADO'}[fit], entrada=account['perfil'], motivo=fitrow['motivo'] if fit != 'SEM_FIT' else 'Requisito sintético de vínculo ou garantia não atendido.')
        if fit == 'SEM_FIT':
            ctx.motor['resultado'] = 'NEGADO'
            return DecisaoCredito('NEGADO', (MotivoDecisao('PRODUTO_SEM_FIT', node['motivo'], node['no']),))
        if new_payment is not None:
            # A capacidade futura soma as parcelas atuais à nova parcela, sempre em centavos.
            income, current = (cents(panel['renda_mensal_brl']), cents(panel['parcela_mensal_consolidada_brl']))
            maximum = cents(panel['margem_segura_disponivel_brl'])

            def values(payment):
                return dict(renda_mensal_brl=brl(income), parcela_mensal_consolidada_brl=brl(payment), indice_comprometimento_renda_pct=float(percentage(payment, income)), renda_livre_brl=brl(income - payment))
            ctx.motor['prospectiva'] = dict(aplicavel=True, antes=values(current), depois=values(current + new_payment), parcela_nova_brl=brl(new_payment), parcela_maxima_segura=brl(maximum), aprovado=new_payment <= maximum, motivos=[] if new_payment <= maximum else ['COMPROMETIMENTO_FUTURO_OU_MINIMO_EXISTENCIAL'])
            node = dict(ordem=4, no='PRO_FORMA', nome='Avaliação prospectiva', status='PASSOU' if new_payment <= maximum else 'BLOQUEADO', regra_chave='parcela_maxima_segura', regra_versao=ctx.motor['regras_versao'], entrada=brl(new_payment), limite=brl(maximum), motivo='Antes → Depois da nova operação.')
            ctx.motor['trilha_arvore'].append(node)
            if new_payment > maximum:
                ctx.motor['resultado'] = 'NEGADO'
                return DecisaoCredito('NEGADO', (MotivoDecisao(
                    'PRO_FORMA_EXCEDE_CAPACIDADE',
                    'A nova parcela ultrapassa sua capacidade segura na simulação.',
                    'PRO_FORMA',
                ),))
        ctx.motor['resultado'] = 'APROVADO_COM_ALERTA' if fit == 'MEDIO_FIT' else 'APROVADO'
        motivos = (MotivoDecisao('PRODUTO_MEDIO_FIT', 'Compare o custo deste crédito com alternativas antes de contratar.', 'N3_FIT'),) if fit == 'MEDIO_FIT' else ()
        return DecisaoCredito(ctx.motor['resultado'], motivos)
