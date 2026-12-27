-- Schema base do Simulador Banestes (extensivel por novos modulos).
-- Monetarios: INTEGER em centavos, mesmos nomes logicos do novo-modelo.md.
-- Taxa mensal: INTEGER / 10000 (300 = 0.0300 = 3% a.m.).
-- IDs INTEGER PRIMARY KEY sem AUTOINCREMENT: dez tabelas-base, sem sqlite_sequence.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS enderecos (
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
CREATE TABLE IF NOT EXISTS tipos_contas (
  id_tipo_conta INTEGER PRIMARY KEY CHECK (id_tipo_conta > 0),
  codigo TEXT NOT NULL UNIQUE,
  descricao TEXT NOT NULL,
  permite_cheque_especial INTEGER NOT NULL DEFAULT 0 CHECK (permite_cheque_especial IN (0,1)),
  permite_rendimento INTEGER NOT NULL DEFAULT 0 CHECK (permite_rendimento IN (0,1))
);
CREATE TABLE IF NOT EXISTS agencias (
  id_agencia INTEGER PRIMARY KEY CHECK (id_agencia > 0),
  id_endereco INTEGER NOT NULL REFERENCES enderecos(id_endereco),
  numero_agencia TEXT NOT NULL UNIQUE,
  nome_agencia TEXT NOT NULL,
  status_agencia TEXT NOT NULL CHECK (status_agencia IN ('ATIVA','INATIVA')),
  criada_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS clientes (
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
CREATE TABLE IF NOT EXISTS contas (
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
CREATE TABLE IF NOT EXISTS chaves_pix (
  id_chave_pix INTEGER PRIMARY KEY CHECK (id_chave_pix > 0),
  id_conta INTEGER NOT NULL REFERENCES contas(id_conta),
  tipo_chave TEXT NOT NULL CHECK (tipo_chave IN ('CPF','EMAIL','TELEFONE','ALEATORIA')),
  valor_chave TEXT NOT NULL UNIQUE,
  ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0,1)),
  criada_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS transacoes (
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
CREATE TABLE IF NOT EXISTS cartoes_credito (
  id_cartao INTEGER PRIMARY KEY CHECK (id_cartao > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  ultimos_digitos TEXT NOT NULL CHECK (length(ultimos_digitos) = 4),
  bandeira TEXT NOT NULL CHECK (bandeira IN ('VISA','MASTERCARD','ELO')),
  limite_total INTEGER NOT NULL CHECK (typeof(limite_total)='integer' AND limite_total BETWEEN 0 AND 999999999999999),
  limite_disponivel INTEGER NOT NULL CHECK (typeof(limite_disponivel)='integer' AND limite_disponivel BETWEEN 0 AND limite_total),
  status_cartao TEXT NOT NULL CHECK (status_cartao IN ('ATIVO','BLOQUEADO','CANCELADO')),
  emitido_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS emprestimos (
  id_emprestimo INTEGER PRIMARY KEY CHECK (id_emprestimo > 0),
  id_cliente INTEGER NOT NULL REFERENCES clientes(id_cliente),
  id_conta_destino INTEGER REFERENCES contas(id_conta),
  valor_solicitado INTEGER NOT NULL CHECK (typeof(valor_solicitado)='integer' AND valor_solicitado BETWEEN 1 AND 999999999999999),
  valor_liberado INTEGER NOT NULL CHECK (typeof(valor_liberado)='integer' AND valor_liberado BETWEEN 0 AND 999999999999999),
  taxa_juros_mensal INTEGER NOT NULL CHECK (typeof(taxa_juros_mensal)='integer' AND taxa_juros_mensal BETWEEN 0 AND 999999),
  quantidade_parcelas INTEGER NOT NULL CHECK (quantidade_parcelas > 0),
  valor_parcela INTEGER NOT NULL CHECK (typeof(valor_parcela)='integer' AND valor_parcela BETWEEN 1 AND 999999999999999),
  status_emprestimo TEXT NOT NULL CHECK (status_emprestimo IN ('SOLICITADO','APROVADO','QUITADO','INADIMPLENTE')),
  contratado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS parcelas_emprestimo (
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
CREATE TABLE IF NOT EXISTS dados_profissionais (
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
CREATE TABLE IF NOT EXISTS saldos_fgts (
  id_saldo_fgts INTEGER PRIMARY KEY CHECK (id_saldo_fgts > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  saldo_total INTEGER NOT NULL CHECK (typeof(saldo_total)='integer' AND saldo_total BETWEEN 0 AND 999999999999999),
  saldo_disponivel INTEGER NOT NULL CHECK (typeof(saldo_disponivel)='integer' AND saldo_disponivel BETWEEN 0 AND saldo_total),
  saque_aniversario_ativo INTEGER NOT NULL DEFAULT 0 CHECK (saque_aniversario_ativo IN (0,1)),
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS modalidades_emprestimo (
  id_modalidade INTEGER PRIMARY KEY CHECK (id_modalidade > 0),
  codigo TEXT NOT NULL UNIQUE,
  nome TEXT NOT NULL,
  descricao TEXT NOT NULL,
  ordem_exibicao INTEGER NOT NULL CHECK (ordem_exibicao > 0),
  ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0,1))
);
CREATE TABLE IF NOT EXISTS restituicoes_ir (
  id_restituicao INTEGER PRIMARY KEY CHECK (id_restituicao > 0),
  id_cliente INTEGER NOT NULL UNIQUE REFERENCES clientes(id_cliente),
  ano_exercicio INTEGER NOT NULL CHECK (ano_exercicio >= 2020),
  valor_restituicao INTEGER NOT NULL CHECK (typeof(valor_restituicao)='integer' AND valor_restituicao BETWEEN 0 AND 999999999999999),
  banco_destino_restituicao TEXT NOT NULL,
  status_lote TEXT NOT NULL CHECK (status_lote IN ('A_RECEBER','PAGA','MALHA_FINA')),
  previsao_credito TEXT,
  atualizado_em TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS autorizacoes_servicos_externos (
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
CREATE INDEX IF NOT EXISTS idx_autorizacoes_cliente_servico ON autorizacoes_servicos_externos(id_cliente,servico_externo,id_autorizacao DESC);
CREATE TRIGGER IF NOT EXISTS trg_autorizacoes_no_update BEFORE UPDATE ON autorizacoes_servicos_externos BEGIN SELECT RAISE(ABORT,'Registro de autorizacao e imutavel (append-only).'); END;
CREATE TRIGGER IF NOT EXISTS trg_autorizacoes_no_delete BEFORE DELETE ON autorizacoes_servicos_externos BEGIN SELECT RAISE(ABORT,'Registro de autorizacao e imutavel (append-only).'); END;
CREATE TABLE IF NOT EXISTS consentimentos_ofertas (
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
CREATE INDEX IF NOT EXISTS idx_consentimentos_ofertas_cliente_tipo ON consentimentos_ofertas(id_cliente,tipo_oferta,id_consentimento DESC);
CREATE TRIGGER IF NOT EXISTS trg_consentimentos_ofertas_no_update BEFORE UPDATE ON consentimentos_ofertas BEGIN SELECT RAISE(ABORT,'Registro de consentimento de oferta e imutavel (append-only).'); END;
CREATE TRIGGER IF NOT EXISTS trg_consentimentos_ofertas_no_delete BEFORE DELETE ON consentimentos_ofertas BEGIN SELECT RAISE(ABORT,'Registro de consentimento de oferta e imutavel (append-only).'); END;
CREATE INDEX IF NOT EXISTS idx_extrato ON transacoes(id_conta,ocorrida_em DESC,id_transacao DESC);
CREATE INDEX IF NOT EXISTS idx_pix_e2e ON transacoes(codigo_e2e_pix);
CREATE INDEX IF NOT EXISTS idx_parcelas_status_vencimento ON parcelas_emprestimo(id_emprestimo,status_parcela,data_vencimento);
CREATE INDEX IF NOT EXISTS idx_contas_cliente ON contas(id_cliente);
CREATE INDEX IF NOT EXISTS idx_cartoes_cliente ON cartoes_credito(id_cliente);
CREATE INDEX IF NOT EXISTS idx_emprestimos_cliente ON emprestimos(id_cliente);
PRAGMA user_version = 1;
