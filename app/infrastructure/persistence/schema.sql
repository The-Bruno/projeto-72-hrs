PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;

CREATE TABLE schema_migrations (
  versao INTEGER PRIMARY KEY,
  aplicada_em TEXT NOT NULL,
  checksum_sha256 TEXT NOT NULL CHECK(length(checksum_sha256)=64)
);

CREATE TABLE demo_sessoes (
  sessao_id TEXT PRIMARY KEY,
  criada_em TEXT NOT NULL,
  encerrada_em TEXT,
  ativa INTEGER NOT NULL CHECK(ativa IN (0,1)),
  modo TEXT NOT NULL CHECK(modo IN ('DEMONSTRACAO','REFERENCIA')),
  seed_versao TEXT NOT NULL,
  revisao_dados INTEGER NOT NULL DEFAULT 1 CHECK(revisao_dados>0)
);
CREATE UNIQUE INDEX ux_sessao_ativa ON demo_sessoes(ativa) WHERE ativa=1;

CREATE TABLE instituicoes (
  instituicao_id TEXT PRIMARY KEY,
  nome TEXT NOT NULL,
  interna INTEGER NOT NULL CHECK(interna IN (0,1))
);

CREATE TABLE contas (
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  conta_id TEXT NOT NULL CHECK(conta_id IN ('ACC-01','ACC-02','ACC-03')),
  nome_ficticio TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK(perfil IN ('DEVEDOR','BOM_PAGADOR','POUPADOR')),
  agencia_ficticia TEXT NOT NULL,
  numero_ficticio TEXT NOT NULL,
  renda_mensal_centavos INTEGER NOT NULL CHECK(renda_mensal_centavos>0),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  reserva_centavos INTEGER NOT NULL CHECK(reserva_centavos>=0),
  elegibilidades_json TEXT NOT NULL CHECK(json_valid(elegibilidades_json)),
  PRIMARY KEY(sessao_id,conta_id),
  UNIQUE(sessao_id,numero_ficticio)
);

CREATE TABLE produtos_credito (
  produto_id TEXT NOT NULL CHECK(produto_id IN
    ('CONSIGNADO','EMPRESTIMO_CLT','CREDITO_PESSOAL','ANTECIPACAO_CREDITO',
     'CREDITO_IMOBILIARIO','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS')),
  versao TEXT NOT NULL,
  nome TEXT NOT NULL,
  taxa_mensal_decimal TEXT NOT NULL CHECK(CAST(taxa_mensal_decimal AS REAL)>=0),
  prazo_min INTEGER NOT NULL CHECK(prazo_min>0),
  prazo_max INTEGER NOT NULL CHECK(prazo_max>=prazo_min),
  valor_min_centavos INTEGER NOT NULL CHECK(valor_min_centavos>0),
  valor_max_centavos INTEGER NOT NULL CHECK(valor_max_centavos>=valor_min_centavos),
  requisito_elegibilidade TEXT NOT NULL,
  permite_moderada INTEGER NOT NULL CHECK(permite_moderada IN (0,1)),
  finalidade TEXT NOT NULL CHECK(finalidade='DINHEIRO_NOVO'),
  PRIMARY KEY(produto_id,versao)
);

CREATE TABLE regras_motor_decisao (
  versao TEXT NOT NULL,
  chave TEXT NOT NULL,
  valor_json TEXT NOT NULL CHECK(json_valid(valor_json)),
  unidade TEXT NOT NULL,
  origem_politica TEXT NOT NULL,
  vigente_desde TEXT NOT NULL,
  PRIMARY KEY(versao,chave)
);

CREATE TABLE matriz_fit_produto (
  fit_versao TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK(perfil IN ('DEVEDOR','BOM_PAGADOR','POUPADOR')),
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  fit TEXT NOT NULL CHECK(fit IN ('ALTO_FIT','MEDIO_FIT','SEM_FIT')),
  motivo TEXT NOT NULL,
  PRIMARY KEY(fit_versao,perfil,produto_id,produto_versao),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE consentimentos_ofertas (
  consentimento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  versao INTEGER NOT NULL CHECK(versao>0),
  pix_autorizado INTEGER NOT NULL CHECK(pix_autorizado IN (0,1)),
  pix_habilitado_em TEXT,
  pix_eficaz_em TEXT,
  carencia_efetiva_horas INTEGER NOT NULL CHECK(carencia_efetiva_horas>=0),
  texto_versao TEXT NOT NULL,
  criado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,versao),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE consentimentos_ofertas_itens (
  consentimento_id TEXT NOT NULL REFERENCES consentimentos_ofertas(consentimento_id),
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  autorizado INTEGER NOT NULL CHECK(autorizado IN (0,1)),
  PRIMARY KEY(consentimento_id,produto_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE consentimentos_open_finance (
  consentimento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  versao INTEGER NOT NULL CHECK(versao>0),
  status TEXT NOT NULL CHECK(status IN ('AUTORIZADO','RECUSADO','REVOGADO')),
  escopo_json TEXT NOT NULL CHECK(json_valid(escopo_json)),
  texto_versao TEXT NOT NULL,
  criado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,versao),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE contratos_credito (
  contrato_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  origem TEXT NOT NULL CHECK(origem IN ('CORE_BANESTES','BANCO_SICOOB')),
  principal_centavos INTEGER NOT NULL CHECK(principal_centavos>0),
  saldo_devedor_centavos INTEGER NOT NULL CHECK(saldo_devedor_centavos>=0),
  parcela_mensal_centavos INTEGER NOT NULL CHECK(parcela_mensal_centavos>=0),
  taxa_mensal_decimal TEXT NOT NULL,
  custo_total_centavos INTEGER NOT NULL CHECK(custo_total_centavos>=principal_centavos),
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses>0),
  atraso_dias_scr INTEGER NOT NULL DEFAULT 0 CHECK(atraso_dias_scr>=0),
  contratado_em TEXT NOT NULL,
  atualizado_em TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('ATIVO','QUITADO')),
  correlation_id TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,instituicao_id,contrato_origem_id),
  UNIQUE(contrato_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE parcelas_credito (
  contrato_id TEXT NOT NULL REFERENCES contratos_credito(contrato_id),
  numero INTEGER NOT NULL CHECK(numero>0),
  vencimento TEXT NOT NULL,
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  amortizacao_centavos INTEGER NOT NULL CHECK(amortizacao_centavos>=0),
  juros_centavos INTEGER NOT NULL CHECK(juros_centavos>=0),
  saldo_apos_centavos INTEGER NOT NULL CHECK(saldo_apos_centavos>=0),
  status TEXT NOT NULL CHECK(status IN ('A_VENCER','PAGA','VENCIDA')),
  PRIMARY KEY(contrato_id,numero),
  CHECK(valor_centavos=amortizacao_centavos+juros_centavos)
);

CREATE TABLE snapshots_dividas_fonte (
  snapshot_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  fonte TEXT NOT NULL CHECK(fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  atraso_dias INTEGER NOT NULL CHECK(atraso_dias>=0),
  atualizado_em TEXT NOT NULL,
  UNIQUE(sessao_id,conta_id,fonte,instituicao_id,contrato_origem_id,competencia),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE pipeline_execucoes (
  execucao_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consumidor TEXT NOT NULL,
  consentimento_id TEXT NOT NULL REFERENCES consentimentos_open_finance(consentimento_id),
  revisao_dados INTEGER NOT NULL CHECK(revisao_dados>0),
  regras_versao TEXT NOT NULL,
  semantica_versao TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  iniciada_em TEXT NOT NULL,
  concluida_em TEXT,
  status TEXT NOT NULL CHECK(status IN ('EM_EXECUCAO','CONCLUIDA','FALHOU')),
  qualidade_json TEXT NOT NULL CHECK(json_valid(qualidade_json)),
  UNIQUE(execucao_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE datalake_bronze_raw (
  bronze_id TEXT PRIMARY KEY,
  execucao_id TEXT NOT NULL REFERENCES pipeline_execucoes(execucao_id),
  fonte TEXT NOT NULL CHECK(fonte IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  coletado_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 100 AND 599),
  payload_json TEXT NOT NULL CHECK(json_valid(payload_json)),
  hash_sha256 TEXT NOT NULL CHECK(length(hash_sha256)=64),
  UNIQUE(execucao_id,fonte)
);

CREATE TABLE datalake_silver_dividas (
  silver_id TEXT PRIMARY KEY,
  execucao_id TEXT NOT NULL REFERENCES pipeline_execucoes(execucao_id),
  chave_canonica TEXT NOT NULL,
  instituicao_id TEXT NOT NULL REFERENCES instituicoes(instituicao_id),
  contrato_origem_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  saldo_centavos INTEGER NOT NULL CHECK(saldo_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  atraso_max_dias INTEGER NOT NULL CHECK(atraso_max_dias>=0),
  fonte_preferida TEXT NOT NULL CHECK(fonte_preferida IN ('CORE_BANESTES','OPEN_FINANCE','SCR_BACEN')),
  fontes_json TEXT NOT NULL CHECK(json_valid(fontes_json)),
  qualidade_json TEXT NOT NULL CHECK(json_valid(qualidade_json)),
  UNIQUE(execucao_id,chave_canonica,competencia),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE silver_linhagem_bronze (
  silver_id TEXT NOT NULL REFERENCES datalake_silver_dividas(silver_id),
  bronze_id TEXT NOT NULL REFERENCES datalake_bronze_raw(bronze_id),
  caminho_json TEXT NOT NULL,
  PRIMARY KEY(silver_id,bronze_id,caminho_json)
);

CREATE TABLE semantic_painel_dividas (
  execucao_id TEXT PRIMARY KEY REFERENCES pipeline_execucoes(execucao_id),
  competencia_atual TEXT NOT NULL CHECK(length(competencia_atual)=7),
  renda_centavos INTEGER NOT NULL CHECK(renda_centavos>0),
  divida_total_consolidada_centavos INTEGER NOT NULL CHECK(divida_total_consolidada_centavos>=0),
  parcela_mensal_consolidada_centavos INTEGER NOT NULL CHECK(parcela_mensal_consolidada_centavos>=0),
  saldo_externo_centavos INTEGER NOT NULL CHECK(saldo_externo_centavos>=0),
  indice_comprometimento_renda_pct TEXT NOT NULL,
  exposicao_externa_pct TEXT NOT NULL,
  margem_segura_disponivel_centavos INTEGER NOT NULL CHECK(margem_segura_disponivel_centavos>=0),
  renda_livre_centavos INTEGER NOT NULL,
  maior_atraso_scr_dias INTEGER NOT NULL CHECK(maior_atraso_scr_dias>=0),
  flag_vulnerabilidade_semantica TEXT NOT NULL CHECK(flag_vulnerabilidade_semantica IN ('BAIXA','MODERADA','ALTA')),
  calculada_em TEXT NOT NULL,
  catalogo_versao TEXT NOT NULL
);

CREATE TABLE semantic_evolucao_mensal (
  execucao_id TEXT NOT NULL REFERENCES semantic_painel_dividas(execucao_id),
  competencia TEXT NOT NULL CHECK(length(competencia)=7),
  tipo TEXT NOT NULL CHECK(tipo IN ('HISTORICO_FICTICIO','ATUAL','PROJECAO')),
  divida_centavos INTEGER NOT NULL CHECK(divida_centavos>=0),
  parcela_centavos INTEGER NOT NULL CHECK(parcela_centavos>=0),
  PRIMARY KEY(execucao_id,competencia,tipo)
);

CREATE TABLE simulacoes_credito (
  simulacao_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  execucao_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  regras_versao TEXT NOT NULL,
  fit_versao TEXT NOT NULL,
  canal TEXT NOT NULL CHECK(canal IN ('SOLICITACAO_CLIENTE','OFERTA_ATIVA','PIX')),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  prazo_meses INTEGER NOT NULL CHECK(prazo_meses>0),
  parcela_pro_forma_centavos INTEGER NOT NULL CHECK(parcela_pro_forma_centavos>0),
  custo_total_centavos INTEGER NOT NULL CHECK(custo_total_centavos>=valor_centavos),
  resultado TEXT NOT NULL CHECK(resultado IN ('APROVADO','APROVADO_COM_ALERTA','NEGADO')),
  fit TEXT NOT NULL CHECK(fit IN ('ALTO_FIT','MEDIO_FIT','SEM_FIT')),
  antes_json TEXT NOT NULL CHECK(json_valid(antes_json)),
  depois_json TEXT NOT NULL CHECK(json_valid(depois_json)),
  trilha_json TEXT NOT NULL CHECK(json_valid(trilha_json)),
  cronograma_json TEXT NOT NULL CHECK(json_valid(cronograma_json)),
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  contrato_id TEXT UNIQUE REFERENCES contratos_credito(contrato_id),
  correlation_id TEXT NOT NULL,
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(execucao_id,sessao_id,conta_id) REFERENCES pipeline_execucoes(execucao_id,sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE ofertas_eventos (
  oferta_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  produto_id TEXT NOT NULL,
  produto_versao TEXT NOT NULL,
  resultado TEXT NOT NULL CHECK(resultado IN ('PERMITIDA','BLOQUEADA')),
  motivo TEXT NOT NULL,
  motor_json TEXT NOT NULL CHECK(json_valid(motor_json)),
  criada_em TEXT NOT NULL,
  lida_em TEXT,
  correlation_id TEXT NOT NULL,
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id),
  FOREIGN KEY(produto_id,produto_versao) REFERENCES produtos_credito(produto_id,versao)
);

CREATE TABLE pix_destinatarios (
  destinatario_id TEXT PRIMARY KEY,
  chave_ficticia TEXT NOT NULL UNIQUE,
  nome_ficticio TEXT NOT NULL,
  documento_mascarado_ficticio TEXT NOT NULL,
  instituicao_ficticia TEXT NOT NULL
);

CREATE TABLE pix_consultas (
  consulta_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  destinatario_id TEXT NOT NULL REFERENCES pix_destinatarios(destinatario_id),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  confirmada_em TEXT,
  criada_em TEXT NOT NULL,
  expira_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  UNIQUE(consulta_id,sessao_id,conta_id),
  FOREIGN KEY(sessao_id,conta_id) REFERENCES contas(sessao_id,conta_id)
);

CREATE TABLE pix_transacoes (
  pix_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL,
  conta_id TEXT NOT NULL,
  consulta_id TEXT NOT NULL UNIQUE,
  forma_pagamento TEXT NOT NULL CHECK(forma_pagamento IN ('SALDO','CREDITO')),
  valor_centavos INTEGER NOT NULL CHECK(valor_centavos>0),
  valor_recebido_centavos INTEGER NOT NULL,
  contrato_id TEXT UNIQUE REFERENCES contratos_credito(contrato_id),
  criada_em TEXT NOT NULL,
  correlation_id TEXT NOT NULL,
  CHECK(valor_recebido_centavos=valor_centavos),
  CHECK((forma_pagamento='SALDO' AND contrato_id IS NULL) OR
        (forma_pagamento='CREDITO' AND contrato_id IS NOT NULL)),
  FOREIGN KEY(consulta_id,sessao_id,conta_id) REFERENCES pix_consultas(consulta_id,sessao_id,conta_id)
);

CREATE TABLE idempotencia_requisicoes (
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  chave TEXT NOT NULL,
  metodo TEXT NOT NULL,
  rota TEXT NOT NULL,
  request_hash TEXT NOT NULL CHECK(length(request_hash)=64),
  response_status INTEGER NOT NULL,
  response_json TEXT NOT NULL CHECK(json_valid(response_json)),
  criada_em TEXT NOT NULL,
  PRIMARY KEY(sessao_id,chave)
);

CREATE TABLE trace_eventos (
  evento_id TEXT PRIMARY KEY,
  sessao_id TEXT NOT NULL REFERENCES demo_sessoes(sessao_id),
  conta_id TEXT,
  correlation_id TEXT NOT NULL,
  sequencia INTEGER NOT NULL CHECK(sequencia>0),
  etapa TEXT NOT NULL,
  estado TEXT NOT NULL CHECK(estado IN ('INICIADO','CONCLUIDO','FALHOU')),
  origem_api TEXT NOT NULL,
  timestamp_utc TEXT NOT NULL,
  duracao_ms INTEGER CHECK(duracao_ms>=0),
  detalhes_json TEXT NOT NULL CHECK(json_valid(detalhes_json)),
  UNIQUE(correlation_id,sequencia)
);

CREATE TABLE audit_evidencias (
  sequencia INTEGER PRIMARY KEY AUTOINCREMENT,
  evidencia_id TEXT NOT NULL UNIQUE,
  sessao_id TEXT,
  conta_id TEXT,
  correlation_id TEXT NOT NULL,
  acao TEXT NOT NULL,
  origem_api TEXT NOT NULL CHECK(origem_api IN
    ('INTERNA','EXTERNA_OPEN_FINANCE','EXTERNA_SCR','EXTERNA_BANCO_SICOOB')),
  timestamp_utc TEXT NOT NULL,
  retencao_ate TEXT NOT NULL CHECK(retencao_ate>timestamp_utc),
  politica_retencao TEXT NOT NULL CHECK(politica_retencao='BCB_5_ANOS_IMUTAVEL'),
  http_status INTEGER NOT NULL CHECK(http_status BETWEEN 100 AND 599),
  documento_canonico_json TEXT NOT NULL CHECK(json_valid(documento_canonico_json)),
  hash_sha256 TEXT NOT NULL CHECK(length(hash_sha256)=64)
);
CREATE TRIGGER audit_sem_update BEFORE UPDATE ON audit_evidencias
BEGIN
  SELECT RAISE(ABORT,'audit_evidencias append-only: UPDATE proibido');
END;
CREATE TRIGGER audit_sem_delete BEFORE DELETE ON audit_evidencias
BEGIN
  SELECT RAISE(ABORT,'audit_evidencias append-only: DELETE proibido');
END;

CREATE INDEX ix_audit_correlacao ON audit_evidencias(correlation_id,sequencia);
CREATE INDEX ix_audit_conta_data ON audit_evidencias(sessao_id,conta_id,timestamp_utc);
CREATE INDEX ix_audit_retencao ON audit_evidencias(retencao_ate);
CREATE INDEX ix_pipeline_atual ON pipeline_execucoes(sessao_id,conta_id,revisao_dados,status);
CREATE INDEX ix_bronze_execucao ON datalake_bronze_raw(execucao_id);
CREATE INDEX ix_silver_competencia ON datalake_silver_dividas(execucao_id,competencia);
CREATE INDEX ix_trace_cursor ON trace_eventos(sessao_id,correlation_id,sequencia);
CREATE INDEX ix_ofertas_conta ON ofertas_eventos(sessao_id,conta_id,criada_em);
CREATE INDEX ix_contratos_conta ON contratos_credito(sessao_id,conta_id,status);
