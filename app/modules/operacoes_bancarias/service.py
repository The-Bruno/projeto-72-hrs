"""Proprietário financeiro: uma unidade de trabalho confirma todos os efeitos monetários."""
import json
from datetime import timedelta
from decimal import Decimal
from app.modules.operacoes_bancarias import repository as repo
from app.infrastructure.service import UseCases
from app.infrastructure.http.context import Outcome
from app.infrastructure.http.contracts import conferir
from app.infrastructure.http.runtime import current
from app.shared.errors import DomainError, require
from app.shared.finance import brl, cents, parse_stamp, schedule, stamp, calendar_add
from app.infrastructure.persistence.database import canonical, uid

class ServicoOperacoes(UseCases):
    def account(self, db, ctx):
        account = repo.buscar_conta_por_sessao_e_id(db, (ctx.session, ctx.account))
        require(account, 404, 'RECURSO_NAO_ENCONTRADO', 'Conta fictícia não encontrada nesta sessão.')
        return account


    def summary(self, account):
        return dict(conta_id=account['conta_id'], nome_ficticio=account['nome_ficticio'], iniciais=''.join((x[0] for x in account['nome_ficticio'].split()[:2])), perfil=account['perfil'], agencia_mascarada='9**', conta_mascarada=account['numero_ficticio'][:2] + '****-0', saldo_brl=brl(account['saldo_centavos']), reserva_brl=brl(account['reserva_centavos']), renda_mensal_brl=brl(account['renda_mensal_centavos']))

    def serializar_parcela(self, item):
        return {k.replace('_centavos', '_brl'): brl(v) if k.endswith('_centavos') else v for k, v in item.items() if k != 'contrato_id'}


    def serializar_contrato(self, c):
        return dict(
            contrato_id=c['contrato_id'], instituicao_id=c['instituicao_id'],
            conta_id=c['conta_id'], modalidade=c['produto_id'],
            principal_brl=brl(c['principal_centavos']),
            saldo_devedor_brl=brl(c['saldo_devedor_centavos']),
            taxa_mensal_pct=float(Decimal(c['taxa_mensal_decimal']) * 100),
            prazo_meses=c['prazo_meses'], parcela_mensal_brl=brl(c['parcela_mensal_centavos']),
            custo_total_simulado_brl=brl(c['custo_total_centavos']),
            contratado_em=c['contratado_em'], status=c['status'],
            parcelas_url=f"api/v1/emprestimos/contratos/{c['contrato_id']}/parcelas",
        )


    def registrar_contrato_e_parcelas(self, db, ctx, product, value, cron, rate, institution='BANESTES', credit_balance=True):
        contract = uid()
        now = stamp(self.store.clock())
        record = dict(
            contrato_id=contract, sessao_id=ctx.session, conta_id=ctx.account,
            instituicao_id=institution, contrato_origem_id=contract,
            produto_id=product, produto_versao='PROD-1',
            origem='CORE_BANESTES' if institution == 'BANESTES' else 'BANCO_SICOOB',
            principal_centavos=value, saldo_devedor_centavos=value,
            parcela_mensal_centavos=max(x['valor_centavos'] for x in cron),
            taxa_mensal_decimal=rate, custo_total_centavos=sum(x['valor_centavos'] for x in cron),
            prazo_meses=len(cron), atraso_dias_scr=0, contratado_em=now,
            atualizado_em=now, status='ATIVO', correlation_id=ctx.correlation,
        )
        repo.registrar_contrato_de_emprestimo(db, record)
        for parcel in cron:
            repo.registrar_parcela_do_contrato(db, dict(contrato_id=contract, **parcel))
        if institution == 'BANESTES' and credit_balance:
            repo.creditar_saldo_da_conta(db, (value, ctx.session, ctx.account))
        ctx.incrementar_revisao(db)
        return self.serializar_contrato(record)


    def buscar_simulacao_apta_para_contratacao(self, db, ctx, simulation):
        saved = repo.buscar_simulacao_da_conta_por_id(db, (simulation, ctx.session, ctx.account))
        require(saved, 404, 'RECURSO_NAO_ENCONTRADO', 'Simulação não encontrada para esta conta.')
        require(saved['contrato_id'] is None, 409, 'SIMULACAO_CONSUMIDA', 'Esta simulação já foi contratada.')
        require(parse_stamp(saved['expira_em']) > self.store.clock(), 409, 'SIMULACAO_EXPIRADA', 'Refaça a simulação para atualizar as condições.')
        require(saved['resultado'] != 'NEGADO', 422, 'SIMULACAO_NEGADA', 'Esta simulação não permite contratação.')
        return saved


    async def listar_contas_da_sessao(self, ctx):
        return lambda db: {'itens':[self.summary(a) for a in repo.listar_contas_da_sessao(db,(ctx.session,))]}

    async def contexto(self, ctx):
        def read(db):
            return self.account(db,ctx) | dict(revisao_dados=ctx.revisao(db),
                instituicoes={i['instituicao_id']:i['nome'] for i in repo.instituicoes(db)})
        return read

    async def dados_contratos(self, ctx, institution):
        require(institution in ('TODAS','BANESTES','SICOOB'),422,'VALIDACAO','Instituição inválida.')
        def read(db):
            all_items=repo.listar_contratos_da_conta(db,(ctx.session,ctx.account))
            items=[r for r in all_items if institution=='TODAS' or r['instituicao_id']==institution]
            current=self.store.clock().strftime('%Y-%m')
            normalized=[dict(instituicao_id=c['instituicao_id'],contrato_origem_id=c['contrato_origem_id'],
                contrato_id=c['contrato_id'],produto_id=c['produto_id'],competencia=current,
                saldo_centavos=c['saldo_devedor_centavos'],parcela_centavos=c['parcela_mensal_centavos'],
                atraso_dias=c['atraso_dias_scr'],atualizado_em=c['atualizado_em']) for c in items if c['status']=='ATIVO']
            references={r['contrato_id']:r['simulacao_id'] for r in repo.referencias_simulacoes(db,ctx)}
            for item in normalized:
                item.update(instrumento='EMPRESTIMO',referencia_simulacao_id=references.get(item['contrato_id']))
            projections={}
            for offset in range(1,7):
                month=calendar_add(self.store.clock(),months=offset).strftime('%Y-%m')
                projections[month]=repo.listar_parcelas_da_conta_por_mes_de_vencimento(db,(ctx.session,ctx.account,month,institution,institution))
            return dict(itens=[self.serializar_contrato(c) for c in items], contratos=items,
                registros=normalized,projecoes=projections,revisao_dados=ctx.revisao(db),
                instituicoes={i['instituicao_id']:i['nome'] for i in repo.instituicoes(db)})
        return read

    async def simulacao_contexto(self, ctx, simulation):
        return lambda db: self.buscar_simulacao_apta_para_contratacao(db,ctx,simulation)

    async def parcelas(self, ctx, contract):
        def read(db):
            saved=repo.buscar_contrato_da_conta_por_id(db,(contract,ctx.session,ctx.account))
            require(saved,404,'RECURSO_NAO_ENCONTRADO','Contrato não encontrado para esta conta.')
            return dict(contrato_id=contract,parcelas=[self.serializar_parcela(r) for r in repo.listar_parcelas_do_contrato(db,(contract,))],custo_total_simulado_brl=brl(saved['custo_total_centavos']))
        return read

    async def registrar_simulacao(self, ctx, body):
        document=conferir(self.http,ctx,body.cotacao,'motor_credito')
        quote=document['dados']
        data=dict(quote['simulacao'])
        ctx.motor=document['motor_decisao'];ctx.arch=document['arquitetura_dados']
        def write(db):
            require(quote['revisao_dados']==ctx.revisao(db),409,'VERSAO_CONCORRENTE','Dados mudaram durante a avaliação.')
            if ctx.motor['prospectiva']['aplicavel']:
                simulation=uid();now=self.store.clock()
                expiry=stamp(now+timedelta(seconds=quote['validade_segundos']))
                data.update(simulacao_id=simulation,expira_em=expiry)
                prospect=ctx.motor['prospectiva']
                repo.registrar_simulacao_de_emprestimo(db,dict(simulacao_id=simulation,sessao_id=ctx.session,
                    conta_id=ctx.account,execucao_id=quote['painel_execucao_id'],produto_id=quote['modalidade'],
                    produto_versao='PROD-1',regras_versao=quote['regras_versao'],fit_versao='FIT-DEMO-1',
                    canal=quote['canal'],valor_centavos=cents(data['valor_brl']),prazo_meses=data['prazo_meses'],
                    parcela_pro_forma_centavos=cents(data['parcela_pro_forma_brl']),custo_total_centavos=cents(data['custo_total_simulado_brl']),
                    resultado=data['resultado'],fit=ctx.motor['fit_produto'],antes_json=canonical(prospect['antes']),
                    depois_json=canonical(prospect['depois']),trilha_json=canonical(ctx.motor['trilha_arvore']),
                    cronograma_json=canonical(quote['cronograma_centavos']),criada_em=stamp(now),expira_em=expiry,correlation_id=ctx.correlation))
            return data
        return write

    def contratar(self, db, ctx, body, pix=False):
        document=conferir(self.http,ctx,body.avaliacao,'motor_credito')
        decision=document['dados'];ctx.motor=document['motor_decisao'];ctx.arch=document['arquitetura_dados']
        saved=self.buscar_simulacao_apta_para_contratacao(db,ctx,body.simulacao_id)
        require((saved['canal']=='PIX')==pix,409,'CONTEXTO_DIVERGENTE','Use o fluxo correspondente à simulação.')
        require(body.aceito_condicoes,422,'CIENCIA_NECESSARIA','Confirme as condições da simulação.')
        require(saved['fit']!='MEDIO_FIT' or body.ciencia_alerta,422,'CIENCIA_NECESSARIA','Confirme a ciência do alerta de adequação.')
        require(saved['regras_versao']==decision['regras_versao'],409,'VERSAO_CONCORRENTE','A política mudou. Refaça a simulação.')
        require(decision['revisao_dados']==ctx.revisao(db) and decision['modalidade']==saved['produto_id']
            and decision['canal']==saved['canal'],409,'CONTEXTO_DIVERGENTE','Avaliação financeira desatualizada.')
        require(cents(decision['simulacao']['valor_brl'])==saved['valor_centavos']
            and decision['simulacao']['prazo_meses']==saved['prazo_meses'],409,'CONTEXTO_DIVERGENTE','Avaliação não corresponde à simulação.')
        if not decision['aprovada']:
            reason=decision['motivos'][0]
            raise DomainError(422,reason['codigo'],reason['mensagem'],ctx.motor['prospectiva'])
        require(cents(decision['simulacao']['parcela_pro_forma_brl'])==saved['parcela_pro_forma_centavos'],409,'VERSAO_CONCORRENTE','Condições do produto mudaram.')
        data=self.registrar_contrato_e_parcelas(db,ctx,saved['produto_id'],saved['valor_centavos'],json.loads(saved['cronograma_json']),decision['taxa_mensal_decimal'],credit_balance=not pix)
        repo.vincular_contrato_a_simulacao(db,(data['contrato_id'],saved['simulacao_id']))
        data['simulacao_id']=saved['simulacao_id']
        return data

    async def efetivar(self, ctx, body):
        caller=current.get().caller
        require((body.comando=='SICOOB' and caller=='fontes_externas') or
            (body.comando=='BANESTES' and caller=='emprestimos'),403,'ORIGEM_NAO_AUTORIZADA','Comando financeiro incompatível com o chamador.')
        def write(db):
            if body.comando=='SICOOB':
                require(body.valor_brl is not None and body.prazo_meses is not None,422,'VALIDACAO','Valor e prazo obrigatórios.')
                value=cents(body.valor_brl)
                contract=self.registrar_contrato_e_parcelas(db,ctx,'CREDITO_PESSOAL',value,schedule(value,'0',body.prazo_meses,self.store.clock()),'0','SICOOB')
                return Outcome(dict(contrato=contract,parcela_mensal_brl=contract['parcela_mensal_brl'],revisao_dados=ctx.revisao(db),refletido_em=['OPEN_FINANCE','SCR_BACEN'],politica='SIMULADOR_EXTERNO_SEM_MOTOR_BANESTES'),201)
            return Outcome(self.contratar(db,ctx,body),201)
        return write

    async def efetivar_pix(self, ctx, body):
        query=conferir(self.http,ctx,body.consulta,'pix')['dados']
        require(current.get().caller=='pix',403,'ORIGEM_NAO_AUTORIZADA','Comando exclusivo do Pix.')
        def write(db):
            require(parse_stamp(query['expira_em'])>self.store.clock() and query['confirmada_em'],409,'CONSULTA_EXPIRADA','Consulta Pix precisa ser confirmada e vigente.')
            require(not repo.buscar_pagamento_pix_por_consulta(db,(query['consulta_id'],)),409,'CONSULTA_CONSUMIDA','Este Pix já foi confirmado.')
            account=self.account(db,ctx);contract=None
            if body.forma_pagamento=='SALDO':
                require(not body.simulacao_id,422,'VALIDACAO','Saldo não usa simulação de crédito.')
                require(account['saldo_centavos']>=query['valor_centavos'],422,'SALDO_INSUFICIENTE','Saldo insuficiente. Nenhum débito foi feito.')
                repo.debitar_saldo_da_conta(db,(query['valor_centavos'],ctx.session,ctx.account))
            elif body.forma_pagamento=='CREDITO':
                saved=self.buscar_simulacao_apta_para_contratacao(db,ctx,body.simulacao_id)
                require(saved['valor_centavos']==query['valor_centavos'],422,'VALIDACAO','Valor do crédito deve ser igual ao Pix.')
                original=ctx.request_auditado(db,saved['correlation_id'],'CREDITO_SIMULADO',saved['simulacao_id'])
                require(original and original.get('consulta_pix_id')==query['consulta_id'],409,'CONTEXTO_DIVERGENTE','A simulação pertence a outra consulta Pix.')
                contract=self.contratar(db,ctx,body,pix=True)['contrato_id']
            else:
                require(body.reserva_cartao is not None and body.aceito_condicoes and body.simulacao_id is None,422,'CIENCIA_NECESSARIA','Reserva e aceite do cartão são obrigatórios.')
                reservation=conferir(self.http,ctx,body.reserva_cartao,'cartoes')['dados']
                require(reservation['consulta_id']==query['consulta_id'] and reservation['estado']=='RESERVADA',403,'COMPROVANTE_INVALIDO','Reserva incompatível com o Pix.')
            identifier=uid()
            repo.registrar_pagamento_pix(db,dict(pix_id=identifier,sessao_id=ctx.session,conta_id=ctx.account,
                consulta_id=query['consulta_id'],forma_pagamento=body.forma_pagamento,valor_centavos=query['valor_centavos'],
                valor_recebido_centavos=query['valor_centavos'],contrato_id=contract,
                reserva_cartao_id=reservation['reserva_id'] if body.forma_pagamento=='CARTAO' else None,criada_em=stamp(),correlation_id=ctx.correlation))
            return Outcome(dict(pix_id=identifier,valor_brl=brl(query['valor_centavos']),valor_recebido_brl=brl(query['valor_centavos']),
                forma_pagamento=body.forma_pagamento,novo_saldo_brl=brl(self.account(db,ctx)['saldo_centavos']),contrato_id=contract,
                consulta_id=query['consulta_id'],simulacao_id=body.simulacao_id),201)
        return write

    async def resultado_pix(self,ctx,identifier):
        def read(db):
            item=repo.buscar_pagamento_pix_por_consulta(db,(identifier,))
            if item:
                require(item['sessao_id']==ctx.session and item['conta_id']==ctx.account,404,'RECURSO_NAO_ENCONTRADO','Pagamento não encontrado nesta conta.')
                return dict(item,efetivado=True,ausencia_definitiva=False)
            active=(ctx.session,ctx.account) in self.http.active_mutations.values()
            return dict(consulta_id=identifier,efetivado=False,ausencia_definitiva=not active)
        return read
