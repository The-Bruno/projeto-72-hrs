"""Árvore explicável: governança, vulnerabilidade, adequação e pro-forma."""
import json
from app.domain import DomainError, require
from app.finance import brl, cents, parse_stamp, percentage
from app.storage.database import row


class DecisionEngine:
    def governance(self, db, ctx, product, channel):
        self.account(db,ctx)
        version, _ = self.store.rules(db)
        ctx.motor = dict(aplicavel=True,resultado='NAO_CONCLUIDA',regras_versao=version,fit_versao='FIT-DEMO-1',produto_versao='PROD-1',canal=channel,
                         flag_vulnerabilidade=None,fit_produto=None,trilha_arvore=[dict(ordem=i,no=key,nome=name,status='NAO_AVALIADO',regra_chave=key,regra_versao=version,entrada=None,limite=None,motivo='Não executado') for i,key,name in [(1,'N1_GOVERNANCA','Governança / Opt-in'),(2,'N2_VULNERABILIDADE','Vulnerabilidade'),(3,'N3_FIT','Adequação PF')]],prospectiva={'aplicavel':False})
        preferences = self.preferences(db,ctx)
        allowed = channel=='SOLICITACAO_CLIENTE' or preferences['modalidades'][product]
        if channel=='PIX':
            allowed = allowed and preferences['ofertas_credito_pix'] and bool(preferences['pix_eficaz_em']) and parse_stamp(preferences['pix_eficaz_em'])<=self.store.clock()
        node = ctx.motor['trilha_arvore'][0]
        node.update(status='PASSOU' if allowed else 'BLOQUEADO',entrada=channel,motivo='Solicitação voluntária ou autorização vigente.' if allowed else 'Preferência de ofertas não autorizada ou carência ativa.')
        require(allowed,403,'OFERTA_NAO_AUTORIZADA',node['motivo'])
        try:
            self.consent(db,ctx,True)
        except DomainError:
            node.update(status='BLOQUEADO',motivo='Autorize primeiro as fontes simuladas para avaliar a capacidade.')
            raise

    def evaluate(self, db, ctx, product, panel, new_payment=None):
        account = self.account(db,ctx)
        config = row(db,'SELECT * FROM produtos_credito WHERE produto_id=? AND versao=?',(product,'PROD-1'))
        _, rules = self.store.rules(db)
        flag = panel['flag_vulnerabilidade_semantica']
        ctx.motor['flag_vulnerabilidade'] = flag
        node = ctx.motor['trilha_arvore'][1]
        allowed = not(flag=='ALTA' and rules['vedacao_dinheiro_novo_vulneravel']) and (flag!='MODERADA' or config['permite_moderada'])
        node.update(status=('ALERTA' if flag=='MODERADA' else 'PASSOU') if allowed else 'BLOQUEADO',entrada=panel['indice_comprometimento_renda_pct'],limite=rules['limite_vulneravel_pct'],motivo='Capacidade atual avaliada com fontes consolidadas.' if allowed else 'Dinheiro novo indisponível para este risco na política da demonstração.')
        if not allowed:
            ctx.motor['resultado']='NEGADO'
            return ('VULNERABILIDADE_ALTA' if flag=='ALTA' else 'MODALIDADE_INCOMPATIVEL_RISCO',node['motivo'],403)
        fitrow = row(db,'SELECT * FROM matriz_fit_produto WHERE fit_versao=? AND perfil=? AND produto_id=? AND produto_versao=?',('FIT-DEMO-1',account['perfil'],product,'PROD-1'))
        fit = fitrow['fit'] if json.loads(account['elegibilidades_json']).get(config['requisito_elegibilidade']) else 'SEM_FIT'
        ctx.motor['fit_produto']=fit
        node = ctx.motor['trilha_arvore'][2]
        node.update(status={'ALTO_FIT':'PASSOU','MEDIO_FIT':'ALERTA','SEM_FIT':'BLOQUEADO'}[fit],entrada=account['perfil'],motivo=fitrow['motivo'] if fit!='SEM_FIT' else 'Requisito sintético de vínculo ou garantia não atendido.')
        if fit=='SEM_FIT':
            ctx.motor['resultado']='NEGADO'
            return ('PRODUTO_SEM_FIT',node['motivo'],403)
        if new_payment is not None:
            income, current = cents(panel['renda_mensal_brl']),cents(panel['parcela_mensal_consolidada_brl'])
            maximum=cents(panel['margem_segura_disponivel_brl'])
            def values(payment):
                return dict(renda_mensal_brl=brl(income),parcela_mensal_consolidada_brl=brl(payment),indice_comprometimento_renda_pct=float(percentage(payment,income)),renda_livre_brl=brl(income-payment))
            ctx.motor['prospectiva']=dict(aplicavel=True,antes=values(current),depois=values(current+new_payment),parcela_nova_brl=brl(new_payment),parcela_maxima_segura=brl(maximum),aprovado=new_payment<=maximum,motivos=[] if new_payment<=maximum else ['COMPROMETIMENTO_FUTURO_OU_MINIMO_EXISTENCIAL'])
            node=dict(ordem=4,no='PRO_FORMA',nome='Avaliação prospectiva',status='PASSOU' if new_payment<=maximum else 'BLOQUEADO',regra_chave='parcela_maxima_segura',regra_versao=ctx.motor['regras_versao'],entrada=brl(new_payment),limite=brl(maximum),motivo='Antes → Depois da nova operação.')
            ctx.motor['trilha_arvore'].append(node)
            if new_payment>maximum:
                ctx.motor['resultado']='NEGADO'
                return ('PRO_FORMA_EXCEDE_CAPACIDADE','A nova parcela ultrapassa sua capacidade segura na simulação.',422)
        ctx.motor['resultado']='APROVADO_COM_ALERTA' if fit=='MEDIO_FIT' else 'APROVADO'
        return None
