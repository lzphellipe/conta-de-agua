      *----------------------------------------------------------------*
      * AGUCALC - AREA DE COMUNICACAO COM A ROTINA AGUS020             *
      *----------------------------------------------------------------*
       01  AREA-CALCULO.
           05  CAL-ENTRADA.
               10  CAL-CATEGORIA       PIC X(01).
                   88  CAL-RESIDENCIAL VALUE 'R'.
                   88  CAL-SOCIAL      VALUE 'S'.
                   88  CAL-COMERCIAL   VALUE 'C'.
               10  CAL-TEM-ESGOTO      PIC X(01).
               10  CAL-CONSUMO         PIC S9(07)     COMP-3.
           05  CAL-SAIDA.
               10  CAL-VL-AGUA         PIC S9(07)V99  COMP-3.
               10  CAL-VL-ESGOTO       PIC S9(07)V99  COMP-3.
               10  CAL-VL-TOTAL        PIC S9(07)V99  COMP-3.
               10  CAL-RETORNO         PIC 9(02).
