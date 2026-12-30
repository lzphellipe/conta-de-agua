      *----------------------------------------------------------------*
      * DCLGEN TABLE(AGU.AGU_FATURA)                                   *
      *----------------------------------------------------------------*
           EXEC SQL DECLARE AGU.AGU_FATURA TABLE
           ( NR_LIGACAO           INTEGER NOT NULL,
             AA_MM_REF            INTEGER NOT NULL,
             DT_VENCIMENTO        DATE NOT NULL,
             QT_CONSUMO           INTEGER NOT NULL,
             IN_LEITURA           CHAR(1) NOT NULL,
             VL_AGUA              DECIMAL(9,2) NOT NULL,
             VL_ESGOTO            DECIMAL(9,2) NOT NULL,
             VL_MULTA             DECIMAL(9,2) NOT NULL,
             VL_JUROS             DECIMAL(9,2) NOT NULL,
             VL_TOTAL             DECIMAL(9,2) NOT NULL,
             CD_SITUACAO          CHAR(1) NOT NULL,
             DT_PAGAMENTO         DATE,
             VL_PAGO              DECIMAL(9,2)
           ) END-EXEC.
       01  DCL-FATURA.
           10  FAT-LIGACAO             PIC S9(9)      COMP.
           10  FAT-REFERENCIA          PIC S9(9)      COMP.
           10  FAT-VENCIMENTO          PIC X(10).
           10  FAT-CONSUMO             PIC S9(9)      COMP.
           10  FAT-TIPO-LEITURA        PIC X(01).
           10  FAT-VL-AGUA             PIC S9(7)V99   COMP-3.
           10  FAT-VL-ESGOTO           PIC S9(7)V99   COMP-3.
           10  FAT-VL-MULTA            PIC S9(7)V99   COMP-3.
           10  FAT-VL-JUROS            PIC S9(7)V99   COMP-3.
           10  FAT-VL-TOTAL            PIC S9(7)V99   COMP-3.
           10  FAT-SITUACAO            PIC X(01).
           10  FAT-DT-PAGAMENTO        PIC X(10).
           10  FAT-VL-PAGO             PIC S9(7)V99   COMP-3.
