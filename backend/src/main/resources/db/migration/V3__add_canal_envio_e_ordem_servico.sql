-- O canal não era guardado: faturas anteriores ficam como correio.
ALTER TABLE fatura ADD COLUMN canal_envio VARCHAR(10) DEFAULT 'CORREIO' NOT NULL;

ALTER TABLE fatura ALTER COLUMN canal_envio DROP DEFAULT;

ALTER TABLE fatura ADD CONSTRAINT ck_fatura_canal_envio
    CHECK (canal_envio IN ('CORREIO', 'EMAIL'));

CREATE TABLE ordem_servico (
    id UUID PRIMARY KEY,
    ligacao_id BIGINT NOT NULL,
    tipo VARCHAR(10) NOT NULL,
    situacao VARCHAR(10) NOT NULL,
    data_solicitacao DATE NOT NULL,
    CONSTRAINT fk_ordem_servico_ligacao FOREIGN KEY (ligacao_id) REFERENCES ligacao (id),
    CONSTRAINT ck_ordem_servico_tipo CHECK (tipo IN ('CORTE')),
    CONSTRAINT ck_ordem_servico_situacao CHECK (situacao IN ('PENDENTE'))
);

CREATE INDEX ix_ordem_servico_situacao ON ordem_servico (situacao, data_solicitacao);
