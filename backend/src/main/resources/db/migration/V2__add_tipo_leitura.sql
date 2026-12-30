-- Faturas anteriores contavam todas como leitura real.
ALTER TABLE fatura ADD COLUMN tipo_leitura VARCHAR(10) DEFAULT 'REAL' NOT NULL;

ALTER TABLE fatura ALTER COLUMN tipo_leitura DROP DEFAULT;

ALTER TABLE fatura ADD CONSTRAINT ck_fatura_tipo_leitura
    CHECK (tipo_leitura IN ('REAL', 'ESTIMADA'));
