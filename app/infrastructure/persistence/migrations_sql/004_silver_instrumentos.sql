-- CHG-23: Silver admite instrumento cartão sem registrá-lo como empréstimo.
-- Preserva linhas, identidades, linhagem e restrições financeiras históricas.
CREATE TEMP TABLE silver_preservada AS SELECT * FROM datalake_silver_dividas;
CREATE TEMP TABLE linhagem_preservada AS SELECT * FROM silver_linhagem_bronze;
DROP TABLE silver_linhagem_bronze;
DROP TABLE datalake_silver_dividas;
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
  UNIQUE(execucao_id,chave_canonica,competencia)
);
CREATE TABLE silver_linhagem_bronze (
  silver_id TEXT NOT NULL REFERENCES datalake_silver_dividas(silver_id),
  bronze_id TEXT NOT NULL REFERENCES datalake_bronze_raw(bronze_id),
  caminho_json TEXT NOT NULL,
  PRIMARY KEY(silver_id,bronze_id,caminho_json)
);
INSERT INTO datalake_silver_dividas SELECT * FROM silver_preservada;
INSERT INTO silver_linhagem_bronze SELECT * FROM linhagem_preservada;
DROP TABLE silver_preservada;
DROP TABLE linhagem_preservada;
CREATE INDEX ix_silver_competencia ON datalake_silver_dividas(execucao_id,competencia);
