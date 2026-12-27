"""Serviços de aplicação e domínio · consentimentos."""
from app.modules.consentimentos import repository as consentimentos_repo
from app.infrastructure.service import UseCases
from app.shared.errors import require
from app.shared.finance import parse_stamp, stamp
from app.infrastructure.persistence.database import PRODUCTS, canonical, uid
from datetime import timedelta

class ConsentDomain:

    def preferences(self, db, ctx):
        saved = consentimentos_repo.buscar_ultimo_consentimento_de_ofertas_da_conta(db, (ctx.session, ctx.account))
        result = dict(consentimento_id=None, conta_id=ctx.account, versao=0, texto_versao='OFERTAS-1', modalidades={key: False for key in PRODUCTS}, ofertas_credito_pix=False, pix_habilitado_em=None, pix_eficaz_em=None, criado_em=None, carencia_referencia_horas=24, carencia_efetiva_horas=0 if self.store.mode == 'DEMONSTRACAO' else 24, caminho_alteracao='Início → Preferências de Ofertas')
        if saved:
            result.update({k: saved[k] for k in ['consentimento_id', 'versao', 'texto_versao', 'pix_habilitado_em', 'pix_eficaz_em', 'criado_em']})
            result['ofertas_credito_pix'] = bool(saved['pix_autorizado'])
            result['carencia_efetiva_horas'] = saved['carencia_efetiva_horas']
            result['modalidades'] = {r['produto_id']: bool(r['autorizado']) for r in consentimentos_repo.listar_modalidades_do_consentimento(db, (saved['consentimento_id'],))}
        return result

    def save_preferences(self, db, ctx, body):
        old = self.preferences(db, ctx)
        require(body['versao_esperada'] == old['versao'], 409, 'VERSAO_CONCORRENTE', 'Atualize as preferências antes de salvar.')
        require(set(body['modalidades']) == set(PRODUCTS), 422, 'VALIDACAO', 'Informe exatamente as sete modalidades.')
        enabled = body['ofertas_credito_pix']
        now = stamp(self.store.clock())
        hours = old['carencia_efetiva_horas']
        started = (old['pix_habilitado_em'] if old['ofertas_credito_pix'] else now) if enabled else None
        effective = stamp(parse_stamp(started) + timedelta(hours=hours)) if started else None
        consent = uid()
        consentimentos_repo.registrar_consentimento_de_ofertas(db, dict(consentimento_id=consent, sessao_id=ctx.session, conta_id=ctx.account, versao=old['versao'] + 1, pix_autorizado=int(enabled), pix_habilitado_em=started, pix_eficaz_em=effective, carencia_efetiva_horas=hours, texto_versao=body['texto_versao'], criado_em=stamp(), correlation_id=ctx.correlation))
        for product, authorized in body['modalidades'].items():
            consentimentos_repo.registrar_modalidade_do_consentimento(db, dict(consentimento_id=consent, produto_id=product, produto_versao='PROD-1', autorizado=int(authorized)))
        return self.preferences(db, ctx)

    def consent(self, db, ctx, required=False):
        value = consentimentos_repo.buscar_ultimo_consentimento_open_finance_da_conta(db, (ctx.session, ctx.account))
        if required:
            require(value and value['status'] == 'AUTORIZADO', 403, 'CONSENTIMENTO_OF_AUSENTE', 'Autorize as fontes simuladas no Painel de Dívidas para avaliar sua capacidade.')
        return value or {'status': 'NAO_INFORMADO', 'versao': 0, 'consentimento_id': None, 'criado_em': None}

    def save_consent(self, db, ctx, authorize, expected, revoke=False):
        current = self.consent(db, ctx)
        require(current['versao'] == expected, 409, 'VERSAO_CONCORRENTE', 'Atualize o consentimento antes de salvar.')
        consentimentos_repo.registrar_consentimento_open_finance(db, dict(consentimento_id=uid(), sessao_id=ctx.session, conta_id=ctx.account, versao=expected + 1, status='REVOGADO' if revoke else 'AUTORIZADO' if authorize else 'RECUSADO', escopo_json=canonical(['DIVIDAS_OPEN_FINANCE', 'CONSULTA_SCR_SIMULADA']), texto_versao='OF-1', criado_em=stamp(), correlation_id=ctx.correlation))
        return self.consent(db, ctx)

class ServicoConsentimentos(UseCases, ConsentDomain):

    async def consultar_preferencias(self, ctx, conta_id):
        return lambda db: self.preferences(db, ctx)

    async def salvar_preferencias(self, ctx, conta_id, body):
        return lambda db: self.save_preferences(db, ctx, body.model_dump())

    async def consultar_consentimento_open_finance(self, ctx, conta_id):
        return lambda db: self.consent(db, ctx)

    async def salvar_consentimento_open_finance(self, ctx, conta_id, body):
        return lambda db: self.save_consent(db, ctx, body.autorizar, body.versao_esperada)

    async def revogar_consentimento_open_finance(self, ctx, conta_id, versao_esperada):
        return lambda db: self.save_consent(db, ctx, False, versao_esperada, True)

    async def avaliar(self, ctx, body):
        with self.store.connect() as db:
            preferences = self.preferences(db, ctx)
            consent = self.consent(db, ctx)
        card = body.finalidade == 'CARTAO_PIX'
        require(not card or (body.canal == 'PIX' and body.modalidade is None),422,'VALIDACAO','Cartão Pix tem finalidade e canal próprios.')
        allowed = card or body.canal in ('SOLICITACAO_CLIENTE', 'FONTES') or preferences['modalidades'].get(body.modalidade, False)
        effective = bool(preferences['pix_eficaz_em']) and parse_stamp(preferences['pix_eficaz_em']) <= self.store.clock()
        if body.canal == 'PIX':
            allowed = allowed and preferences['ofertas_credito_pix'] and effective
        reasons = []
        if not allowed:
            code, message = 'OFERTA_NAO_AUTORIZADA','A modalidade de empréstimo não está autorizada nas suas preferências.'
            if body.canal == 'PIX':
                if not preferences['ofertas_credito_pix']:
                    code,message='PIX_NAO_AUTORIZADO','Ofertas de crédito no Pix não estão autorizadas nas suas preferências.'
                elif not effective:
                    code,message='CARENCIA_PIX_ATIVA','A autorização de crédito no Pix ainda está no prazo de carência.'
            reasons.append(dict(codigo=code, mensagem=message))
        if consent['status'] != 'AUTORIZADO':
            reasons.append(dict(codigo='CONSENTIMENTO_OF_AUSENTE', mensagem='Autorize a consulta às fontes simuladas para avaliar sua capacidade.'))
        if body.canal != 'FONTES':
            ctx.motor.update(aplicavel=True,resultado='NAO_CONCLUIDA' if not reasons else 'NEGADO',canal=body.canal,
                trilha_arvore=[dict(ordem=1,no='N1_GOVERNANCA',nome='Governança / Opt-in',
                    status='PASSOU' if not reasons else 'BLOQUEADO',entrada=body.canal,limite=None,
                    regra_chave='AUTORIZACOES_VIGENTES',regra_versao=None,
                    motivo='Autorização vigente.' if not reasons else reasons[0]['mensagem'])])
        return dict(autorizada=not reasons, motivos=reasons, canal=body.canal, modalidade=body.modalidade, finalidade=body.finalidade,
            versoes=dict(ofertas=preferences['versao'], fontes=consent['versao']),
            consentimento_fontes_id=consent['consentimento_id'], consentimento_id=consent['consentimento_id'],
            carencia_eficaz=effective, carencia_efetiva_horas=preferences['carencia_efetiva_horas'])
