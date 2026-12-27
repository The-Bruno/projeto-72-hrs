"""Composição didática: cada bloco explicita HTTP, regra ou persistência."""
from app.modules.documentacao.catalogo import AVISO, VERSAO
from app.shared.errors import require
from app.shared.finance import stamp


def inventario(schema):
    return {method.upper()+' '+path:dict(metodo=method.upper(),endpoint=path,
        operacao=value.get('operationId'),versao=schema['info']['version'])
        for path,methods in schema['paths'].items() for method,value in methods.items()
        if method in ('get','post','put','patch','delete')}


class Jornada:
    def __init__(self):
        self.nos=[];self.arestas=[];self.ultimo=None

    def no(self,tipo,titulo,texto,responsavel,metodo=None,endpoint=None,status=None,condicao='continua',condicional=False):
        item=dict(id=f'N{len(self.nos)+1:02}',tipo=tipo,titulo=titulo,texto=texto,responsavel=responsavel,
                  metodo=metodo,endpoint=endpoint,http_esperado=status,condicional=condicional)
        self.nos.append(item)
        if self.ultimo:self.arestas.append(dict(origem=self.ultimo,destino=item['id'],condicao=condicao))
        self.ultimo=item['id'];return item['id']

    def api(self,method,path,title,owner,status=200,text='Resposta esperada; não é uma chamada executada pela exportação.',**kw):
        return self.no('HTTP',title,text,owner,method,path,status,**kw)

    def ramo(self,origin,titulo,texto,condicao):
        last=self.ultimo;self.ultimo=origin
        self.no('RESULTADO',titulo,texto,'Resultado condicional',condicao=condicao,condicional=True)
        self.ultimo=last

    def fontes(self,cache=False,falha=False,raiz=False):
        self.api('GET','/api/v1/capacidades/painel-dividas/{conta_id}','Consolidar dívidas','App -> Painel' if raiz else 'Empréstimos / Ofertas / Pix -> Painel',503 if falha else 200,text='Consumidor identifica o uso da capacidade; cache válido evita novas fontes.')
        self.api('POST','/api/v1/consentimentos/avaliar','Autorizar as fontes','Painel -> Consentimentos')
        self.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Contexto e revisão','Painel -> Operações')
        self.api('GET','/api/v1/motor/regras','Política vigente','Painel -> Motor')
        checkpoint=self.ultimo
        if cache:
            self.no('PROCESSAMENTO','Gold da mesma revisão','Reutilizar painel completo e vigente. Nenhuma nova chamada a OF/SCR nesta passagem.','Painel de Dívidas')
            return
        self.api('GET','/api/v1/operacoes/contas/{conta_id}/contratos','Contratos Banestes','Painel -> Operações',condicao='sem cache válido',text='Instituição BANESTES; Operações lê somente suas tabelas.')
        self.api('GET','/api/v1/cartoes/{conta_id}/exposicoes','Exposições de cartão','Painel -> Cartões',text='Operações confirmadas integram CORE_BANESTES; limite e reservas não são dívidas.')
        self.api('GET','/external/fontes/v1/contas/{conta_id}/historico','Histórico fictício','Painel -> Fontes',text='Fonte CORE_BANESTES; snapshots pertencem a Fontes Externas.')
        for source,path in [('Open Finance','/external/open-finance/v1/contas/{conta_id}/contratos'),('SCR','/external/scr/v1/clientes/{conta_id}/operacoes')]:
            self.api('GET',path,source+' simulado','Painel -> Fontes Externas',503 if falha and source=='SCR' else 200)
            self.api('POST','/api/v1/consentimentos/avaliar','Conferir autorização','Fontes -> Consentimentos')
            if falha and source=='SCR':return
            self.api('GET','/api/v1/operacoes/contas/{conta_id}/contratos','Projeção Sicoob','Fontes -> Operações',text='Instituição SICOOB; o proprietário fornece contratos e parcelas.')
        self.no('PROCESSAMENTO','Bronze -> Silver -> Gold','Ingerir as três fontes; normalizar/deduplicar por instituição:contrato; publicar métricas completas. Dado parcial não autoriza crédito.','Painel de Dívidas')
        # Cache é um desvio explícito, não uma ingestão fictícia adicional.
        self.arestas.append(dict(origem=checkpoint,destino=self.ultimo,condicao='cache válido: reutilizar Gold, sem ingerir fontes'))

    def avaliar(self,evaluation):
        self.api('POST','/api/v1/motor/avaliacoes','Avaliar crédito','Empréstimos / Ofertas / Pix -> Motor',text='Contexto, painel e autorização com comprovantes operacionais; calcular sem conceder.')
        for node in evaluation['motor_decisao']['trilha_arvore']:
            if node['status']=='NAO_AVALIADO':continue
            def exibir(value):
                if value is None:return 'não se aplica'
                return f'{value:.2f}' if isinstance(value,(int,float)) else str(value)
            self.no('DECISAO',node['nome']+' / '+node['status'],node['motivo']+
                    f" Entrada: {exibir(node.get('entrada'))}; limite: {exibir(node.get('limite'))}.",'Motor de Crédito')
        prospect=evaluation['motor_decisao']['prospectiva']
        if prospect['aplicavel']:
            self.no('PROCESSAMENTO','Antes -> Depois',
                f"Parcelas R$ {prospect['antes']['parcela_mensal_consolidada_brl']:.2f} -> R$ {prospect['depois']['parcela_mensal_consolidada_brl']:.2f}. "
                f"Comprometimento {prospect['antes']['indice_comprometimento_renda_pct']:.2f}% -> {prospect['depois']['indice_comprometimento_renda_pct']:.2f}%. "
                f"Parcela máxima segura R$ {prospect['parcela_maxima_segura']:.2f}.",'Motor de Crédito')

    def financeiro(self,pix=False,financed=False):
        if financed:self.api('POST','/api/v1/motor/capacidade/reservas','Reservar capacidade','Pix / Empréstimos -> Motor',text='Reserva atômica da parcela; somar somente compromissos ainda não representados no Gold.')
        self.api('POST','/api/v1/operacoes/pix/efetivar' if pix else '/api/v1/operacoes/emprestimos/efetivar',
            'Comando financeiro','Pix -> Operações' if pix else 'Empréstimos -> Operações',201,
            'Revalidar sob exclusão da raiz. A unidade de trabalho começa aqui; nenhum débito parcial pode escapar.')
        transaction=self.no('PERSISTENCIA','Commit financeiro único',
            'Saldo, contrato/parcelas quando aplicáveis, consumo da simulação/consulta, evidência raiz e recibo idempotente na mesma transação SQLite.','Operações + infraestrutura')
        self.ramo(transaction,'Falha antes do commit / rollback','Reverter todos os efeitos financeiros. HTTP esperado 503; nenhum saldo ou contrato parcial.','falha de persistência')
        self.ramo(transaction,'Resposta perdida após commit','Recuperar o recibo confirmado; em dúvida, repetir a mesma Idempotency-Key. Não criar uma segunda operação.','falha de entrega')
        if financed:self.api('POST','/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/efetivar','Vincular capacidade ao contrato','Pix / Empréstimos -> Motor',text='Comprovante financeiro; não somar a mesma dívida novamente quando observada no Gold.')

    def cotar_cartao(self,cache=False):
        self.api('POST','/api/v1/cartoes/pix/simular','Simular cartão próprio','Pix -> Cartões')
        self.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Consulta e valor confirmados','Cartões -> Pix')
        self.avaliar_cartao(cache)

    def avaliar_cartao(self,cache=True):
        self.api('POST','/api/v1/consentimentos/avaliar','Opt-in Pix do cartão','Cartões -> Consentimentos',text='Finalidade CARTAO_PIX, sem exigir a modalidade Crédito pessoal.')
        self.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Renda e revisão atuais','Cartões -> Operações')
        self.fontes(cache=cache)
        self.api('GET','/api/v1/cartoes/{conta_id}/contexto','Limite e política','Cartões -> Cartões')
        self.api('POST','/api/v1/motor/avaliacoes/cartao-pix','Risco específico do cartão','Cartões -> Motor',text='Parcelas atuais + reservas não observadas + nova parcela. Limite compromete o total financiado.')

    def ramo_cartao(self):
        self.ultimo=None
        self.no('ATOR','Alternativa: cartão no Pix','Escolha separada do empréstimo anterior. Resultado depende da cotação e da capacidade; não é uma aprovação estática.','App / conta fictícia')
        self.api('POST','/api/v1/cartoes/pix/simular','Escolher 1…12 parcelas','App -> Cartões',text='1x sem juros; parcelado usa política versionada. Cronograma exato em centavos; simulação não paga.')
        self.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Conferir o Pix confirmado','Cartões -> Pix')
        self.avaliar_cartao(True)
        self.no('DECISAO','Cotação aprovada ou negada','HTTP 200 pode conter aprovada=false. Sem aprovação não reservar limite nem pagar. Com aprovação, conferir custos e aceite.','Cartões / Motor')
        self.api('POST','/api/v1/pix/confirmar','Confirmar no cartão','App -> Pix',201,text='forma CARTAO e simulacao_cartao_id próprios; Idempotency-Key. Ramo de sucesso descrito a seguir.')
        self.api('GET','/api/v1/operacoes/pix/consultas/{consulta_id}/resultado','Excluir pagamento anterior','Pix -> Operações')
        self.api('GET','/api/v1/cartoes/pix/simulacoes/{simulacao_cartao_id}/contexto','Revalidar cotação','Pix -> Cartões')
        self.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Consulta ainda vigente','Cartões -> Pix')
        self.avaliar_cartao(True)
        self.api('POST','/api/v1/motor/capacidade/reservas','Reservar parcela','Pix -> Motor')
        self.api('POST','/api/v1/cartoes/pix/reservas','Reservar limite','Pix -> Cartões',text='Total financiado com juros; reserva não é dívida liquidamente confirmada.')
        self.no('PERSISTENCIA','Saga durável no SQLite','Guardar consulta, simulação e reservas. Nenhuma transação SQLite permanece aberta durante HTTP.','Pix')
        self.api('GET','/api/v1/operacoes/pix/consultas/{consulta_id}/resultado','Conferir resultado','Pix -> Operações')
        self.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Comprovar destinatário','Pix -> Pix')
        self.api('GET','/api/v1/cartoes/pix/reservas/{reserva_id}','Comprovar limite reservado','Pix -> Cartões')
        self.api('POST','/api/v1/operacoes/pix/efetivar','Efetivar somente o Pix','Pix -> Operações',201,text='Um Pix por consulta. Não debitar saldo e não criar contrato de empréstimo.')
        self.api('GET','/api/v1/operacoes/pix/consultas/{consulta_id}/resultado','Comprovar pagamento','Pix -> Operações')
        self.api('POST','/api/v1/cartoes/pix/reservas/{reserva_id}/confirmar','Criar operação e parcelas','Pix -> Cartões',text='Converter reserva em limite usado uma vez; parcelas por fatura futura.')
        self.api('POST','/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/efetivar','Vincular dívida canônica','Pix -> Motor',text='Identidade CARTAO_PIX; Gold observa por HTTP e evita dupla contagem.')
        self.no('RESULTADO','201 / Pix no cartão concluído','Mesmo comprovante financeiro em replay. Parcelas do cartão, sem contrato de empréstimo.','Pix')
        self.api('GET','/api/v1/cartoes/operacoes-pix/{operacao_cartao_id}/parcelas','Consultar faturas futuras','App -> Cartões')
        self.api('POST','/api/v1/pix/{consulta_id}/reconciliar','Alternativa: verificar conclusão','App -> Pix',202,text='Somente se houve incerteza: manter reservas, consultar resultado, concluir sem enviar dinheiro de novo. Depois de confirmado responde 201.',condicional=True)
        self.api('GET','/api/v1/operacoes/pix/consultas/{consulta_id}/resultado','Resultado autoritativo','Pix -> Operações',condicional=True)
        self.no('DECISAO','Pagamento comprovado ou ausência definitiva','Se pago: confirmar cartão/capacidade uma vez. Se ausência definitiva: cancelar reservas. Enquanto incerto, 202 e nenhuma liberação por relógio.','Pix',condicional=True)
        self.api('POST','/api/v1/cartoes/pix/reservas/{reserva_id}/cancelar','Compensar limite sem pagamento','Pix -> Cartões',text='Só no ramo de ausência definitiva, nunca cancelar dívida efetivada.',condicional=True)
        self.api('POST','/api/v1/motor/capacidade/reservas/{reserva_capacidade_id}/cancelar','Compensar capacidade','Pix -> Motor',condicional=True)
        self.auditoria()

    def auditoria(self, aplicavel=True):
        if not aplicavel:
            self.no('PROCESSAMENTO','Sem nova evidência regulatória',
                'Acesso, leitura ou Pix com saldo não criam prova de cinco anos. Dados operacionais, recibos e histórico anterior continuam preservados. Gerar este diagrama não executa a jornada.','Infraestrutura / proprietário da operação')
            return
        self.no('PERSISTENCIA','Evidências por procedimento',
            'Preservar somente a prova do procedimento aplicável, com fundamento e prazo mínimo. Avaliações e escolhas efetivas diferem de acessos, leituras e reservas técnicas; saltos HTTP não duplicam a mesma prova. Gerar este diagrama não cria evidência.','Infraestrutura de auditoria')


def compor(item,product,evaluation,contracts):
    j=Jornada();sid=item['id']
    j.no('ATOR',item['perfil'],item['objetivo'],'Apresentador / aplicativo fictício')
    if sid=='SC-01':
        j.no('PROCESSAMENTO','Abertura técnica','Bootstrap consulta estado, contas e regras; sem login, sem auditoria regulatória e sem cards de interação.','Frontend')
        j.api('POST','/api/v1/sessao/entrar','Entrar na conta','App -> Entrada')
        j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Consultar contexto','Entrada -> Operações')
        j.api('GET','/api/v1/consentimentos/ofertas/{conta_id}','Preferências existentes','Entrada -> Consentimentos')
        j.auditoria(False)
    elif sid in ('SC-07','SC-11','SC-12'):
        if sid=='SC-07':
            j.api('POST','/api/v1/ofertas/disparar','Oferta ativa','Apresentador -> Ofertas',403)
            j.api('POST','/api/v1/consentimentos/avaliar','Modalidade sem opt-in','Ofertas -> Consentimentos',text='HTTP 200 / autorização=false. Ofertas converte recusa de negócio em HTTP 403.')
            j.no('RESULTADO','Cadeia interrompida','Sem contexto financeiro, fontes, Motor ou notificação. Opt-in ausente é suficiente para parar.','Ofertas')
        elif sid=='SC-11':
            j.api('GET','/api/v1/pix/{consulta_id}/formas-pagamento','Consultar formas','App -> Pix')
            j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Consultar saldo','Pix -> Operações')
            j.api('POST','/api/v1/consentimentos/avaliar','Opt-in Pix e carência','Pix -> Consentimentos',text='Sem opt-in específico ou carência ativa: não listar crédito. DEMONSTRAÇÃO abrevia 24h para 0h.')
            j.api('POST','/api/v1/consentimentos/avaliar','Opt-in do empréstimo no Pix','Pix -> Consentimentos',text='Cartão e empréstimo têm causas separadas. Saldo permanece.')
            origin=j.no('RESULTADO','Somente saldo','Preservar a forma SALDO, independentemente da recusa de crédito.','Pix')
            j.ultimo=origin
            j.api('POST','/api/v1/emprestimos/simular','Tentativa direta de crédito','App -> Empréstimos',403,condicao='se tentar crédito sem autorização',condicional=True)
            j.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Consulta confirmada','Empréstimos -> Pix',text='A tentativa usa canal PIX e uma consulta vigente com valor correspondente.',condicional=True)
            j.api('POST','/api/v1/consentimentos/avaliar','Verificação obrigatória','Empréstimos -> Consentimentos',text='Recusa interrompe a cadeia antes de conceder crédito.',condicional=True)
        else:
            j.api('GET','/api/v1/capacidades/painel-dividas/{conta_id}','Solicitar painel','App -> Painel',403,text='Ramo A: autorização de fontes ausente.')
            j.api('POST','/api/v1/consentimentos/avaliar','Validar consentimento','Painel -> Consentimentos',text='HTTP 200 / autorização=false. Parar sem consultar fornecedores.')
            denied=j.no('RESULTADO','403 / sem autorização','Não chamar OF/SCR. Não publicar Gold completo nem conceder crédito.','Painel')
            j.ultimo=None
            j.no('ATOR','Ramo B / fontes autorizadas','Cenário alternativo: autorização vigente; SCR indisponível.','App',condicional=True)
            j.fontes(falha=True,raiz=True)
            j.no('RESULTADO','503 / dados incompletos','Não tratar Gold parcial como completo. Sem concessão. Tentar novamente após recuperação da fonte.','Painel',condicional=True)
        j.auditoria(sid!='SC-12')
    elif sid=='SC-09':
        j.api('POST','/api/v1/pix/destinatarios/consultar','Identificar recebedor','App -> Pix',text='CNPJ sintético do catálogo compartilhado; valor fictício R$ 50,00.')
        j.api('POST','/api/v1/pix/destinatarios/confirmar','Confirmar destinatário','App -> Pix',text='Consulta vinculada à conta, valor, destinatário e expiração.')
        j.api('GET','/api/v1/pix/{consulta_id}/formas-pagamento','Exibir saldo','App -> Pix')
        j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Consultar saldo','Pix -> Operações')
        j.api('POST','/api/v1/consentimentos/avaliar','Crédito não autorizado','Pix -> Consentimentos',text='Premissa sem opt-in Pix; apenas SALDO. Não consultar fontes nem avaliar crédito.')
        j.api('POST','/api/v1/consentimentos/avaliar','Empréstimo não autorizado','Pix -> Consentimentos')
        j.api('POST','/api/v1/pix/confirmar','Pagar com SALDO','App -> Pix',201,text='Idempotency-Key obrigatória; sem avaliação de crédito.')
        j.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Conferir consulta','Pix -> Pix')
        j.financeiro(True)
        j.ramo(j.ultimo,'Saldo insuficiente / HTTP 422','Nenhum débito, crédito ou parcela. Mesma consulta não pode ser consumida duas vezes.','saldo insuficiente')
        j.auditoria(False)
    else:
        if sid=='SC-06':
            j.api('POST','/external/banco-externo/v1/emprestimos/contratar','Crédito externo fictício','App Sicoob -> Fontes Externas',201,text='Premissa: R$ 24.000 / 12 meses a 0%, somente no simulador.')
            j.api('POST','/api/v1/operacoes/emprestimos/efetivar','Confirmar origem SICOOB','Fontes -> Operações',201,text='Comando SICOOB exclusivo do chamador autorizado; commit e revisão atômicos.')
            j.no('PERSISTENCIA','Nova revisão','Sicoob fornece parcelas R$ 2.000; com R$ 600 existentes, total R$ 2.600. OF e SCR apontam o mesmo contrato, sem duplicação.','Operações / Fontes')
        if sid=='SC-10':
            j.api('POST','/api/v1/pix/destinatarios/consultar','Consultar chave fictícia','App -> Pix')
            j.api('POST','/api/v1/pix/destinatarios/confirmar','Confirmar recebedor','App -> Pix')
            j.api('GET','/api/v1/pix/{consulta_id}/formas-pagamento','Formas de pagamento','App -> Pix',text='Consentimentos confirma opt-in específico, carência e autorização de fontes; saldo permanece.')
            j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Consultar saldo','Pix -> Operações')
            j.api('POST','/api/v1/consentimentos/avaliar','Verificar opt-in Pix','Pix -> Consentimentos')
            j.api('GET','/api/v1/cartoes/{conta_id}/contexto','Limite do cartão','Pix -> Cartões')
            j.cotar_cartao(False)
            j.api('POST','/api/v1/consentimentos/avaliar','Opt-in do empréstimo','Pix -> Consentimentos')
            j.api('GET','/api/v1/motor/regras','Mínimo e prazo do empréstimo','Pix -> Motor')
            j.api('POST','/api/v1/consentimentos/avaliar','Autorizar avaliação','Pix -> Consentimentos')
            j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Contexto financeiro','Pix -> Operações')
            j.fontes(cache=True)
            j.api('POST','/api/v1/motor/avaliacoes','Elegibilidade com valor do Pix','Pix -> Motor',text='Valor confirmado, mínimo e prazo vigente; não oferecer empréstimo abaixo do mínimo do produto.')
        offer=sid=='SC-08'
        j.api('POST','/api/v1/ofertas/disparar' if offer else '/api/v1/emprestimos/simular',
              'Oferta ativa autorizada' if offer else 'Solicitar simulação','App -> Ofertas' if offer else 'App -> Empréstimos',
              text='Resposta HTTP esperada 200; consultar também a decisão financeira.' if not offer else 'Opt-in da modalidade é pré-condição, não aprovação de crédito.')
        if sid=='SC-10':
            j.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Conferir valor do Pix','Empréstimos -> Pix',text='A cotação deve corresponder ao valor e à consulta confirmada.')
        j.api('POST','/api/v1/consentimentos/avaliar','Governança / autorização','Ofertas / Empréstimos -> Consentimentos',
            text='Solicitação voluntária não exige opt-in de publicidade; fontes exigem autorização. No Pix, exigir opt-in específico/carência.')
        j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Obter conta autoritativa','Empréstimos / Ofertas -> Operações')
        j.fontes(cache=sid=='SC-10');j.avaliar(evaluation)
        if offer:
            point=j.no('RESULTADO','Oferta elegível / HTTP 200','Opt-in, risco e fit compatíveis: registrar oferta e notificação. Oferta sem valor não é limite pré-aprovado.','Ofertas')
            j.ramo(point,'Oferta recusada / HTTP 403','Se risco ALTA ou fit incompatível: interromper, sem notificação proibida.','risco ou fit incompatível')
        else:
            j.api('POST','/api/v1/operacoes/simulacoes/registrar','Registrar resultado','Empréstimos -> Operações',text='Cotação comprovada; se pro-forma não foi executada, não criar simulação financeira concedível.')
            j.no('RESULTADO','HTTP esperado 200 / '+evaluation['resultado'],
                 'Transporte concluído não significa crédito aprovado. '+('Não conceder; a cadeia financeira termina aqui.' if not evaluation['aprovada'] else 'Simulação aprovada ainda não efetiva um empréstimo.'),'Empréstimos')
            if evaluation['aprovada']:
                if sid=='SC-04':
                    point=j.ultimo;j.ramo(point,'Sem ciência / HTTP 422','MEDIO_FIT exige ciência explícita do alerta de custo. Não criar contrato.','sem ciência do alerta')
                if sid=='SC-13':
                    point=j.ultimo;j.ramo(point,'Modalidade incompatível / 200 NEGADO','Comparar CREDITO_PESSOAL com CONSIGNADO/SAQUE_FGTS. A permissão moderada vem da política vigente; a pro-forma continua obrigatória.','trocar modalidade')
                j.api('POST','/api/v1/pix/confirmar' if sid=='SC-10' else '/api/v1/emprestimos/contratar',
                      'Confirmar condições','App -> Pix' if sid=='SC-10' else 'App -> Empréstimos',201,
                      text='Mesma consulta/valor no Pix; aceite e eventual ciência; Idempotency-Key obrigatória.')
                if sid=='SC-10':
                    j.api('POST','/api/v1/consentimentos/avaliar','Autorizar crédito no Pix','Pix -> Consentimentos')
                    j.api('GET','/api/v1/pix/consultas/{consulta_id}/contexto','Conferir consulta','Pix -> Pix')
                j.api('GET','/api/v1/operacoes/simulacoes/{simulacao_id}/contexto','Conferir proposta','Pix / Empréstimos -> Operações')
                j.api('POST','/api/v1/consentimentos/avaliar','Revalidar autorização','Pix / Empréstimos -> Consentimentos')
                j.api('GET','/api/v1/operacoes/contas/{conta_id}/contexto','Revalidar revisão','Pix / Empréstimos -> Operações')
                j.fontes(cache=True);j.avaliar(evaluation)
                j.financeiro(sid=='SC-10',financed=True)
                j.api('GET','/api/v1/emprestimos/contratos/{contrato_id}/parcelas','Consultar parcelas','App -> Empréstimos')
                j.api('GET','/api/v1/operacoes/contratos/{contrato_id}/parcelas','Parcelas autoritativas','Empréstimos -> Operações')
            elif sid=='SC-06':
                j.ramo(j.ultimo,'Proposta anterior / HTTP 422','Efetivar uma proposta antiga reavalia a dívida externa atual e nega; nenhuma concessão adicional.','tentar efetivar proposta anterior')
        j.auditoria()
    if sid=='SC-10':j.ramo_cartao()
    # Cada referência HTTP é conferida contra o inventário obtido pela própria API.
    references=[]
    for node in j.nos:
        if node['tipo']!='HTTP':continue
        key=node['metodo']+' '+node['endpoint']
        require(key in contracts,409,'CATALOGO_DESATUALIZADO','O catálogo não corresponde aos contratos atuais.')
        if contracts[key] not in references:references.append(contracts[key])
    return dict(id=sid,titulo=item['titulo'],objetivo=item['objetivo'],perfil=item['perfil'],modalidade=product,
        aviso=AVISO,premissas=evaluation['premissas'],avaliacao=evaluation,
        versoes=dict(catalogo=VERSAO,aplicacao='1.0.0',contratos='1.0.0',**evaluation['versoes']),
        gerado_em_utc=stamp(),nos=j.nos,arestas=j.arestas,paginas=[],contratos=references,
        referencias=['CHG-13 / CA-51…53','RF-48 / Fluxo real apenas HTTP','RF-51…53 / documentação gráfica',
                     'Política demonstrativa; evidências das áreas pendentes'])
