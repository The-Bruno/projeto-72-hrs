"""Premissas controladas pelo Motor. Não consulta contas nem cria simulações."""
import json
from types import SimpleNamespace
from app.modules.motor_credito import repository as repo
from app.shared.finance import brl, policy_metrics
from app.shared.errors import require


def preparar(ctx, db, cenario_id, modalidade, versao):
    require(cenario_id in {f'SC-{i:02}' for i in range(1,14)},404,
            'CENARIO_NAO_ENCONTRADO','Cenário fictício não encontrado.')
    version,rules=repo.regras(db)
    require(not versao or versao==version,409,'VERSAO_INDISPONIVEL','Versão de política indisponível.')
    config=repo.buscar_produto_de_credito_por_id_e_versao(db,(modalidade,'PROD-1'))
    require(config,422,'MODALIDADE_INCOMPATIVEL','Produto demonstrativo indisponível.')
    require(cenario_id in ('SC-02','SC-03','SC-07','SC-08','SC-13') or modalidade=='CREDITO_PESSOAL',
            422,'MODALIDADE_INCOMPATIVEL','Modalidade incompatível com esta história.')
    debtor=cenario_id=='SC-02';saver=cenario_id in ('SC-04','SC-05')
    income=400000 if debtor else 800000 if saver else 600000
    payment=180000 if debtor else 32000 if saver else 260000 if cenario_id=='SC-06' else 192000 if cenario_id=='SC-13' else 60000
    metrics=policy_metrics(income,payment,45 if debtor else 0,rules)
    ctx.contexto_conta=dict(perfil='DEVEDOR' if debtor else 'POUPADOR' if saver else 'BOM_PAGADOR',
        elegibilidades_json=json.dumps({key:True for key in ('consignavel','clt','pf','recebivel','imovel','bem','fgts')}),
        revisao_dados=0)
    panel=dict(execucao_id=None,renda_mensal_brl=brl(income),parcela_mensal_consolidada_brl=brl(payment),
        margem_segura_disponivel_brl=brl(metrics['margem_centavos']),
        flag_vulnerabilidade_semantica=metrics['flag'],indice_comprometimento_renda_pct=float(metrics['indice']))
    # Valores/prazos da história passam pelos mesmos limites e cálculos da cotação operacional.
    amount=100000 if cenario_id=='SC-05' else 50 if cenario_id=='SC-09' else 1000
    months=max(12,config['prazo_min'])
    offer=cenario_id=='SC-08'
    cotar=cenario_id in ('SC-02','SC-03','SC-04','SC-05','SC-06','SC-10','SC-13')
    body=SimpleNamespace(modalidade=modalidade,canal='OFERTA_ATIVA' if offer else 'SOLICITACAO_CLIENTE',
                         valor_brl=amount if cotar else None,prazo_meses=months)
    premise=dict(conta_ficticia='ACC-01' if debtor else 'ACC-03' if saver else 'ACC-02',
        renda_brl=brl(income),parcelas_atuais_brl=brl(payment),atraso_scr_dias=45 if debtor else 0,
        reserva_brl=80000 if saver else 12000,valor_brl=amount,prazo_meses=months,
        fontes_autorizadas=cenario_id!='SC-12',ofertas_opt_in=cenario_id!='SC-07',
        pix_opt_in=cenario_id=='SC-10',divida_sicoob_brl=24000 if cenario_id=='SC-06' else 0,
        cotacao_aplicavel=cotar,tipo_valor='COTACAO' if cotar else 'PIX' if cenario_id=='SC-09' else 'NAO_APLICAVEL',
        variacao_didatica=cenario_id=='SC-13',
        observacao='Autorizações assumidas para ilustrar a política; não foram concedidas na sessão.')
    return body,panel,premise
