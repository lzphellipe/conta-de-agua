-- Modelo de dados do sistema novo (ficticio), usado na etapa 4
CREATE TABLE ligacao (
  id               BIGINT        NOT NULL PRIMARY KEY,
  nome_cliente     VARCHAR(80)   NOT NULL,
  categoria        VARCHAR(12)   NOT NULL,
  situacao         VARCHAR(12)   NOT NULL,
  possui_esgoto    BOOLEAN       NOT NULL,
  ultima_leitura   INTEGER       NOT NULL,
  data_leitura     DATE          NOT NULL
);

CREATE TABLE fatura (
  id               BIGINT        NOT NULL PRIMARY KEY,
  ligacao_id       BIGINT        NOT NULL,
  referencia       CHAR(7)       NOT NULL,
  vencimento       DATE          NOT NULL,
  consumo_m3       INTEGER       NOT NULL,
  valor_agua       NUMERIC(11,2) NOT NULL,
  valor_esgoto     NUMERIC(11,2) NOT NULL,
  valor_multa      NUMERIC(11,2) NOT NULL,
  valor_juros      NUMERIC(11,2) NOT NULL,
  valor_total      NUMERIC(11,2) NOT NULL,
  situacao         VARCHAR(12)   NOT NULL,
  data_pagamento   DATE,
  valor_pago       NUMERIC(11,2),
  canal_envio      VARCHAR(10)   NOT NULL
);
