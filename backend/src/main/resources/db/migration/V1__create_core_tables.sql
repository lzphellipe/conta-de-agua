CREATE TABLE ligacao (
    id BIGINT PRIMARY KEY,
    nome_cliente VARCHAR(40) NOT NULL,
    categoria VARCHAR(20) NOT NULL,
    situacao VARCHAR(20) NOT NULL,
    possui_esgoto BOOLEAN NOT NULL,
    ultima_leitura INTEGER NOT NULL,
    data_leitura DATE NOT NULL,
    CONSTRAINT ck_ligacao_categoria
        CHECK (categoria IN ('RESIDENCIAL', 'SOCIAL', 'COMERCIAL')),
    CONSTRAINT ck_ligacao_situacao
        CHECK (situacao IN ('ATIVA', 'CORTADA', 'ENCERRADA'))
);

CREATE TABLE fatura (
    id UUID PRIMARY KEY,
    ligacao_id BIGINT NOT NULL,
    referencia VARCHAR(7) NOT NULL,
    vencimento DATE NOT NULL,
    consumo_m3 INTEGER NOT NULL,
    valor_agua NUMERIC(9, 2) NOT NULL,
    valor_esgoto NUMERIC(9, 2) NOT NULL,
    valor_multa NUMERIC(9, 2) NOT NULL,
    valor_juros NUMERIC(9, 2) NOT NULL,
    valor_total NUMERIC(9, 2) NOT NULL,
    situacao VARCHAR(10) NOT NULL,
    data_pagamento DATE,
    valor_pago NUMERIC(9, 2),
    CONSTRAINT fk_fatura_ligacao FOREIGN KEY (ligacao_id) REFERENCES ligacao (id),
    CONSTRAINT uk_fatura_ligacao_referencia UNIQUE (ligacao_id, referencia),
    CONSTRAINT ck_fatura_situacao CHECK (situacao IN ('ABERTA', 'VENCIDA', 'PAGA'))
);

CREATE INDEX ix_fatura_situacao_vencimento ON fatura (situacao, vencimento);
