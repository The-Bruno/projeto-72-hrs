-- ARTEFATO SDD PROPOSTO: não é uma migração instalada ou autorizada.
-- Aplicação futura após aprovação do CHG-23, backup e transação administrativa.
-- O gerenciador registrará a nova versão sem modificar checksums históricos.

CREATE TABLE cartoes_politicas_pix (
  versao TEXT PRIMARY KEY,
  taxa_uma_parcela_decimal TEXT NOT NULL,
  taxa_parcelada_decimal TEXT NOT NULL,
  prazo_min INTEGER NOT NULL CHECK(prazo_min=1),
  prazo_max INTEGER NOT NULL CHECK(prazo_max BETWEEN 1 AND 12),
  valor_min_centavos INTEGER NOT NULL CHECK(valor_min_centavos>=1),
  validade_simulacao_segundos INTEGER NOT NULL CHECK(validade_simulacao_segundos>0),
  dia_fechamento INTEGER NOT NULL CHECK(dia_fechamento BETWEEN 1 AND 28),
  dia_vencimento INTEGER NOT NULL CHECK(dia_vencimento BETWEEN 1 AND 28),
  metodo TEXT NOT NULL CHECK(metodo='PRICE'),
  criada_em TEXT NOT NULL
);

CREATE TABLE cartoes_credito (
  cartao_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  alias_ficticio TEXT NOT NULL,
  final_ficticio TEXT NOT NULL CHECK(length(final_ficticio)=4),
  limite_total_centavos INTEGER NOT NULL CHECK(limite_total_centavos>=0),
  status TEXT NOT NULL CHECK(status IN ('ATIVO','BLOQUEADO')),
  politica_versao TEXT NOT NULL REFERENCES cartoes_politicas_pix(versao),
  versao INTEGER NOT NULL CHECK(versao>0),
  criado_em TEXT NOT NULL,
  atualizado_em TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id),
  UNIQUE(cartao_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE cartoes_simulacoes_pix (
  simulacao_cartao_id TEXT PRIMARY KEY,
  cartao_id TEXT NOT NULL,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL,
  valor_pix_centavos INTEGER NOT NULL CHECK(valor_pix_centavos>0),
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses BETWEEN 1 AND 12),
  taxa_mensal_decimal TEXT NOT NULL,
  parcela_maxima_centavos INTEGER NOT NULL CHECK(parcela_maxima_centavos>0),
  juros_centavos INTEGER NOT NULL CHECK(juros_centavos>=0),
  total_financiado_centavos INTEGER NOT NULL,
  cronograma_json TEXT NOT NULL CHECK(json_valid(cronograma_json)),
  aprovada INTEGER NOT NULL CHECK(aprovada IN (0,1)),
  avaliacao_json TEXT NOT NULL CHECK(json_valid(avaliacao_json)),
  versoes_contexto_json TEXT NOT NULL CHECK(json_valid(versoes_contexto_json)),
  politica_versao TEXT NOT NULL REFERENCES cartoes_politicas_pix(versao),
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(simulacao_cartao_id,sessao_id,conta_id),
  CHECK(total_financiado_centavos=valor_pix_centavos+juros_centavos),
  FOREIGN KEY(cartao_id,sessao_id,conta_id) REFERENCES cartoes_credito(cartao_id,sessao_id,conta_id),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id)
);

CREATE TABLE motor_reservas_capacidade (
  reserva_capacidade_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  instrumento TEXT NOT NULL CHECK(instrumento IN ('EMPRESTIMO','CARTAO_PIX')),
  referencia_simulacao_id TEXT NOT NULL,
  parcela_reservada_centavos INTEGER NOT NULL CHECK(parcela_reservada_centavos>0),
  estado TEXT NOT NULL CHECK(estado IN ('ATIVA','EFETIVADA','LIBERADA')),
  identificador_divida_canonico TEXT,
  versoes_contexto_json TEXT NOT NULL CHECK(json_valid(versoes_contexto_json)),
  comprovante_efeito_json TEXT CHECK(comprovante_efeito_json IS NULL OR json_valid(comprovante_efeito_json)),
  versao INTEGER NOT NULL CHECK(versao>0),
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  atualizada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,instrumento,referencia_simulacao_id),
  UNIQUE(reserva_capacidade_id,sessao_id,conta_id),
  CHECK(estado<>'EFETIVADA' OR identificador_divida_canonico IS NOT NULL),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE cartoes_reservas_pix (
  reserva_id TEXT PRIMARY KEY,
  cartao_id TEXT NOT NULL,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL UNIQUE,
  simulacao_cartao_id TEXT NOT NULL UNIQUE,
  reserva_capacidade_id TEXT NOT NULL UNIQUE,
  total_reservado_centavos INTEGER NOT NULL CHECK(total_reservado_centavos>0),
  estado TEXT NOT NULL CHECK(estado IN ('RESERVADA','CONFIRMADA','CANCELADA','PENDENTE_CONCILIACAO')),
  pix_id TEXT,
  chave_idempotencia TEXT NOT NULL,
  versao INTEGER NOT NULL CHECK(versao>0),
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  atualizada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(reserva_id,sessao_id,conta_id),
  UNIQUE(sessao_id,chave_idempotencia),
  CHECK(estado<>'CONFIRMADA' OR pix_id IS NOT NULL),
  CHECK(estado<>'CANCELADA' OR pix_id IS NULL),
  FOREIGN KEY(cartao_id,sessao_id,conta_id) REFERENCES cartoes_credito(cartao_id,sessao_id,conta_id),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id),
  FOREIGN KEY(simulacao_cartao_id,sessao_id,conta_id) REFERENCES cartoes_simulacoes_pix(simulacao_cartao_id,sessao_id,conta_id),
  FOREIGN KEY(reserva_capacidade_id,sessao_id,conta_id) REFERENCES motor_reservas_capacidade(reserva_capacidade_id,sessao_id,conta_id)
);

-- Operações Bancárias é owner da tabela reconstruída.
-- Não alterar valores, IDs ou histórico das linhas SALDO/CREDITO existentes.
CREATE TABLE pix_transacoes_chg23 (
  pix_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL UNIQUE,
  forma_pagamento TEXT NOT NULL CHECK(forma_pagamento IN ('SALDO','CREDITO','CARTAO')),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  valor_recebido_centavos INTEGER NOT NULL,
  contrato_id TEXT UNIQUE REFERENCES contratos_credito(contrato_id),
  reserva_cartao_id TEXT UNIQUE,
  criada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  CHECK(valor_recebido_centavos=valor_centavos),
  CHECK((forma_pagamento='SALDO' AND contrato_id IS NULL AND reserva_cartao_id IS NULL) OR
        (forma_pagamento='CREDITO' AND contrato_id IS NOT NULL AND reserva_cartao_id IS NULL) OR
        (forma_pagamento='CARTAO' AND contrato_id IS NULL AND reserva_cartao_id IS NOT NULL)),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id),
  FOREIGN KEY(reserva_cartao_id,sessao_id,conta_id) REFERENCES cartoes_reservas_pix(reserva_id,sessao_id,conta_id)
);
INSERT INTO pix_transacoes_chg23
  (pix_id,sessao_id,conta_id,consulta_id,forma_pagamento,valor_centavos,
   valor_recebido_centavos,contrato_id,reserva_cartao_id,criada_em,correlation_id)
SELECT pix_id,sessao_id,conta_id,consulta_id,forma_pagamento,valor_centavos,
       valor_recebido_centavos,contrato_id,NULL,criada_em,correlation_id
FROM pix_transacoes;
DROP TABLE pix_transacoes;
ALTER TABLE pix_transacoes_chg23 RENAME TO pix_transacoes;

CREATE TABLE cartoes_operacoes_pix (
  operacao_cartao_id TEXT PRIMARY KEY,
  cartao_id TEXT NOT NULL,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL UNIQUE,
  reserva_id TEXT NOT NULL UNIQUE,
  simulacao_cartao_id TEXT NOT NULL UNIQUE,
  pix_id TEXT NOT NULL UNIQUE REFERENCES pix_transacoes(pix_id),
  identificador_divida_canonico TEXT NOT NULL UNIQUE,
  valor_pix_centavos INTEGER NOT NULL CHECK(valor_pix_centavos>0),
  juros_centavos INTEGER NOT NULL CHECK(juros_centavos>=0),
  total_financiado_centavos INTEGER NOT NULL,
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses BETWEEN 1 AND 12),
  taxa_mensal_decimal TEXT NOT NULL,
  politica_versao TEXT NOT NULL REFERENCES cartoes_politicas_pix(versao),
  criada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(operacao_cartao_id,sessao_id,conta_id),
  CHECK(total_financiado_centavos=valor_pix_centavos+juros_centavos),
  FOREIGN KEY(cartao_id,sessao_id,conta_id) REFERENCES cartoes_credito(cartao_id,sessao_id,conta_id),
  FOREIGN KEY(reserva_id,sessao_id,conta_id) REFERENCES cartoes_reservas_pix(reserva_id,sessao_id,conta_id),
  FOREIGN KEY(simulacao_cartao_id,sessao_id,conta_id) REFERENCES cartoes_simulacoes_pix(simulacao_cartao_id,sessao_id,conta_id),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id)
);

CREATE TABLE cartoes_parcelas_pix (
  operacao_cartao_id TEXT NOT NULL REFERENCES cartoes_operacoes_pix(operacao_cartao_id),
  numero INTEGER NOT NULL CHECK(numero BETWEEN 1 AND 12),
  competencia_fatura TEXT NOT NULL CHECK(length(competencia_fatura)=7),
  vencimento TEXT NOT NULL,
  principal_centavos INTEGER NOT NULL CHECK(principal_centavos>=0),
  juros_centavos INTEGER NOT NULL CHECK(juros_centavos>=0),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  saldo_aberto_centavos INTEGER NOT NULL CHECK(saldo_aberto_centavos BETWEEN 0 AND valor_centavos),
  status TEXT NOT NULL CHECK(status IN ('PENDENTE','PAGA')),
  PRIMARY KEY(operacao_cartao_id,numero),
  CHECK(valor_centavos=principal_centavos+juros_centavos),
  CHECK((status='PAGA' AND saldo_aberto_centavos=0) OR (status='PENDENTE' AND saldo_aberto_centavos>0))
);

CREATE TABLE pix_financiamentos_fluxos (
  consulta_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  forma_pagamento TEXT NOT NULL CHECK(forma_pagamento IN ('SALDO','CREDITO','CARTAO')),
  simulacao_id TEXT REFERENCES simulacoes_credito(simulacao_id),
  simulacao_cartao_id TEXT REFERENCES cartoes_simulacoes_pix(simulacao_cartao_id),
  reserva_capacidade_id TEXT REFERENCES motor_reservas_capacidade(reserva_capacidade_id),
  reserva_cartao_id TEXT REFERENCES cartoes_reservas_pix(reserva_id),
  pix_id TEXT UNIQUE REFERENCES pix_transacoes(pix_id),
  operacao_cartao_id TEXT UNIQUE REFERENCES cartoes_operacoes_pix(operacao_cartao_id),
  estado TEXT NOT NULL CHECK(estado IN ('RECEBIDA','RESERVADA','PIX_EM_EFETIVACAO','PIX_EFETIVADO','CONCLUIDA','CANCELADA','PENDENTE_CONCILIACAO')),
  chave_idempotencia TEXT NOT NULL,
  request_hash TEXT NOT NULL CHECK(length(request_hash)=64),
  ultimo_erro_codigo TEXT,
  versao INTEGER NOT NULL CHECK(versao>0),
  criada_em TEXT NOT NULL,
  atualizada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,chave_idempotencia),
  CHECK((forma_pagamento='SALDO' AND simulacao_id IS NULL AND simulacao_cartao_id IS NULL) OR
        (forma_pagamento='CREDITO' AND simulacao_id IS NOT NULL AND simulacao_cartao_id IS NULL) OR
        (forma_pagamento='CARTAO' AND simulacao_id IS NULL AND simulacao_cartao_id IS NOT NULL)),
  CHECK(estado<>'CONCLUIDA' OR pix_id IS NOT NULL),
  CHECK(estado<>'CANCELADA' OR pix_id IS NULL),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id)
);

CREATE INDEX ix_cartoes_simulacoes_consulta ON cartoes_simulacoes_pix(sessao_id,conta_id,consulta_id);
CREATE INDEX ix_cartoes_reservas_ativas ON cartoes_reservas_pix(cartao_id,estado);
CREATE INDEX ix_cartoes_operacoes_conta ON cartoes_operacoes_pix(sessao_id,conta_id,criada_em);
CREATE INDEX ix_cartoes_parcelas_competencia ON cartoes_parcelas_pix(competencia_fatura,status);
CREATE INDEX ix_motor_reservas_conta ON motor_reservas_capacidade(sessao_id,conta_id,estado);
CREATE INDEX ix_pix_fluxos_pendentes ON pix_financiamentos_fluxos(estado,atualizada_em);
