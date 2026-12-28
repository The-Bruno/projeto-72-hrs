"""Doze clientes de teste com a resposta certa de cada um (gabarito). Data de referência: 01/07/2027.

Ligue com BANESTES_CENARIOS=1. O gabarito alimenta as respostas de exemplo e os testes em tests/aceite/.
Os valores PROVISORIO de parametros_regras entram nas contas: se um deles mudar, revise os clientes 08 a 10.
"""
import json
from datetime import timedelta
from app.nucleo import relogio
from app.nucleo.calculos import parcela_price, taxa_mensal
from app.nucleo.comum import authorization_hash, five_years_later, hours_later
from app.nucleo.dividas import registrar_posicoes_core

PIX_E2E = '00000000-0000-4000-8000-000000000112'
SIMULACAO_PIX = '00000000-0000-4000-8000-000000001112'


def _oferta(tipo='CREDITO_PESSOAL', valor='2000.00', parcelas=12, canal='APP', origem=None, novo=None, taxa=None):
    return {'tipo_oferta': tipo, 'iniciativa': 'BANCO', 'canal': canal, 'valor': valor, 'quantidade_parcelas': parcelas,
            'taxa_juros_mensal': taxa or '0.0390', 'id_contrato_origem': origem, 'valor_dinheiro_novo': valor if novo is None else novo}


def _caso(numero, titulo, oferta, vulneravel, criterio, decisao, motivo, artigo, explicacao):
    return {'id_cliente': 100 + numero, 'nome': f'Teste {numero:02} · {titulo}', 'oferta': oferta, 'vulneravel': vulneravel,
            'criterio': criterio, 'decisao': decisao, 'motivo': motivo, 'artigo': artigo, 'explicacao': explicacao}


CENARIOS = [
    _caso(1, 'Sem escolha', _oferta(), False, None, 'PERMITIR', 'SEM_IMPEDIMENTO', 'Res. BCB 602, art. 4º',
          'Empresário individual que nunca escolheu preferências. Cliente comum sem recusa pode receber a oferta.'),
    _caso(2, 'Recusou a oferta', _oferta(), False, None, 'SUPRIMIR', 'CLIENTE_NAO_AUTORIZOU', 'Res. BCB 602, art. 4º',
          'Recusou Crédito Pessoal nas preferências.'),
    _caso(3, 'Fora do perfil', _oferta('EMPRESTIMO_CLT', taxa='0.0195'), False, None, 'SUPRIMIR', 'FORA_DO_PERFIL', 'Res. BCB 602, art. 8º, I',
          'Autônomo recebendo oferta de Empréstimo CLT.'),
    _caso(4, 'Atraso de 89 dias', _oferta(), False, None, 'ALERTAR', 'DIVIDA_VENCIDA', 'Res. BCB 601, art. 7º, III',
          'Ainda não é vulnerável, mas tem dívida vencida em outro banco. Vira vulnerável ao avançar 1 dia.'),
    _caso(5, 'Atraso de 90 dias', _oferta(), True, 'ATRASO_PERSISTENTE', 'SUPRIMIR', 'VULNERAVEL_SEM_AUTORIZACAO', 'Res. BCB 602, art. 5º, § 1º, I',
          'Atraso de 90 dias em outro banco, visto pelo SCR, e nenhuma autorização específica.'),
    _caso(6, 'Rotativo em 2 faturas', _oferta(), False, None, 'PERMITIR', 'SEM_IMPEDIMENTO', 'Res. BCB 602, art. 6º, parágrafo único, I',
          'Duas faturas no rotativo em seis meses ficam abaixo do limite de três.'),
    _caso(7, 'Renegociação autorizada', _oferta('RENEGOCIACAO', '1100.00', 12, origem=1107, novo='0.00', taxa='0.0200'), True, 'ROTATIVO_PERSISTENTE',
          'PERMITIR', 'RENEGOCIACAO_VANTAJOSA', 'Res. BCB 602, art. 5º, § 1º, II',
          'Vulnerável por três faturas, com autorização válida para renegociar, taxa menor e sem dinheiro novo.'),
    _caso(8, 'Renda insuficiente', _oferta(), True, 'MINIMO_EXISTENCIAL', 'SUPRIMIR', 'DINHEIRO_NOVO_PARA_VULNERAVEL', 'Res. BCB 602, art. 5º, § 1º, II',
          'Autorizou Crédito Pessoal, mas vulnerável não pode receber oferta com dinheiro novo.'),
    _caso(9, 'Renda em 39%', _oferta(), False, None, 'PERMITIR', 'SEM_IMPEDIMENTO', 'Res. BCB 601, art. 7º, IV',
          'Com a nova parcela, o comprometimento chega a 39%: sem alerta.'),
    _caso(10, 'Renda em 40%', _oferta(), False, None, 'ALERTAR', 'COMPROMETIMENTO_40_PCT', 'Res. BCB 601, art. 7º, IV',
          'Com a nova parcela, o comprometimento chega a 40%: alerta, sem bloqueio.'),
    _caso(11, 'Pix há 23 horas', _oferta('CREDITO_NO_PIX', '100.00', 1, 'PIX'), False, None, 'SUPRIMIR', 'CARENCIA_24H', 'Res. BCB 603, art. 15-F',
          'Autorizou crédito no Pix há 23 horas; falta 1 hora para valer.'),
    _caso(12, 'Pix há 25 horas', _oferta('CREDITO_NO_PIX', '100.00', 1, 'PIX'), False, None, 'PERMITIR', 'SEM_IMPEDIMENTO', 'Res. BCB 603, art. 15-F',
          'Já pode usar. Tem um Pix de R$ 600,00 no crédito: devolver R$ 500,00 deve deixar a dívida em R$ 100,00.'),
]
POR_CLIENTE = {c['id_cliente']: c for c in CENARIOS}

# id: (nascimento, escolaridade, vínculo, renda, despesas essenciais)
_PERFIS = {
    101: ('1990-05-10', 'SUPERIOR', 'EMPRESARIO_INDIVIDUAL', 800_000, 300_000),
    103: ('1990-05-10', 'SUPERIOR', 'AUTONOMO', 500_000, 200_000),
    108: ('1990-05-10', 'MEDIO', 'CLT_PRIVADO', 200_000, 130_000),
    109: ('1990-05-10', 'SUPERIOR', 'CLT_PRIVADO', 1_000_000, 200_000),
    110: ('1990-05-10', 'SUPERIOR', 'CLT_PRIVADO', 1_000_000, 200_000),
}
_PADRAO = ('1990-05-10', 'SUPERIOR', 'CLT_PRIVADO', 500_000, 200_000)


def _iso(momento):
    return relogio.iso(momento)


def _autorizar_oferta(db, cliente, tipo, acao, quando, valida_ate=None):
    norma = 'BCB_603' if tipo == 'CREDITO_NO_PIX' else 'BCB_602'
    ocorrido = _iso(quando)
    linha = {'evidencia_id': f'00000000-0000-4000-8001-{cliente:012}', 'correlation_id': 'CARGA-DE-TESTE', 'id_cliente': cliente, 'tipo_oferta': tipo,
             'norma_referencia': norma, 'acao': acao, 'carencia_ate': hours_later(ocorrido, 24) if norma == 'BCB_603' else None, 'valida_ate': valida_ate,
             'versao_termo': 'TERMO_TESTE', 'finalidade': 'Carga dos clientes de teste.', 'canal': 'APP_BANESTES', 'metodo_autenticacao': 'CARGA_DE_TESTE',
             'ip_origem': '127.0.0.1', 'user_agent': 'carga', 'ocorrido_em': ocorrido, 'registrado_em': relogio.agora_real(), 'retencao_ate': five_years_later(ocorrido)}
    _inserir(db, 'consentimentos_ofertas', {**linha, 'hash_sha256': authorization_hash(linha)})


def _autorizar_scr(db, cliente):
    ocorrido = _iso(relogio.BASE - timedelta(days=5))
    linha = {'evidencia_id': f'00000000-0000-4000-8002-{cliente:012}', 'correlation_id': 'CARGA-DE-TESTE', 'id_cliente': cliente, 'servico_externo': 'SCR',
             'acao': 'CONCEDIDA', 'versao_termo': 'TERMO_SCR_BACEN_V1', 'finalidade': 'Carga dos clientes de teste.', 'canal': 'APP_BANESTES',
             'metodo_autenticacao': 'CARGA_DE_TESTE', 'ip_origem': '127.0.0.1', 'user_agent': 'carga', 'ocorrido_em': ocorrido,
             'registrado_em': relogio.agora_real(), 'retencao_ate': five_years_later(ocorrido)}
    _inserir(db, 'autorizacoes_servicos_externos', {**linha, 'hash_sha256': authorization_hash(linha)})


def _inserir(db, tabela, linha):
    return db.execute(f"INSERT INTO {tabela}({','.join(linha)}) VALUES({','.join('?' * len(linha))})", tuple(linha.values())).lastrowid


def _emprestimo(db, cliente, parcela, taxa=0, parcelas=12):
    """Contrato antigo, em dia, que vence todo dia 15. Entra como SOLICITADO e vira APROVADO: é anterior à 601, sem simulação."""
    inicio = relogio.BASE - timedelta(days=45)
    _inserir(db, 'emprestimos', {
        'id_emprestimo': 1000 + cliente, 'id_cliente': cliente, 'id_conta_destino': cliente, 'codigo_modalidade': 'CREDITO_PESSOAL',
        'valor_solicitado': parcela * parcelas, 'valor_liberado': parcela * parcelas, 'taxa_juros_mensal': taxa, 'quantidade_parcelas': parcelas,
        'valor_parcela': parcela, 'status_emprestimo': 'SOLICITADO', 'contratado_em': _iso(inicio)})
    for n in range(1, parcelas + 1):
        vencimento = relogio.somar_meses(inicio.date().replace(day=15), n)
        paga = vencimento < relogio.BASE.date()
        _inserir(db, 'parcelas_emprestimo', {
            'id_emprestimo': 1000 + cliente, 'numero_parcela': n, 'data_vencimento': vencimento.isoformat(), 'valor_principal': parcela, 'valor_juros': 0,
            'valor_total': parcela, 'valor_pago': parcela if paga else 0, 'pago_em': vencimento.isoformat() + 'T12:00:00Z' if paga else None,
            'status_parcela': 'PAGA' if paga else 'PENDENTE'})
    db.execute("UPDATE emprestimos SET status_emprestimo='APROVADO' WHERE id_emprestimo=?", (1000 + cliente,))


def _atraso_em_outro_banco(db, cliente, dias, fechamentos):
    desde = relogio.BASE.date() - timedelta(days=dias)
    chave = f'BANCO-TESTE-{cliente}'
    _inserir(db, 'carteira_scr', {
        'id_cliente': cliente, 'chave_contrato_canonica': chave, 'instituicao': 'BANCO_PARCEIRO_DEMO', 'tipo_obrigacao': 'OPERACAO_CREDITO',
        'codigo_modalidade': 'CREDITO_PESSOAL', 'saldo_devedor_nominal': 90_000, 'valor_vincendo': 60_000, 'valor_vencido': 30_000,
        'dias_atraso': dias, 'parcela_mensal': 10_000, 'parcelas_vincendas': 6, 'data_base': fechamentos[-1].isoformat(), 'vencido_desde': desde.isoformat()})
    for dia in fechamentos:
        _inserir(db, 'posicoes_divida', {
            'id_cliente': cliente, 'chave_contrato_canonica': chave, 'fonte': 'SCR_BACEN', 'data_base': dia.isoformat(), 'saldo_devedor_nominal': 90_000,
            'valor_vencido': 30_000 if dia > desde else 0, 'parcela_mensal': 10_000})


def _faturas(db, cartao, situacoes):
    """Seis faturas de janeiro a junho de 2027, na ordem informada."""
    for mes, situacao in enumerate(situacoes, start=1):
        _inserir(db, 'faturas_cartao', {
            'id_cartao': cartao, 'competencia': f'2027-{mes:02}', 'data_vencimento': f'2027-{mes:02}-10', 'valor_total': 50_000,
            'valor_pago': 50_000 if situacao == 'PAGA' else 15_000, 'situacao': situacao})


def _pix_no_credito(db, database, cliente, recebedor):
    """Pix de R$ 600,00 pago no crédito, com simulação e ciência. É o caso da devolução parcial do Squad 5."""
    quando = _iso(relogio.BASE - timedelta(minutes=30))
    resumo = {'codigo_modalidade': 'CREDITO_NO_PIX', 'valor_solicitado': '600.00', 'quantidade_parcelas': 1, 'taxa_juros_mensal': '0.0000', 'valor_parcela': '600.00'}
    prova = {'evidencia_id': SIMULACAO_PIX, 'correlation_id': 'CARGA-DE-TESTE', 'id_cliente': cliente, 'consumidor': 'CARGA_DE_TESTE', 'acao': 'SIMULACAO_CREDITO',
             'resumo_json': json.dumps(resumo, sort_keys=True), 'alertas_json': '[]', 'ocorrido_em': quando, 'registrado_em': relogio.agora_real(), 'retencao_ate': five_years_later(quando)}
    _inserir(db, 'evidencias_painel_dividas', {**prova, 'hash_sha256': authorization_hash(prova)})
    _inserir(db, 'emprestimos', {
        'id_emprestimo': 1000 + cliente, 'id_cliente': cliente, 'id_conta_destino': cliente, 'codigo_modalidade': 'CREDITO_NO_PIX', 'valor_solicitado': 60_000,
        'valor_liberado': 60_000, 'taxa_juros_mensal': 0, 'quantidade_parcelas': 1, 'valor_parcela': 60_000, 'status_emprestimo': 'APROVADO', 'contratado_em': quando,
        'id_simulacao': SIMULACAO_PIX, 'ciencia_em': quando, 'codigo_e2e_pix': PIX_E2E})
    _inserir(db, 'parcelas_emprestimo', {
        'id_emprestimo': 1000 + cliente, 'numero_parcela': 1, 'data_vencimento': '2027-08-10', 'valor_principal': 60_000, 'valor_juros': 0, 'valor_total': 60_000, 'status_parcela': 'PENDENTE'})
    db.execute('UPDATE cartoes_credito SET limite_disponivel=limite_disponivel-60000 WHERE id_cartao=?', (cliente,))
    saldo = db.execute('SELECT saldo_atual FROM contas WHERE id_conta=?', (recebedor,)).fetchone()[0] + 60_000
    database.ledger(db, recebedor, 'PIX_RECEBIDO', 'CREDITO', 60_000, saldo, PIX_E2E, f'teste{cliente}@example.invalid', occurred=quando)
    db.execute('UPDATE contas SET saldo_atual=? WHERE id_conta=?', (saldo, recebedor))


def carregar(database, db):
    from app.database import FECHAMENTOS
    aberta = _iso(relogio.BASE - timedelta(days=150))
    for caso in CENARIOS:
        cid = caso['id_cliente']
        nascimento, escolaridade, vinculo, renda, despesas = _PERFIS.get(cid, _PADRAO)
        _inserir(db, 'clientes', {'id_cliente': cid, 'id_endereco': 1, 'nome_completo': caso['nome'], 'cpf': f'{cid:011}', 'email': f'teste{cid}@example.invalid',
                                  'data_nascimento': nascimento, 'escolaridade': escolaridade, 'status_cadastro': 'ATIVO', 'criado_em': aberta})
        _inserir(db, 'dados_profissionais', {'id_cliente': cid, 'tipo_vinculo': vinculo, 'empresa_orgao': 'Empresa Fictícia', 'cargo_ocupacao': 'Cargo fictício',
                                             'salario_mensal': renda, 'despesas_essenciais': despesas, 'data_admissao': '2020-01-10', 'atualizado_em': aberta})
        _inserir(db, 'contas', {'id_conta': cid, 'id_cliente': cid, 'id_agencia': 1, 'id_tipo_conta': 1, 'numero_conta': f'90{cid:04}-0', 'saldo_atual': 50_000, 'status_conta': 'ATIVA', 'aberta_em': aberta})
        database.ledger(db, cid, 'DEPOSITO', 'CREDITO', 50_000, 50_000, occurred=aberta)
        _inserir(db, 'chaves_pix', {'id_conta': cid, 'tipo_chave': 'EMAIL', 'valor_chave': f'teste{cid}@example.invalid', 'criada_em': aberta})
        if cid in (106, 107, 111, 112):
            _inserir(db, 'cartoes_credito', {'id_cartao': cid, 'id_cliente': cid, 'ultimos_digitos': f'{cid:04}', 'bandeira': 'VISA', 'limite_total': 300_000, 'limite_disponivel': 300_000, 'status_cartao': 'ATIVO', 'emitido_em': aberta})
    ontem = relogio.BASE - timedelta(days=1)
    _autorizar_oferta(db, 102, 'CREDITO_PESSOAL', 'RECUSADA', ontem)
    for cid, dias in ((104, 89), (105, 90)):
        _autorizar_scr(db, cid)
        _atraso_em_outro_banco(db, cid, dias, FECHAMENTOS)
    _faturas(db, 106, ['PAGA', 'PAGA', 'ROTATIVO', 'PAGA', 'ROTATIVO', 'PAGA'])
    _faturas(db, 107, ['PAGA', 'ROTATIVO', 'PAGA', 'PARCELADA', 'PAGA', 'ROTATIVO'])
    _emprestimo(db, 107, 10_000, taxa=390)
    autorizada = relogio.BASE - timedelta(days=90)
    _autorizar_oferta(db, 107, 'RENEGOCIACAO', 'AUTORIZADA', autorizada, _iso(autorizada + timedelta(days=365)))
    _emprestimo(db, 108, 30_000)
    _autorizar_oferta(db, 108, 'CREDITO_PESSOAL', 'AUTORIZADA', ontem, _iso(ontem + timedelta(days=365)))
    nova_parcela = parcela_price(200_000, taxa_mensal('CREDITO_PESSOAL'), 12)
    _emprestimo(db, 109, 390_000 - nova_parcela)
    _emprestimo(db, 110, 400_000 - nova_parcela)
    _autorizar_oferta(db, 111, 'CREDITO_NO_PIX', 'AUTORIZADA', relogio.BASE - timedelta(hours=23))
    _autorizar_oferta(db, 112, 'CREDITO_NO_PIX', 'AUTORIZADA', relogio.BASE - timedelta(hours=25))
    _faturas(db, 111, ['PAGA'] * 6)
    _faturas(db, 112, ['PAGA'] * 6)
    _pix_no_credito(db, database, 112, 101)
    for dia in FECHAMENTOS:
        registrar_posicoes_core(db, dia, [c['id_cliente'] for c in CENARIOS])
