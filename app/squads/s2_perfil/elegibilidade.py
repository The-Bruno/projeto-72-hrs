"""Squad 2 · Catálogo e elegibilidade das modalidades de crédito."""
from datetime import date, datetime, timezone
from decimal import Decimal
from app.database import one, many
from app.models import cents, reais
from app.nucleo.comum import require


class Elegibilidade:
    def _evaluate_anticipation(self,prof,ir_data):
        today=datetime.now(timezone.utc).date()
        vinculo=prof.get('tipo_vinculo') if prof else None
        banco_sal=prof.get('banco_recebimento_salario') if prof else None
        dec_ok=False;avos=0;dec_teto='0.00';dec_motivo=None
        if not prof or vinculo not in ('CLT_PRIVADO','CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS'):
            dec_motivo='Vínculo sem direito a 13º salário'
        elif banco_sal!='BANESTES':
            dec_motivo='Salário recebido em outro banco'
        else:
            admissao_raw=prof.get('data_admissao')
            try:admissao=date.fromisoformat(admissao_raw) if admissao_raw else None
            except ValueError:admissao=None
            if not admissao or (today-admissao).days<90:
                dec_motivo='Requer mínimo de 90 dias de admissão'
            else:
                avos=12 if admissao.year<today.year else max(0,12-admissao.month+(1 if admissao.day<=15 else 0))
                if avos<=0:dec_motivo='Sem avos de 13º no ano corrente'
                else:
                    dec_ok=True
                    dec_teto=reais(int((Decimal(cents(prof['salario_mensal']))*Decimal(avos)/Decimal(12)*Decimal('0.70')).quantize(Decimal('1'))))
        decimo={'elegivel':dec_ok,'avos_13':avos,'teto_estimado':dec_teto,'motivo_indisponibilidade':dec_motivo}
        rest=(ir_data or {}).get('restituicao')
        ir_ok=False;ir_teto='0.00';ir_motivo=None
        if not (ir_data or {}).get('possui_restituicao') or not rest or cents(rest.get('valor_restituicao','0.00'))<=0:
            ir_motivo='Sem restituição de IR a receber'
        elif rest.get('status_lote')!='A_RECEBER':
            ir_motivo='Restituição já paga ou em malha fina'
        elif rest.get('banco_destino_restituicao')!='BANESTES':
            ir_motivo=f"Restituição direcionada para {rest.get('banco_destino_restituicao')}"
        else:
            ir_ok=True
            ir_teto=reais(int((Decimal(cents(rest['valor_restituicao']))*Decimal('0.70')).quantize(Decimal('1'))))
        ir={'elegivel':ir_ok,'teto_estimado':ir_teto,'motivo_indisponibilidade':ir_motivo}
        if dec_ok and ir_ok:resumo='13º Salário e Restituição IR disponíveis'
        elif dec_ok:resumo=f'13º Salário disponível · IR: {ir_motivo}'
        elif ir_ok:resumo=f'Restituição IR disponível · 13º: {dec_motivo}'
        else:resumo=None
        return {'decimo_terceiro':decimo,'restituicao_ir':ir,'resumo':resumo}

    def catalog_loan_modalities(self):
        with self.db.connect() as db:
            rows=many(db,'SELECT id_modalidade,codigo,nome,descricao,ordem_exibicao FROM modalidades_emprestimo WHERE ativa=1 ORDER BY ordem_exibicao,id_modalidade')
        return {'itens':rows}

    def get_modality(self,codigo):
        with self.db.connect() as db:
            row=one(db,'SELECT id_modalidade,codigo,nome,descricao,ordem_exibicao FROM modalidades_emprestimo WHERE codigo=? AND ativa=1',(codigo,))
        require(row,404,'MODALIDADE_AUSENTE','Modalidade de empréstimo não encontrada.')
        return row

    def loan_modality_eligibility(self,codigo,prof=None,fgts_data=None,ir_data=None):
        row=self.get_modality(codigo)
        vinculo=prof.get('tipo_vinculo') if prof else None
        elegivel=True;diferenciada=False;motivo=None;detalhes=None;dados_externos=None
        if codigo=='CONSIGNADO':
            elegivel=vinculo in ('CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS')
            diferenciada=vinculo=='CLT_PUBLICO'
            if not elegivel:motivo='Requer vínculo elegível ao consignado'
        elif codigo=='EMPRESTIMO_CLT':
            elegivel=vinculo in ('CLT_PRIVADO','CLT_PUBLICO')
            diferenciada=vinculo=='CLT_PUBLICO'
            if not elegivel:motivo='Disponível apenas para vínculo CLT'
        elif codigo=='ANTECIPACAO_CREDITO':
            antecipacao=self._evaluate_anticipation(prof,ir_data)
            elegivel=antecipacao['decimo_terceiro']['elegivel'] or antecipacao['restituicao_ir']['elegivel']
            detalhes=antecipacao
            dados_externos={'restituicao_ir':ir_data}
            if not elegivel:motivo=f"13º: {antecipacao['decimo_terceiro']['motivo_indisponibilidade']} · IR: {antecipacao['restituicao_ir']['motivo_indisponibilidade']}"
        elif codigo=='SAQUE_FGTS':
            fgts_obj=(fgts_data or {}).get('fgts')
            has_fgts=bool((fgts_data or {}).get('possui_fgts') and fgts_obj and fgts_obj.get('saque_aniversario_ativo') and cents(fgts_obj.get('saldo_disponivel','0.00'))>0)
            elegivel=has_fgts
            dados_externos={'fgts':fgts_data}
            if not elegivel:motivo='Sem saldo FGTS elegível'
        result={
            'id_modalidade':row['id_modalidade'],'codigo':codigo,'nome':row['nome'],'descricao':row['descricao'],
            'elegivel':elegivel,'condicao_diferenciada':diferenciada,'motivo_indisponibilidade':motivo,
        }
        if detalhes is not None:result['detalhes']=detalhes
        if dados_externos is not None:result['dados_externos']=dados_externos
        return result
