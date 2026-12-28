BEGIN TRANSACTION;
CREATE TABLE agencias (
  id_agencia INTEGER PRIMARY KEY CHECK (id_agencia > 0),
  id_endereco INTEGER NOT NULL REFERENCES enderecos(id_endereco),
  numero_agencia TEXT NOT NULL UNIQUE,
  nome_agencia TEXT NOT NULL,
  status_agencia TEXT NOT NULL CHECK (status_agencia IN ('ATIVA','INATIVA')),
  criada_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "agencias" VALUES(1,1,'900','Agência demonstrativa','ATIVA','2026-07-31T14:53:40.512361Z');
CREATE TABLE autorizacoes_servicos_externos (
  id_autorizacao INTEGER PRIMARY KEY CHECK (id_autorizacao > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  servico_externo TEXT NOT NULL CHECK (servico_externo IN ('CAIXA_FGTS','RECEITA_IRPF','OPEN_FINANCE','SCR')),
  acao TEXT NOT NULL CHECK (acao IN ('CONCEDIDA','REVOGADA')),
  versao_termo TEXT NOT NULL,
  finalidade TEXT NOT NULL,
  canal TEXT NOT NULL,
  metodo_autenticacao TEXT NOT NULL,
  ip_origem TEXT NOT NULL,
  user_agent TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
INSERT INTO "autorizacoes_servicos_externos" VALUES(1,'8b7e8e30-5fe9-4a41-90dc-5cee42a2f92e','55e4dab8-e3e2-4b6b-862a-a8a68b395130',1,'SCR','CONCEDIDA','TERMO_SCR_BACEN_V1','Autorizo o Banestes a consultar minha carteira de crédito no Sistema de Informações de Crédito (SCR) do Banco Central.','APP_BANESTES','SESSAO_APP_DEMO','testclient','testclient','2026-12-28T14:53:40.707285Z','2031-12-28T14:53:40.707285Z','b118f3a22ec02167fcf058fc7c2a9c2fa69659262806cb1c1307da0f5e050299');
CREATE TABLE carteira_scr (
  id_registro_scr INTEGER PRIMARY KEY CHECK (id_registro_scr > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL CHECK (tipo_obrigacao IN ('OPERACAO_CREDITO','CARTAO_POS_PAGO','CHEQUE_ESPECIAL','OUTROS_CREDITOS')),
  codigo_modalidade TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL CHECK (typeof(saldo_devedor_nominal)='integer' AND saldo_devedor_nominal >= 0),
  valor_vincendo INTEGER NOT NULL CHECK (typeof(valor_vincendo)='integer' AND valor_vincendo >= 0),
  valor_vencido INTEGER NOT NULL CHECK (typeof(valor_vencido)='integer' AND valor_vencido >= 0),
  dias_atraso INTEGER NOT NULL DEFAULT 0 CHECK (dias_atraso >= 0),
  parcela_mensal INTEGER NOT NULL CHECK (typeof(parcela_mensal)='integer' AND parcela_mensal >= 0),
  parcelas_vincendas INTEGER NOT NULL CHECK (parcelas_vincendas >= 0),
  data_base TEXT NOT NULL,
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1))
);
INSERT INTO "carteira_scr" VALUES(1,1,'SICOOB-FIN-001','SICOOB','OPERACAO_CREDITO','FINANCIAMENTO_VEICULOS_BENS',1295000,1295000,0,0,95000,15,'2027-06-30',1);
INSERT INTO "carteira_scr" VALUES(2,1,'FINANCEIRA-CP-004','FINANCEIRA_ALPHA_DEMO','OPERACAO_CREDITO','CREDITO_PESSOAL',150000,100000,50000,45,25000,4,'2027-06-30',1);
INSERT INTO "carteira_scr" VALUES(3,2,'SICOOB-CARTAO-201','SICOOB','CARTAO_POS_PAGO','CARTAO_CREDITO',160000,160000,0,0,40000,4,'2027-06-30',1);
INSERT INTO "carteira_scr" VALUES(4,2,'CONSORCIO-202','BANCO_PARCEIRO_DEMO','OUTROS_CREDITOS','FINANCIAMENTO_VEICULOS_BENS',240000,240000,0,0,20000,12,'2027-06-30',1);
INSERT INTO "carteira_scr" VALUES(5,3,'SICOOB-CARTAO-301','SICOOB','CARTAO_POS_PAGO','CARTAO_CREDITO',32000,32000,0,0,32000,1,'2027-06-30',1);
CREATE TABLE cartoes_credito (
  id_cartao INTEGER PRIMARY KEY CHECK (id_cartao > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  ultimos_digitos TEXT NOT NULL CHECK (length(ultimos_digitos) = 4),
  bandeira TEXT NOT NULL CHECK (bandeira IN ('VISA','MASTERCARD','ELO')),
  limite_total INTEGER NOT NULL CHECK (typeof(limite_total)='integer' AND limite_total BETWEEN 0 AND 999999999999999),
  limite_disponivel INTEGER NOT NULL CHECK (typeof(limite_disponivel)='integer' AND limite_disponivel BETWEEN 0 AND limite_total),
  status_cartao TEXT NOT NULL CHECK (status_cartao IN ('ATIVO','BLOQUEADO','CANCELADO')),
  emitido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "cartoes_credito" VALUES(1,1,'1001','VISA',300000,300000,'ATIVO','2026-12-28T14:53:40.512920Z');
INSERT INTO "cartoes_credito" VALUES(2,3,'3003','VISA',500000,500000,'ATIVO','2026-12-28T14:53:40.512922Z');
INSERT INTO "cartoes_credito" VALUES(3,2,'2002','VISA',400000,400000,'ATIVO','2026-12-28T14:53:40.512923Z');
CREATE TABLE chaves_pix (
  id_chave_pix INTEGER PRIMARY KEY CHECK (id_chave_pix > 0),
  id_conta INTEGER NOT NULL REFERENCES contas(id_conta),
  tipo_chave TEXT NOT NULL CHECK (tipo_chave IN ('CPF','EMAIL','TELEFONE','ALEATORIA')),
  valor_chave TEXT NOT NULL UNIQUE,
  ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0,1)),
  criada_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "chaves_pix" VALUES(1,1,'EMAIL','carlos.demo@example.invalid',1,'2026-12-28T14:53:40.512886Z');
INSERT INTO "chaves_pix" VALUES(2,3,'EMAIL','mariana.demo@example.invalid',1,'2026-12-28T14:53:40.512910Z');
INSERT INTO "chaves_pix" VALUES(3,4,'EMAIL','pedro.demo@example.invalid',1,'2026-12-28T14:53:40.512916Z');
CREATE TABLE clientes (
  id_cliente INTEGER PRIMARY KEY CHECK (id_cliente > 0),
  id_endereco INTEGER NOT NULL REFERENCES enderecos(id_endereco),
  nome_completo TEXT NOT NULL,
  cpf TEXT NOT NULL UNIQUE CHECK (length(cpf) = 11),
  email TEXT NOT NULL UNIQUE,
  telefone TEXT,
  data_nascimento TEXT NOT NULL,
  status_cadastro TEXT NOT NULL CHECK (status_cadastro IN ('ATIVO','BLOQUEADO','INATIVO')),
  criado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "clientes" VALUES(1,1,'Nome Alterado','00000000001','cliente1@example.invalid',NULL,'2000-01-01','ATIVO','2026-07-31T14:53:40.512361Z');
INSERT INTO "clientes" VALUES(2,1,'Mariana Boa Pagadora','00000000002','cliente2@example.invalid',NULL,'2000-01-01','ATIVO','2026-07-31T14:53:40.512361Z');
INSERT INTO "clientes" VALUES(3,1,'Pedro Poupador','00000000003','cliente3@example.invalid',NULL,'2000-01-01','ATIVO','2026-07-31T14:53:40.512361Z');
CREATE TABLE consentimentos_ofertas (
  id_consentimento INTEGER PRIMARY KEY CHECK (id_consentimento > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  tipo_oferta TEXT NOT NULL CHECK (tipo_oferta IN ('CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO','CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS','CREDITO_NO_PIX')),
  norma_referencia TEXT NOT NULL CHECK (norma_referencia IN ('BCB_602','BCB_603')),
  acao TEXT NOT NULL CHECK (acao IN ('AUTORIZADA','RECUSADA','REVOGADA')),
  carencia_ate TEXT,
  versao_termo TEXT NOT NULL,
  finalidade TEXT NOT NULL,
  canal TEXT NOT NULL,
  metodo_autenticacao TEXT NOT NULL,
  ip_origem TEXT NOT NULL,
  user_agent TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
INSERT INTO "consentimentos_ofertas" VALUES(1,'f43ffa44-1c96-4316-991a-6e5c28baa94f','9a3ac40e-2a14-419e-b104-f429e6c511c3',1,'CONSIGNADO','BCB_602','AUTORIZADA',NULL,'TERMO_OFERTAS_602_V1','Manifestação individual sobre o recebimento de ofertas de Empréstimo Consignado (Res. BCB nº 602).','APP_BANESTES','SESSAO_APP_DEMO','testclient','testclient','2026-12-28T14:53:40.712806Z','2031-12-28T14:53:40.712806Z','6a71a67c405180eab901656c3e26e78e49737189f9d0e945a7832fa7c14e967c');
CREATE TABLE contas (
  id_conta INTEGER PRIMARY KEY CHECK (id_conta > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  id_agencia INTEGER NOT NULL REFERENCES agencias(id_agencia),
  id_tipo_conta INTEGER NOT NULL REFERENCES tipos_contas(id_tipo_conta),
  numero_conta TEXT NOT NULL UNIQUE,
  saldo_atual INTEGER NOT NULL DEFAULT 0 CHECK (typeof(saldo_atual)='integer' AND saldo_atual BETWEEN 0 AND 999999999999999),
  limite_cheque_especial INTEGER NOT NULL DEFAULT 0 CHECK (typeof(limite_cheque_especial)='integer' AND limite_cheque_especial BETWEEN 0 AND 999999999999999),
  status_conta TEXT NOT NULL CHECK (status_conta IN ('ATIVA','ENCERRADA','BLOQUEADA')),
  aberta_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "contas" VALUES(1,1,1,1,'900001-0',100000,0,'ATIVA','2026-07-31T14:53:40.512361Z');
INSERT INTO "contas" VALUES(2,1,1,2,'900002-0',50000,0,'ATIVA','2026-07-31T14:53:40.512361Z');
INSERT INTO "contas" VALUES(3,2,1,1,'900003-0',200000,0,'ATIVA','2026-07-31T14:53:40.512361Z');
INSERT INTO "contas" VALUES(4,3,1,2,'900004-0',5000000,0,'ATIVA','2026-07-31T14:53:40.512361Z');
CREATE TABLE dados_profissionais (
  id_dado_profissional INTEGER PRIMARY KEY CHECK (id_dado_profissional > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  tipo_vinculo TEXT NOT NULL CHECK (tipo_vinculo IN ('CLT_PRIVADO','CLT_PUBLICO','SERVIDOR_ESTATUTARIO','APOSENTADO_INSS','AUTONOMO')),
  empresa_orgao TEXT NOT NULL,
  cargo_ocupacao TEXT NOT NULL,
  salario_mensal INTEGER NOT NULL CHECK (typeof(salario_mensal)='integer' AND salario_mensal BETWEEN 1 AND 999999999999999),
  banco_recebimento_salario TEXT NOT NULL DEFAULT 'BANESTES',
  data_admissao TEXT,
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "dados_profissionais" VALUES(1,1,'CLT_PRIVADO','Transportadora Horizonte Demo Ltda','Analista de Logística',400000,'BANESTES','2022-03-10','2026-07-31T14:53:40.512361Z');
INSERT INTO "dados_profissionais" VALUES(2,2,'CLT_PUBLICO','Banestes Demo S.A.','Analista Bancária',600000,'BANESTES','2019-08-01','2026-07-31T14:53:40.512361Z');
INSERT INTO "dados_profissionais" VALUES(3,3,'SERVIDOR_ESTATUTARIO','Secretaria Estadual Demo','Auditor Fiscal Demo',800000,'OUTRO_BANCO','2016-05-15','2026-07-31T14:53:40.512361Z');
CREATE TABLE datalake_bronze_raw (
  id_bronze INTEGER PRIMARY KEY CHECK (id_bronze > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  fonte TEXT NOT NULL CHECK (fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  payload_json TEXT NOT NULL,
  quantidade_registros INTEGER NOT NULL CHECK (quantidade_registros >= 0),
  ingerido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE datalake_silver_dividas (
  id_silver INTEGER PRIMARY KEY CHECK (id_silver > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL,
  codigo_modalidade TEXT NOT NULL,
  origem_principal TEXT NOT NULL CHECK (origem_principal IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  fontes_encontradas TEXT NOT NULL,
  duplicata_removida INTEGER NOT NULL DEFAULT 0 CHECK (duplicata_removida IN (0,1)),
  criterio_apuracao TEXT NOT NULL CHECK (criterio_apuracao IN ('ULTIMO_DIA_MES_ANTERIOR','OPEN_FINANCE_DATA_APRESENTACAO')),
  data_base TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL,
  valor_vincendo INTEGER NOT NULL,
  valor_vencido INTEGER NOT NULL,
  dias_atraso INTEGER NOT NULL DEFAULT 0,
  parcela_mensal INTEGER NOT NULL,
  parcelas_vincendas INTEGER NOT NULL,
  processado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE emprestimos (
  id_emprestimo INTEGER PRIMARY KEY CHECK (id_emprestimo > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  id_conta_destino INTEGER REFERENCES contas(id_conta),
  codigo_modalidade TEXT NOT NULL DEFAULT 'CREDITO_PESSOAL',
  valor_solicitado INTEGER NOT NULL CHECK (typeof(valor_solicitado)='integer' AND valor_solicitado BETWEEN 1 AND 999999999999999),
  valor_liberado INTEGER NOT NULL CHECK (typeof(valor_liberado)='integer' AND valor_liberado BETWEEN 0 AND 999999999999999),
  taxa_juros_mensal INTEGER NOT NULL CHECK (typeof(taxa_juros_mensal)='integer' AND taxa_juros_mensal BETWEEN 0 AND 999999),
  quantidade_parcelas INTEGER NOT NULL CHECK (quantidade_parcelas > 0),
  valor_parcela INTEGER NOT NULL CHECK (typeof(valor_parcela)='integer' AND valor_parcela BETWEEN 1 AND 999999999999999),
  status_emprestimo TEXT NOT NULL CHECK (status_emprestimo IN ('SOLICITADO','APROVADO','QUITADO','INADIMPLENTE')),
  contratado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "emprestimos" VALUES(1,1,1,'CREDITO_PESSOAL',30000,30000,0,3,10000,'INADIMPLENTE','2026-11-18T14:53:40.512361Z');
INSERT INTO "emprestimos" VALUES(2,2,3,'CREDITO_PESSOAL',30000,30000,0,3,10000,'QUITADO','2026-08-30T14:53:40.512361Z');
CREATE TABLE enderecos (
  id_endereco INTEGER PRIMARY KEY CHECK (id_endereco > 0),
  logradouro TEXT NOT NULL,
  numero TEXT NOT NULL,
  complemento TEXT,
  bairro TEXT NOT NULL,
  cidade TEXT NOT NULL,
  uf TEXT NOT NULL CHECK (length(uf) = 2),
  cep TEXT NOT NULL CHECK (length(cep) = 8),
  criado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "enderecos" VALUES(1,'Rua da Demonstração','0',NULL,'Bairro Fictício','Cidade Demo','ES','00000000','2026-07-31T14:53:40.512361Z');
CREATE TABLE evidencias_painel_dividas (
  id_evidencia INTEGER PRIMARY KEY CHECK (id_evidencia > 0),
  evidencia_id TEXT NOT NULL UNIQUE,
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  consumidor TEXT NOT NULL,
  acao TEXT NOT NULL CHECK (acao IN ('CONSULTA_PAINEL','EVOLUCAO_PAINEL','SIMULACAO_CREDITO')),
  resumo_json TEXT NOT NULL,
  alertas_json TEXT NOT NULL,
  ocorrido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  retencao_ate TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64)
);
CREATE TABLE modalidades_emprestimo (
  id_modalidade INTEGER PRIMARY KEY CHECK (id_modalidade > 0),
  codigo TEXT NOT NULL UNIQUE,
  nome TEXT NOT NULL,
  descricao TEXT NOT NULL,
  ordem_exibicao INTEGER NOT NULL CHECK (ordem_exibicao > 0),
  ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0,1))
);
INSERT INTO "modalidades_emprestimo" VALUES(1,'CONSIGNADO','Consignado','Desconto em folha ou benefício previdenciário',1,1);
INSERT INTO "modalidades_emprestimo" VALUES(2,'EMPRESTIMO_CLT','Empréstimo CLT','Crédito consignado para trabalhadores CLT',2,1);
INSERT INTO "modalidades_emprestimo" VALUES(3,'CREDITO_PESSOAL','Crédito Pessoal','Crédito sem garantia com contratação rápida',3,1);
INSERT INTO "modalidades_emprestimo" VALUES(4,'ANTECIPACAO_CREDITO','Antecipação de Crédito','Antecipação de recebíveis (13º / IR)',4,1);
INSERT INTO "modalidades_emprestimo" VALUES(5,'CREDITO_IMOBILIARIO','Crédito Imobiliário','Financiamento com garantia de imóvel',5,1);
INSERT INTO "modalidades_emprestimo" VALUES(6,'FINANCIAMENTO_VEICULOS_BENS','Financiamento de Veículos/Bens','Aquisição de veículos ou bens duráveis',6,1);
INSERT INTO "modalidades_emprestimo" VALUES(7,'SAQUE_FGTS','Saque FGTS','Antecipação do Saque-Aniversário FGTS',7,1);
CREATE TABLE obrigacoes_open_finance (
  id_obrigacao_of INTEGER PRIMARY KEY CHECK (id_obrigacao_of > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  chave_contrato_canonica TEXT NOT NULL,
  instituicao TEXT NOT NULL,
  tipo_obrigacao TEXT NOT NULL CHECK (tipo_obrigacao IN ('OPERACAO_CREDITO','CARTAO_POS_PAGO','CHEQUE_ESPECIAL','OUTROS_CREDITOS')),
  codigo_modalidade TEXT NOT NULL,
  saldo_devedor_nominal INTEGER NOT NULL CHECK (typeof(saldo_devedor_nominal)='integer' AND saldo_devedor_nominal >= 0),
  valor_vincendo INTEGER NOT NULL CHECK (typeof(valor_vincendo)='integer' AND valor_vincendo >= 0),
  valor_vencido INTEGER NOT NULL CHECK (typeof(valor_vencido)='integer' AND valor_vencido >= 0),
  parcela_mensal INTEGER NOT NULL CHECK (typeof(parcela_mensal)='integer' AND parcela_mensal >= 0),
  parcelas_vincendas INTEGER NOT NULL CHECK (parcelas_vincendas >= 0),
  data_posicao TEXT NOT NULL,
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0,1))
);
INSERT INTO "obrigacoes_open_finance" VALUES(1,1,'SICOOB-FIN-001','SICOOB','OPERACAO_CREDITO','FINANCIAMENTO_VEICULOS_BENS',1200000,1200000,0,95000,14,'2027-07-01',1);
INSERT INTO "obrigacoes_open_finance" VALUES(2,1,'SICOOB-CC-002','SICOOB','CARTAO_POS_PAGO','CARTAO_CREDITO',180000,120000,60000,45000,4,'2027-07-01',1);
INSERT INTO "obrigacoes_open_finance" VALUES(3,1,'SICOOB-CE-003','SICOOB','CHEQUE_ESPECIAL','CHEQUE_ESPECIAL',80000,0,80000,25000,0,'2027-07-01',1);
INSERT INTO "obrigacoes_open_finance" VALUES(4,2,'SICOOB-CARTAO-201','SICOOB','CARTAO_POS_PAGO','CARTAO_CREDITO',120000,120000,0,40000,3,'2027-07-01',1);
INSERT INTO "obrigacoes_open_finance" VALUES(5,3,'SICOOB-CARTAO-301','SICOOB','CARTAO_POS_PAGO','CARTAO_CREDITO',32000,32000,0,32000,1,'2027-07-01',1);
CREATE TABLE parcelas_emprestimo (
  id_parcela INTEGER PRIMARY KEY CHECK (id_parcela > 0),
  id_emprestimo INTEGER NOT NULL REFERENCES emprestimos(id_emprestimo),
  numero_parcela INTEGER NOT NULL CHECK (numero_parcela > 0),
  data_vencimento TEXT NOT NULL,
  valor_principal INTEGER NOT NULL CHECK (typeof(valor_principal)='integer' AND valor_principal BETWEEN 0 AND 999999999999999),
  valor_juros INTEGER NOT NULL CHECK (typeof(valor_juros)='integer' AND valor_juros BETWEEN 0 AND 999999999999999),
  valor_total INTEGER NOT NULL CHECK (typeof(valor_total)='integer' AND valor_total BETWEEN 1 AND 999999999999999 AND valor_total=valor_principal+valor_juros),
  valor_pago INTEGER NOT NULL DEFAULT 0 CHECK (typeof(valor_pago)='integer' AND valor_pago BETWEEN 0 AND valor_total),
  pago_em TEXT,
  status_parcela TEXT NOT NULL CHECK (status_parcela IN ('PENDENTE','PAGA','ATRASADA')),
  UNIQUE (id_emprestimo,numero_parcela)
);
INSERT INTO "parcelas_emprestimo" VALUES(1,1,1,'2026-12-18',10000,0,10000,0,NULL,'ATRASADA');
INSERT INTO "parcelas_emprestimo" VALUES(2,1,2,'2027-01-17',10000,0,10000,0,NULL,'PENDENTE');
INSERT INTO "parcelas_emprestimo" VALUES(3,1,3,'2027-02-16',10000,0,10000,0,NULL,'PENDENTE');
INSERT INTO "parcelas_emprestimo" VALUES(4,2,1,'2026-09-29',10000,0,10000,10000,'2026-09-28T14:53:40.512361Z','PAGA');
INSERT INTO "parcelas_emprestimo" VALUES(5,2,2,'2026-10-29',10000,0,10000,10000,'2026-10-28T14:53:40.512361Z','PAGA');
INSERT INTO "parcelas_emprestimo" VALUES(6,2,3,'2026-11-28',10000,0,10000,10000,'2026-11-27T14:53:40.512361Z','PAGA');
CREATE TABLE restituicoes_ir (
  id_restituicao INTEGER PRIMARY KEY CHECK (id_restituicao > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  ano_exercicio INTEGER NOT NULL CHECK (ano_exercicio >= 2020),
  valor_restituicao INTEGER NOT NULL CHECK (typeof(valor_restituicao)='integer' AND valor_restituicao BETWEEN 0 AND 999999999999999),
  banco_destino_restituicao TEXT NOT NULL,
  status_lote TEXT NOT NULL CHECK (status_lote IN ('A_RECEBER','PAGA','MALHA_FINA')),
  previsao_credito TEXT,
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "restituicoes_ir" VALUES(1,1,2026,120000,'SICOOB','A_RECEBER','2026-08-31','2026-07-31T14:53:40.512361Z');
INSERT INTO "restituicoes_ir" VALUES(2,2,2026,250000,'BANESTES','A_RECEBER','2026-06-30','2026-07-31T14:53:40.512361Z');
INSERT INTO "restituicoes_ir" VALUES(3,3,2026,380000,'BANESTES','A_RECEBER','2026-07-31','2026-07-31T14:53:40.512361Z');
CREATE TABLE saldos_fgts (
  id_saldo_fgts INTEGER PRIMARY KEY CHECK (id_saldo_fgts > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  saldo_total INTEGER NOT NULL CHECK (typeof(saldo_total)='integer' AND saldo_total BETWEEN 0 AND 999999999999999),
  saldo_disponivel INTEGER NOT NULL CHECK (typeof(saldo_disponivel)='integer' AND saldo_disponivel BETWEEN 0 AND saldo_total),
  saque_aniversario_ativo INTEGER NOT NULL DEFAULT 0 CHECK (saque_aniversario_ativo IN (0,1)),
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "saldos_fgts" VALUES(1,1,450000,450000,1,'2026-07-31T14:53:40.512361Z');
INSERT INTO "saldos_fgts" VALUES(2,2,1800000,1800000,1,'2026-07-31T14:53:40.512361Z');
CREATE TABLE semantic_painel_dividas (
  id_semantic INTEGER PRIMARY KEY CHECK (id_semantic > 0),
  correlation_id TEXT NOT NULL,
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  consumidor TEXT NOT NULL,
  fontes_consultadas TEXT NOT NULL,
  salario_mensal INTEGER NOT NULL,
  divida_total_consolidada INTEGER NOT NULL,
  total_vincendo INTEGER NOT NULL,
  total_vencido INTEGER NOT NULL,
  parcela_mensal_consolidada INTEGER NOT NULL,
  comprometimento_renda_bps INTEGER NOT NULL,
  capacidade_mensal_residual INTEGER NOT NULL,
  alerta_40_pct INTEGER NOT NULL CHECK (alerta_40_pct IN (0,1)),
  possui_atraso INTEGER NOT NULL CHECK (possui_atraso IN (0,1)),
  maior_atraso_dias INTEGER NOT NULL DEFAULT 0,
  flag_vulnerabilidade TEXT NOT NULL CHECK (flag_vulnerabilidade IN ('BAIXA','MODERADA','ALTA')),
  duplicatas_removidas INTEGER NOT NULL DEFAULT 0,
  calculado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE tipos_contas (
  id_tipo_conta INTEGER PRIMARY KEY CHECK (id_tipo_conta > 0),
  codigo TEXT NOT NULL UNIQUE,
  descricao TEXT NOT NULL,
  permite_cheque_especial INTEGER NOT NULL DEFAULT 0 CHECK (permite_cheque_especial IN (0,1)),
  permite_rendimento INTEGER NOT NULL DEFAULT 0 CHECK (permite_rendimento IN (0,1))
);
INSERT INTO "tipos_contas" VALUES(1,'CORRENTE','Conta corrente',0,0);
INSERT INTO "tipos_contas" VALUES(2,'POUPANCA','Poupança',0,1);
CREATE TABLE transacoes (
  id_transacao INTEGER PRIMARY KEY CHECK (id_transacao > 0),
  id_conta INTEGER NOT NULL REFERENCES contas(id_conta),
  tipo_operacao TEXT NOT NULL CHECK (tipo_operacao IN ('PIX_ENVIADO','PIX_RECEBIDO','DEPOSITO','SAQUE','EMPRESTIMO_CREDITO','PAGAMENTO_PARCELA')),
  natureza TEXT NOT NULL CHECK (natureza IN ('CREDITO','DEBITO')),
  valor INTEGER NOT NULL CHECK (typeof(valor)='integer' AND valor BETWEEN 1 AND 999999999999999),
  saldo_apos_operacao INTEGER NOT NULL CHECK (typeof(saldo_apos_operacao)='integer' AND saldo_apos_operacao BETWEEN 0 AND 999999999999999),
  codigo_e2e_pix TEXT,
  chave_pix_contraparte TEXT,
  descricao TEXT,
  status_transacao TEXT NOT NULL CHECK (status_transacao IN ('PENDENTE','CONCLUIDA','ESTORNADA','FALHOU')),
  ocorrida_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
INSERT INTO "transacoes" VALUES(1,1,'DEPOSITO','CREDITO',70000,70000,NULL,NULL,'Deposito demonstrativo','CONCLUIDA','2026-07-31T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(2,2,'DEPOSITO','CREDITO',50000,50000,NULL,NULL,'Deposito demonstrativo','CONCLUIDA','2026-07-31T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(3,3,'DEPOSITO','CREDITO',200000,200000,NULL,NULL,'Deposito demonstrativo','CONCLUIDA','2026-07-31T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(4,4,'DEPOSITO','CREDITO',5000000,5000000,NULL,NULL,'Deposito demonstrativo','CONCLUIDA','2026-07-31T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(5,1,'EMPRESTIMO_CREDITO','CREDITO',30000,100000,NULL,NULL,'Emprestimo credito demonstrativo','CONCLUIDA','2026-11-18T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(6,3,'EMPRESTIMO_CREDITO','CREDITO',30000,230000,NULL,NULL,'Emprestimo credito demonstrativo','CONCLUIDA','2026-08-30T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(7,3,'PAGAMENTO_PARCELA','DEBITO',10000,220000,NULL,NULL,'Pagamento parcela demonstrativo','CONCLUIDA','2026-09-28T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(8,3,'PAGAMENTO_PARCELA','DEBITO',10000,210000,NULL,NULL,'Pagamento parcela demonstrativo','CONCLUIDA','2026-10-28T14:53:40.512361Z');
INSERT INTO "transacoes" VALUES(9,3,'PAGAMENTO_PARCELA','DEBITO',10000,200000,NULL,NULL,'Pagamento parcela demonstrativo','CONCLUIDA','2026-11-27T14:53:40.512361Z');
CREATE INDEX idx_autorizacoes_cliente_servico ON autorizacoes_servicos_externos(id_cliente,servico_externo,id_autorizacao DESC);
CREATE TRIGGER trg_autorizacoes_no_update BEFORE UPDATE ON autorizacoes_servicos_externos BEGIN SELECT RAISE(ABORT,'Registro de autorizacao e imutavel (append-only).'); END;
CREATE TRIGGER trg_autorizacoes_no_delete BEFORE DELETE ON autorizacoes_servicos_externos BEGIN SELECT RAISE(ABORT,'Registro de autorizacao e imutavel (append-only).'); END;
CREATE INDEX idx_consentimentos_ofertas_cliente_tipo ON consentimentos_ofertas(id_cliente,tipo_oferta,id_consentimento DESC);
CREATE TRIGGER trg_consentimentos_ofertas_no_update BEFORE UPDATE ON consentimentos_ofertas BEGIN SELECT RAISE(ABORT,'Registro de consentimento de oferta e imutavel (append-only).'); END;
CREATE TRIGGER trg_consentimentos_ofertas_no_delete BEFORE DELETE ON consentimentos_ofertas BEGIN SELECT RAISE(ABORT,'Registro de consentimento de oferta e imutavel (append-only).'); END;
CREATE INDEX idx_bronze_cliente ON datalake_bronze_raw(id_cliente,id_bronze DESC);
CREATE INDEX idx_silver_cliente_corr ON datalake_silver_dividas(id_cliente,correlation_id);
CREATE INDEX idx_semantic_cliente ON semantic_painel_dividas(id_cliente,id_semantic DESC);
CREATE INDEX idx_evidencias_painel_cliente ON evidencias_painel_dividas(id_cliente,id_evidencia DESC);
CREATE TRIGGER trg_evidencias_painel_no_update BEFORE UPDATE ON evidencias_painel_dividas BEGIN SELECT RAISE(ABORT,'Evidencia do Painel de Dividas e imutavel (append-only).'); END;
CREATE TRIGGER trg_evidencias_painel_no_delete BEFORE DELETE ON evidencias_painel_dividas BEGIN SELECT RAISE(ABORT,'Evidencia do Painel de Dividas e imutavel (append-only).'); END;
CREATE INDEX idx_extrato ON transacoes(id_conta,ocorrida_em DESC,id_transacao DESC);
CREATE INDEX idx_pix_e2e ON transacoes(codigo_e2e_pix);
CREATE INDEX idx_parcelas_status_vencimento ON parcelas_emprestimo(id_emprestimo,status_parcela,data_vencimento);
CREATE INDEX idx_contas_cliente ON contas(id_cliente);
CREATE INDEX idx_cartoes_cliente ON cartoes_credito(id_cliente);
CREATE INDEX idx_emprestimos_cliente ON emprestimos(id_cliente);
COMMIT;
