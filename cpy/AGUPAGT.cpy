      *----------------------------------------------------------------*
      * AGUPAGT - PAGAMENTOS RECEBIDOS DO BANCO (80 BYTES)             *
      *----------------------------------------------------------------*
       01  REG-PAGAMENTO.
           05  PAG-LIGACAO             PIC 9(09).
           05  PAG-REFERENCIA          PIC 9(06).
           05  PAG-VALOR               PIC 9(09)V99.
           05  PAG-DATA                PIC X(10).
           05  FILLER                  PIC X(44).
