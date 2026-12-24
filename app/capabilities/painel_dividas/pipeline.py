"""Capacidade corporativa reutilizável: fontes, Bronze, Silver, Gold e linhagem."""
import hashlib
import json
from decimal import Decimal
from app.domain import DomainError, require
from app.finance import brl, cents, calendar_add, percentage, policy_metrics, stamp
from app.storage.database import canonical, insert, row, rows, uid


class PainelDividasCapability:
    def source(self, db, ctx, source):
        self.account(db, ctx)
        if source != 'CORE_BANESTES':
            self.consent(db, ctx, True)
        if source in getattr(self.store, 'failed_sources', set()):
            raise DomainError(503, 'FONTE_INDISPONIVEL', 'Fonte simulada indisponível.')
        institution = 'BANESTES' if source == 'CORE_BANESTES' else 'SICOOB'
        contracts = rows(db, 'SELECT * FROM contratos_credito WHERE sessao_id=? AND conta_id=? AND instituicao_id=? AND status=?', (ctx.session, ctx.account, institution, 'ATIVO'))
        current = self.store.clock().strftime('%Y-%m')
        history = rows(db, 'SELECT * FROM snapshots_dividas_fonte WHERE sessao_id=? AND conta_id=? AND fonte=? AND competencia<?', (ctx.session, ctx.account, source, current))
        normalized = [dict(instituicao_id=c['instituicao_id'], contrato_origem_id=c['contrato_origem_id'], contrato_id=c['contrato_id'],
                           produto_id=c['produto_id'], competencia=current, saldo_centavos=c['saldo_devedor_centavos'],
                           parcela_centavos=c['parcela_mensal_centavos'], atraso_dias=c['atraso_dias_scr'] if source == 'SCR_BACEN' else 0,
                           atualizado_em=c['atualizado_em']) for c in contracts]
        lookup = {c['contrato_origem_id']: c for c in contracts}
        for item in history:
            normalized.append(dict(item, contrato_id=lookup[item['contrato_origem_id']]['contrato_id'], produto_id=lookup[item['contrato_origem_id']]['produto_id']))
        revision = row(db, 'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?', (ctx.session,))['revisao_dados']
        if source == 'OPEN_FINANCE':
            converted = [dict(institutionId=r['instituicao_id'], contractId=r['contrato_origem_id'], internalId=r['contrato_id'], productCode=r['produto_id'],
                              outstandingBalance=brl(r['saldo_centavos']), monthlyInstallment=brl(r['parcela_centavos']), currency='BRL',
                              competence=r['competencia'], updatedAt=r['atualizado_em']) for r in normalized]
            return dict(provider=source, revisao_dados=revision, atualizado_em=stamp(), contratos=[r for r in converted if r['competence']==current], historico=[r for r in converted if r['competence']!=current])
        if source == 'SCR_BACEN':
            converted = [dict(instituicao_id=r['instituicao_id'], numero_contrato=r['contrato_origem_id'], contrato_id=r['contrato_id'], modalidade=r['produto_id'],
                              saldo_devedor_centavos=r['saldo_centavos'], prestacao_mensal_centavos=r['parcela_centavos'], dias_atraso=r['atraso_dias'],
                              competencia=r['competencia'], data_atualizacao=r['atualizado_em']) for r in normalized]
            return dict(provider=source, revisao_dados=revision, data_base=current, operacoes=[r for r in converted if r['competencia']==current], historico=[r for r in converted if r['competencia']!=current])
        return dict(provider=source, revisao_dados=revision, registros=normalized)

    def normalize(self, source, payload):
        if source == 'CORE_BANESTES':
            return payload['registros']
        result = []
        for item in payload.get('contratos', payload.get('operacoes', [])) + payload['historico']:
            if source == 'OPEN_FINANCE':
                require(item['currency']=='BRL', 503, 'DADOS_INSUFICIENTES', 'Moeda incompatível na fonte.')
                result.append(dict(instituicao_id=item['institutionId'], contrato_origem_id=item['contractId'], contrato_id=item['internalId'],
                                   produto_id=item['productCode'], competencia=item['competence'], saldo_centavos=cents(item['outstandingBalance']),
                                   parcela_centavos=cents(item['monthlyInstallment']), atraso_dias=0, atualizado_em=item['updatedAt']))
            else:
                result.append(dict(instituicao_id=item['instituicao_id'], contrato_origem_id=item['numero_contrato'], contrato_id=item['contrato_id'],
                                   produto_id=item['modalidade'], competencia=item['competencia'], saldo_centavos=item['saldo_devedor_centavos'],
                                   parcela_centavos=item['prestacao_mensal_centavos'], atraso_dias=item['dias_atraso'], atualizado_em=item['data_atualizacao']))
        return result

    def cached_panel(self, db, ctx):
        consent = self.consent(db, ctx, True)
        if getattr(self.store,'failed_sources',set()):
            return None
        latest=row(db,'SELECT status FROM pipeline_execucoes WHERE sessao_id=? AND conta_id=? ORDER BY rowid DESC LIMIT 1',(ctx.session,ctx.account))
        if latest and latest['status']=='FALHOU':
            return None
        revision = row(db, 'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?', (ctx.session,))['revisao_dados']
        version, _ = self.store.rules(db)
        execution = row(db, 'SELECT * FROM pipeline_execucoes WHERE sessao_id=? AND conta_id=? AND revisao_dados=? AND regras_versao=? AND consentimento_id=? AND status=? ORDER BY concluida_em DESC LIMIT 1',
                        (ctx.session, ctx.account, revision, version, consent['consentimento_id'], 'CONCLUIDA'))
        return self.read_panel(db, ctx, execution['execucao_id']) if execution else None

    def pipeline(self, ctx, sources):
        try:
            return self._publish_pipeline(ctx,sources)
        except DomainError as failure:
            self.record_pipeline_failure(ctx,sources,failure)
            raise

    def record_pipeline_failure(self,ctx,sources,failure):
        """Preserva Bronze/qualidade da tentativa sem publicar uma Gold parcial."""
        with self.store.transaction() as db:
            consent=self.consent(db,ctx,True)
            execution=uid()
            revision=row(db,'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?',(ctx.session,))['revisao_dados']
            quality=dict(completa=False,rejeitados=1,motivo=failure.code,mensagem=failure.message)
            insert(db,'pipeline_execucoes',dict(execucao_id=execution,sessao_id=ctx.session,conta_id=ctx.account,
                   consumidor=getattr(ctx,'consumer','APP_PF_BANESTES'),consentimento_id=consent['consentimento_id'],
                   revisao_dados=revision,regras_versao=self.store.rules(db)[0],semantica_versao='SEM-1',
                   correlation_id=ctx.correlation,iniciada_em=stamp(),concluida_em=stamp(),status='FALHOU',qualidade_json=canonical(quality)))
            for source,payload in sources.items():
                raw=canonical(payload)
                insert(db,'datalake_bronze_raw',dict(bronze_id=uid(),execucao_id=execution,fonte=source,coletado_em=stamp(),
                       correlation_id=ctx.correlation,http_status=payload.get('_http_status',200),payload_json=raw,
                       hash_sha256=hashlib.sha256(raw.encode()).hexdigest()))
            ctx.arch=dict(aplicavel=True,capacidade='PAINEL_DIVIDAS',execucao_id=execution,semantica_versao='SEM-1',
                          revisao_dados=revision,completude='FALHOU',atualizado_em=stamp(),fontes=list(sources),
                          bronze={'registros':len(sources)},silver={'registros':0},gold={'registros':0},qualidade=quality)
            ctx.event('BRONZE','FALHOU',quality,db)

    def _publish_pipeline(self, ctx, sources):
        require(set(sources)=={'CORE_BANESTES','OPEN_FINANCE','SCR_BACEN'}, 503, 'FONTE_INDISPONIVEL', 'As três fontes são obrigatórias.')
        with self.store.transaction() as db:
            consent = self.consent(db, ctx, True)
            account = self.account(db, ctx)
            version, rules = self.store.rules(db)
            revision = row(db, 'SELECT revisao_dados FROM demo_sessoes WHERE sessao_id=?', (ctx.session,))['revisao_dados']
            require(all(s['revisao_dados']==revision for s in sources.values()), 409, 'VERSAO_CONCORRENTE', 'Dados mudaram durante a consulta. Tente novamente.')
            execution = uid()
            insert(db, 'pipeline_execucoes', dict(execucao_id=execution, sessao_id=ctx.session, conta_id=ctx.account,
                   consumidor=getattr(ctx, 'consumer', 'APP_PF_BANESTES'), consentimento_id=consent['consentimento_id'], revisao_dados=revision,
                   regras_versao=version, semantica_versao='SEM-1', correlation_id=ctx.correlation, iniciada_em=stamp(),
                   status='EM_EXECUCAO', qualidade_json='{}'))
            grouped = {}
            for source, payload in sources.items():
                bronze = uid()
                insert(db, 'datalake_bronze_raw', dict(bronze_id=bronze, execucao_id=execution, fonte=source, coletado_em=stamp(),
                       correlation_id=ctx.correlation, http_status=200, payload_json=canonical(payload), hash_sha256=hashlib.sha256(canonical(payload).encode()).hexdigest()))
                for index, item in enumerate(self.normalize(source, payload)):
                    require(bool(item['contrato_origem_id']) and item['saldo_centavos']>=0 and item['parcela_centavos']>=0,
                            503, 'DADOS_INSUFICIENTES', 'Contrato sem identidade ou valor válido.')
                    key = (item['instituicao_id']+':'+item['contrato_origem_id'], item['competencia'])
                    grouped.setdefault(key, []).append((source, item, bronze, index))
            ctx.event('BRONZE', details={'fontes': list(sources)}, db=db)
            conflicts = []
            current = self.store.clock().strftime('%Y-%m')
            for (key, month), candidates in grouped.items():
                preferred = sorted(candidates, key=lambda r: (r[0]=='CORE_BANESTES', r[0]=='OPEN_FINANCE', r[1]['atualizado_em']), reverse=True)[0]
                source, selected, _, _ = preferred
                if len({(r[1]['saldo_centavos'],r[1]['parcela_centavos']) for r in candidates})>1:
                    conflicts.append({'chave': key, 'competencia': month, 'fonte_preferida': source})
                silver = uid()
                insert(db, 'datalake_silver_dividas', dict(silver_id=silver, execucao_id=execution, chave_canonica=key,
                       instituicao_id=selected['instituicao_id'], contrato_origem_id=selected['contrato_origem_id'], produto_id=selected['produto_id'], produto_versao='PROD-1',
                       competencia=month, saldo_centavos=selected['saldo_centavos'], parcela_centavos=selected['parcela_centavos'],
                       atraso_max_dias=max(r[1]['atraso_dias'] for r in candidates), fonte_preferida=source,
                       fontes_json=canonical(sorted({r[0] for r in candidates})), qualidade_json=canonical({'completa': True})))
                for _, _, bronze, index in candidates:
                    insert(db, 'silver_linhagem_bronze', dict(silver_id=silver, bronze_id=bronze, caminho_json=f'registros/{index}'))
            ctx.event('SILVER', details={'registros_unicos': len(grouped)}, db=db)
            items = rows(db, 'SELECT * FROM datalake_silver_dividas WHERE execucao_id=? AND competencia=?', (execution, current))
            total, payment = sum(r['saldo_centavos'] for r in items), sum(r['parcela_centavos'] for r in items)
            outside = sum(r['saldo_centavos'] for r in items if r['instituicao_id']!='BANESTES')
            delay = max((r['atraso_max_dias'] for r in items), default=0)
            try:
                metrics = policy_metrics(account['renda_mensal_centavos'], payment, delay, rules)
            except ValueError as exc:
                raise DomainError(503, 'DADOS_INSUFICIENTES', str(exc)) from exc
            insert(db, 'semantic_painel_dividas', dict(execucao_id=execution, competencia_atual=current, renda_centavos=account['renda_mensal_centavos'],
                   divida_total_consolidada_centavos=total, parcela_mensal_consolidada_centavos=payment, saldo_externo_centavos=outside,
                   indice_comprometimento_renda_pct=str(metrics['indice']), exposicao_externa_pct=str(percentage(outside,total)),
                   margem_segura_disponivel_centavos=metrics['margem_centavos'], renda_livre_centavos=metrics['renda_livre_centavos'],
                   maior_atraso_scr_dias=delay, flag_vulnerabilidade_semantica=metrics['flag'], calculada_em=stamp(), catalogo_versao='SEM-1'))
            for aggregate in rows(db, 'SELECT competencia,SUM(saldo_centavos) saldo,SUM(parcela_centavos) parcela FROM datalake_silver_dividas WHERE execucao_id=? GROUP BY competencia', (execution,)):
                insert(db, 'semantic_evolucao_mensal', dict(execucao_id=execution, competencia=aggregate['competencia'],
                       tipo='ATUAL' if aggregate['competencia']==current else 'HISTORICO_FICTICIO', divida_centavos=aggregate['saldo'], parcela_centavos=aggregate['parcela']))
            for offset in range(1,7):
                month = calendar_add(self.store.clock(), months=offset).strftime('%Y-%m')
                future = rows(db, 'SELECT p.* FROM parcelas_credito p JOIN contratos_credito c USING(contrato_id) WHERE c.sessao_id=? AND c.conta_id=? AND substr(p.vencimento,1,7)=?', (ctx.session,ctx.account,month))
                insert(db, 'semantic_evolucao_mensal', dict(execucao_id=execution, competencia=month, tipo='PROJECAO',
                       divida_centavos=sum(r['saldo_apos_centavos'] for r in future), parcela_centavos=sum(r['valor_centavos'] for r in future)))
            db.execute('UPDATE pipeline_execucoes SET status=?,concluida_em=?,qualidade_json=? WHERE execucao_id=?', ('CONCLUIDA',stamp(),canonical({'completa':True,'conflitos':conflicts,'rejeitados':0}),execution))
            ctx.event('GOLD', details={'execucao_id': execution, 'flag': metrics['flag']}, db=db)
            return self.read_panel(db, ctx, execution)

    def read_panel(self, db, ctx, execution):
        gold = row(db, 'SELECT * FROM semantic_painel_dividas WHERE execucao_id=?', (execution,))
        run = row(db, 'SELECT * FROM pipeline_execucoes WHERE execucao_id=?', (execution,))
        items = rows(db, 'SELECT s.*,i.nome instituicao_nome,c.contrato_id FROM datalake_silver_dividas s JOIN instituicoes i USING(instituicao_id) JOIN contratos_credito c ON c.sessao_id=? AND c.conta_id=? AND c.instituicao_id=s.instituicao_id AND c.contrato_origem_id=s.contrato_origem_id WHERE s.execucao_id=? AND s.competencia=?', (ctx.session,ctx.account,execution,gold['competencia_atual']))
        count = db.execute('SELECT count(*) FROM datalake_silver_dividas WHERE execucao_id=?',(execution,)).fetchone()[0]
        ctx.arch = dict(aplicavel=True, capacidade='PAINEL_DIVIDAS', execucao_id=execution, semantica_versao='SEM-1', revisao_dados=run['revisao_dados'],
                        completude='COMPLETA', atualizado_em=gold['calculada_em'], fontes=['CORE_BANESTES','OPEN_FINANCE','SCR_BACEN'],
                        bronze={'registros':3}, silver={'registros_historicos_e_atuais':count,'contratos_atuais_unicos':len(items),
                                                       'duplicatas_atuais_removidas':sum(len(json.loads(i['fontes_json']))-1 for i in items)},
                        gold={'registros':1,'catalogo_versao':'SEM-1'}, qualidade=json.loads(run['qualidade_json']))
        institutions = []
        for institution in sorted({r['instituicao_id'] for r in items}):
            subset = [r for r in items if r['instituicao_id']==institution]
            amount = sum(r['saldo_centavos'] for r in subset)
            institutions.append(dict(instituicao_id=institution,nome=subset[0]['instituicao_nome'],divida_total_brl=brl(amount),
                                     parcela_mensal_brl=brl(sum(r['parcela_centavos'] for r in subset)),participacao_pct=float(percentage(amount,gold['divida_total_consolidada_centavos']))))
        return dict(conta_id=ctx.account, execucao_id=execution,semantica_versao='SEM-1',atualizado_em=gold['calculada_em'],
                    divida_total_consolidada_brl=brl(gold['divida_total_consolidada_centavos']),parcela_mensal_consolidada_brl=brl(gold['parcela_mensal_consolidada_centavos']),
                    indice_comprometimento_renda_pct=float(Decimal(gold['indice_comprometimento_renda_pct'])),exposicao_externa_pct=float(Decimal(gold['exposicao_externa_pct'])),
                    margem_segura_disponivel_brl=brl(gold['margem_segura_disponivel_centavos']),flag_vulnerabilidade_semantica=gold['flag_vulnerabilidade_semantica'],
                    renda_mensal_brl=brl(gold['renda_centavos']),renda_livre_brl=brl(gold['renda_livre_centavos']),maior_atraso_scr_dias=gold['maior_atraso_scr_dias'],
                    contratos=[dict(chave_canonica=r['chave_canonica'],instituicao_id=r['instituicao_id'],instituicao_nome=r['instituicao_nome'],contrato_origem_id=r['contrato_origem_id'],
                                    modalidade=r['produto_id'],saldo_devedor_brl=brl(r['saldo_centavos']),parcela_mensal_brl=brl(r['parcela_centavos']),atraso_dias=r['atraso_max_dias'],fontes=json.loads(r['fontes_json']),contrato_id=r['contrato_id']) for r in items],
                    evolucao_mensal=[dict(competencia=r['competencia'],tipo=r['tipo'],divida_total_brl=brl(r['divida_centavos']),parcela_mensal_brl=brl(r['parcela_centavos'])) for r in rows(db,'SELECT * FROM semantic_evolucao_mensal WHERE execucao_id=? ORDER BY competencia',(execution,))],por_instituicao=institutions)
