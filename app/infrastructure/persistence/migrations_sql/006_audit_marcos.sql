-- O documento original permanece imutável; novos fatos acrescentam marcos vinculados.
CREATE TABLE audit_marcos_retencao (
  marco_id TEXT PRIMARY KEY,
  evidencia_id TEXT NOT NULL REFERENCES audit_evidencias(evidencia_id),
  fundamento TEXT NOT NULL,
  tipo_marco TEXT NOT NULL,
  procedimento_id TEXT NOT NULL,
  marco_utc TEXT NOT NULL,
  retencao_minima_ate TEXT NOT NULL,
  timestamp_utc TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL,
  UNIQUE(evidencia_id, fundamento, tipo_marco, procedimento_id)
);
CREATE INDEX ix_audit_marcos_evidencia ON audit_marcos_retencao(evidencia_id, fundamento, marco_utc);
CREATE TRIGGER audit_marcos_no_update BEFORE UPDATE ON audit_marcos_retencao
BEGIN SELECT RAISE(ABORT, 'marcos de retencao sao imutaveis'); END;
CREATE TRIGGER audit_marcos_no_delete BEFORE DELETE ON audit_marcos_retencao
BEGIN SELECT RAISE(ABORT, 'marcos de retencao sao imutaveis'); END;
