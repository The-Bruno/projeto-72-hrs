"""Capacidade reservada evita aprovações simultâneas sobre o mesmo Gold."""
import json
from datetime import timedelta
from app.infrastructure.persistence.database import row, rows, insert, uid, canonical
from app.infrastructure.http.contracts import conferir
from app.shared.finance import cents, brl, stamp, policy_metrics
from app.shared.errors import require


def outstanding(db,ctx,panel,exclude=None):
    keys={p['chave_canonica'] for p in panel['contratos']}
    observed={(p.get('instrumento'),p.get('referencia_simulacao_id')) for p in panel['contratos'] if p.get('referencia_simulacao_id')}
    records=rows(db,"SELECT * FROM motor_reservas_capacidade WHERE sessao_id=? AND conta_id=? AND estado<>'LIBERADA'",(ctx.session,ctx.account))
    return [r for r in records if r['referencia_simulacao_id']!=exclude and r['identificador_divida_canonico'] not in keys
        and (r['instrumento'],r['referencia_simulacao_id']) not in observed]


def capacity(db,ctx,panel,rules,exclude=None):
    reserves=outstanding(db,ctx,panel,exclude)
    payment=cents(panel['parcela_mensal_consolidada_brl'])
    reserved=sum(r['parcela_reservada_centavos'] for r in reserves)
    metrics=policy_metrics(cents(panel['renda_mensal_brl']),payment+reserved,panel['maior_atraso_scr_dias'],rules)
    return dict(panel=panel,parcela_reservada_centavos=reserved,margem_centavos=metrics['margem_centavos'],
        flag=metrics['flag'],reservas=[r['reserva_capacidade_id'] for r in reserves])


class CapacityCommands:
    async def reserve_capacity(self,ctx,body):
        evaluation=conferir(self.http,ctx,body.avaliacao,'motor_credito')['dados']
        require(evaluation.get('instrumento')==body.instrumento,403,'COMPROVANTE_INVALIDO','Avaliação pertence a outro instrumento.')
        require(evaluation['aprovada'],422,'PRO_FORMA_EXCEDE_CAPACIDADE','Avaliação não permite reservar capacidade.')
        context=evaluation['contexto_capacidade']
        parcel=evaluation['parcela_capacidade_centavos']
        from app.modules.motor_credito.repository import regras
        def write(db):
            existing=row(db,'SELECT * FROM motor_reservas_capacidade WHERE sessao_id=? AND conta_id=? AND instrumento=? AND referencia_simulacao_id=?',
                (ctx.session,ctx.account,body.instrumento,body.referencia_simulacao_id))
            if existing and existing['estado']!='LIBERADA':
                require(existing['parcela_reservada_centavos']==parcel,409,'RESERVA_CONFLITANTE','Reserva divergente.')
                return existing
            require(evaluation['revisao_dados']==ctx.revisao(db),409,'VERSAO_CONCORRENTE','Dados mudaram durante a reserva.')
            _,rules=regras(db)
            current=capacity(db,ctx,context['panel'],rules)
            compatible=current['flag']=='BAIXA' if body.instrumento=='CARTAO_PIX' else current['flag']!='ALTA'
            require(compatible and parcel<=current['margem_centavos'],422,'PRO_FORMA_EXCEDE_CAPACIDADE','Capacidade já comprometida por outras operações.')
            now=self.store.clock()
            record=dict(reserva_capacidade_id=existing['reserva_capacidade_id'] if existing else uid(),sessao_id=ctx.session,conta_id=ctx.account,
                instrumento=body.instrumento,referencia_simulacao_id=body.referencia_simulacao_id,
                parcela_reservada_centavos=parcel,estado='ATIVA',identificador_divida_canonico=None,
                versoes_contexto_json=canonical(dict(revisao=evaluation['revisao_dados'],consulta_id=body.consulta_id)),comprovante_efeito_json=None,
                versao=1,criada_em=stamp(now),expira_em=stamp(now+timedelta(seconds=600)),atualizada_em=stamp(now),correlation_id=ctx.correlation)
            if existing:
                record['versao']=existing['versao']+1
                columns=','.join(key+'=?' for key in record if key!='reserva_capacidade_id')
                db.execute(f'UPDATE motor_reservas_capacidade SET {columns} WHERE reserva_capacidade_id=?',(*[v for k,v in record.items() if k!='reserva_capacidade_id'],record['reserva_capacidade_id']))
            else:insert(db,'motor_reservas_capacidade',record)
            return record
        return write

    async def transition_capacity(self,ctx,identifier,body,effective):
        owner='cartoes' if body.instrumento=='CARTAO_PIX' and effective else 'operacoes_bancarias'
        proof=conferir(self.http,ctx,body.resultado,owner)['dados']
        def write(db):
            saved=row(db,'SELECT * FROM motor_reservas_capacidade WHERE reserva_capacidade_id=? AND sessao_id=? AND conta_id=?',(identifier,ctx.session,ctx.account))
            require(saved,404,'RECURSO_NAO_ENCONTRADO','Reserva de capacidade não encontrada.')
            require(saved['instrumento']==body.instrumento,409,'CONTEXTO_DIVERGENTE','Instrumento divergente.')
            canonical_id=None
            if effective:
                require(saved['estado']!='LIBERADA',409,'RESERVA_ENCERRADA','Reserva liberada não pode ser efetivada.')
                if body.instrumento=='CARTAO_PIX':
                    require(proof.get('simulacao_cartao_id')==saved['referencia_simulacao_id'] and proof.get('operacao_cartao_id'),403,'COMPROVANTE_INVALIDO','Operação não corresponde à reserva.')
                    canonical_id='CARTAO_PIX:'+proof['operacao_cartao_id']
                else:
                    contract=proof.get('contrato_id') or proof.get('contrato',{}).get('contrato_id')
                    require(contract and proof.get('simulacao_id')==saved['referencia_simulacao_id'],403,'COMPROVANTE_INVALIDO','Contrato não corresponde à reserva.')
                    canonical_id='BANESTES:'+contract
            else:
                query=json.loads(saved['versoes_contexto_json']).get('consulta_id')
                absence=(query and proof.get('consulta_id')==query and not proof.get('efetivado') and proof.get('ausencia_definitiva'))
                if body.instrumento=='EMPRESTIMO' and not query:
                    absence=proof.get('simulacao_id')==saved['referencia_simulacao_id'] and proof.get('contrato_id') is None
                require(saved['estado'] in ('ATIVA','LIBERADA') and absence,409,'EFEITO_NAO_DESCARTADO','Não é seguro liberar a capacidade.')
                if saved['estado']=='LIBERADA':return saved
            state='EFETIVADA' if effective else 'LIBERADA'
            if saved['estado']=='EFETIVADA':
                require(saved['identificador_divida_canonico']==canonical_id,409,'RESERVA_CONFLITANTE','Efeito divergente.')
                return saved
            db.execute('UPDATE motor_reservas_capacidade SET estado=?,identificador_divida_canonico=?,comprovante_efeito_json=?,versao=versao+1,atualizada_em=? WHERE reserva_capacidade_id=?',
                (state,canonical_id,canonical(proof),stamp(self.store.clock()),identifier))
            return row(db,'SELECT * FROM motor_reservas_capacidade WHERE reserva_capacidade_id=?',(identifier,))
        return write


class CardEvaluation:
    async def evaluate_card(self,ctx,body):
        account=conferir(self.http,ctx,body.contexto_conta,'operacoes_bancarias')['dados']
        panel_doc=conferir(self.http,ctx,body.painel,'painel_dividas')
        panel=panel_doc['dados']
        auth=conferir(self.http,ctx,body.autorizacao,'consentimentos')['dados']
        card=conferir(self.http,ctx,body.cartao,'cartoes')['dados']
        require(body.cotacao.politica_versao==card['politica_versao'],409,'VERSAO_CONCORRENTE','Política do cartão divergente.')
        require(auth['autorizada'] and auth['finalidade']=='CARTAO_PIX' and auth['modalidade'] is None,403,'COMPROVANTE_INVALIDO','Autorização de cartão necessária.')
        from app.modules.motor_credito.repository import regras
        with self.store.connect() as db:
            version,rules=regras(db)
            context=capacity(db,ctx,panel,rules,body.cotacao.referencia_simulacao_id)
        parcel=body.cotacao.parcela_maxima_centavos
        before=cents(panel['parcela_mensal_consolidada_brl'])+context['parcela_reservada_centavos']
        income=account['renda_mensal_centavos']
        def values(value):return dict(renda_mensal_brl=brl(income),parcela_mensal_consolidada_brl=brl(value),indice_comprometimento_renda_pct=float(value*100/income),renda_livre_brl=brl(income-value))
        reasons=[]
        if context['flag']!='BAIXA':reasons.append(dict(codigo='VULNERABILIDADE_ALTA' if context['flag']=='ALTA' else 'MODALIDADE_INCOMPATIVEL_RISCO',mensagem='O risco atual não permite financiar Pix no cartão.'))
        if parcel>context['margem_centavos']:reasons.append(dict(codigo='PRO_FORMA_EXCEDE_CAPACIDADE',mensagem='A parcela ultrapassa sua capacidade segura.'))
        if card['status']!='ATIVO' or body.cotacao.total_financiado_centavos>card['limite_disponivel_centavos']:reasons.append(dict(codigo='LIMITE_CARTAO_INSUFICIENTE',mensagem='O limite disponível não cobre o total financiado.'))
        approved=not reasons
        ctx.arch=panel_doc['arquitetura_dados']
        ctx.motor=dict(aplicavel=True,resultado='APROVADO' if approved else 'NEGADO',regras_versao=version,
            produto_versao=body.cotacao.politica_versao,canal='PIX',flag_vulnerabilidade=context['flag'],fit_produto='ALTO_FIT',
            prospectiva=dict(aplicavel=True,antes=values(before),depois=values(before+parcel),parcela_nova_brl=brl(parcel),
                parcela_maxima_segura=brl(context['margem_centavos']),aprovado=approved),
            trilha_arvore=[dict(ordem=1,no='N1_GOVERNANCA',nome='Autorização Pix do cartão',status='PASSOU'),
                dict(ordem=2,no='N2_VULNERABILIDADE',nome='Capacidade atual',status='PASSOU' if context['flag']=='BAIXA' else 'BLOQUEADO'),
                dict(ordem=3,no='PRO_FORMA',nome='Capacidade e limite futuros',status='PASSOU' if approved else 'BLOQUEADO')])
        return dict(instrumento='CARTAO_PIX',aprovada=approved,resultado=ctx.motor['resultado'],motivos=reasons,
            revisao_dados=account['revisao_dados'],regras_versao=version,contexto_capacidade=context,
            parcela_capacidade_centavos=parcel,motor_decisao=ctx.motor)
