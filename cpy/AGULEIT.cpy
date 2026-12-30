      *----------------------------------------------------------------*
      * AGULEIT - ARQUIVO DE LEITURAS DO MES (80 BYTES)                *
      *----------------------------------------------------------------*
       01  REG-LEITURA.
           05  LEI-TIPO                PIC X(01).
               88  LEI-E-CABECALHO     VALUE '1'.
               88  LEI-E-DETALHE       VALUE '2'.
               88  LEI-E-TRAILER       VALUE '9'.
           05  LEI-DADOS               PIC X(79).
           05  LEI-CABECALHO REDEFINES LEI-DADOS.
               10  LEI-REFERENCIA      PIC 9(06).
               10  LEI-VENCIMENTO      PIC X(10).
               10  LEI-DT-LEITURA      PIC X(10).
               10  FILLER              PIC X(53).
           05  LEI-DETALHE REDEFINES LEI-DADOS.
               10  LEI-LIGACAO         PIC 9(09).
               10  LEI-MEDIDOR         PIC 9(07).
               10  LEI-OCORRENCIA      PIC X(01).
                   88  LEI-NORMAL      VALUE ' '.
                   88  LEI-TROCA       VALUE 'T'.
                   88  LEI-IMPEDIDA    VALUE 'I'.
               10  FILLER              PIC X(62).
           05  LEI-TRAILER REDEFINES LEI-DADOS.
               10  LEI-QTDE            PIC 9(07).
               10  FILLER              PIC X(72).
