-- Conta de Agua: tabelas DB2 do sistema atual
CREATE TABLE AGU.AGU_LIGACAO
( NR_LIGACAO      INTEGER      NOT NULL,
  NM_CLIENTE      CHAR(40)     NOT NULL,
  CD_CATEGORIA    CHAR(1)      NOT NULL,  -- R residencial, S social, C comercial
  CD_SITUACAO     CHAR(1)      NOT NULL,  -- A ativa, C cortada, E encerrada
  IN_ESGOTO       CHAR(1)      NOT NULL,  -- S ou N
  NR_ULT_LEITURA  INTEGER      NOT NULL,
  DT_ULT_LEITURA  DATE         NOT NULL,
  PRIMARY KEY (NR_LIGACAO)
);

CREATE TABLE AGU.AGU_FATURA
( NR_LIGACAO      INTEGER      NOT NULL,
  AA_MM_REF       INTEGER      NOT NULL,  -- AAAAMM
  DT_VENCIMENTO   DATE         NOT NULL,
  QT_CONSUMO      INTEGER      NOT NULL,  -- metros cubicos
  IN_LEITURA      CHAR(1)      NOT NULL,  -- R real, E estimada
  VL_AGUA         DECIMAL(9,2) NOT NULL,
  VL_ESGOTO       DECIMAL(9,2) NOT NULL,
  VL_MULTA        DECIMAL(9,2) NOT NULL,
  VL_JUROS        DECIMAL(9,2) NOT NULL,
  VL_TOTAL        DECIMAL(9,2) NOT NULL,
  CD_SITUACAO     CHAR(1)      NOT NULL,  -- A aberta, V vencida, P paga
  DT_PAGAMENTO    DATE,
  VL_PAGO         DECIMAL(9,2),
  PRIMARY KEY (NR_LIGACAO, AA_MM_REF)
);
