       IDENTIFICATION DIVISION.
       PROGRAM-ID. AGUS020.
      *----------------------------------------------------------------*
      * CONTA DE AGUA - CALCULO DO VALOR DA FATURA                     *
      * ROTINA CHAMADA PELO FATURAMENTO.                               *
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
           COPY AGUTARI.
       01  WS-EXCEDENTE                PIC S9(07)     COMP-3.
       LINKAGE SECTION.
           COPY AGUCALC.
       PROCEDURE DIVISION USING AREA-CALCULO.
       0000-PRINCIPAL.
           MOVE ZERO TO CAL-VL-AGUA CAL-VL-ESGOTO CAL-VL-TOTAL
                        CAL-RETORNO
           EVALUATE TRUE
              WHEN CAL-RESIDENCIAL
              WHEN CAL-SOCIAL
                 PERFORM 1000-RESIDENCIAL
              WHEN CAL-COMERCIAL
                 PERFORM 2000-COMERCIAL
              WHEN OTHER
                 MOVE 8 TO CAL-RETORNO
           END-EVALUATE
           IF CAL-RETORNO = 0
              PERFORM 3000-TOTALIZAR
           END-IF
           GOBACK.

       1000-RESIDENCIAL.
           MOVE TAR-RES-MINIMO TO CAL-VL-AGUA
           IF CAL-CONSUMO > TAR-FAIXA-MEDIA
              COMPUTE WS-EXCEDENTE = CAL-CONSUMO - TAR-FAIXA-MEDIA
              COMPUTE CAL-VL-AGUA = CAL-VL-AGUA
                    + (TAR-FAIXA-MEDIA - TAR-FAIXA-MINIMA)
                    * TAR-RES-MEDIA
                    + WS-EXCEDENTE * TAR-RES-ALTA
           ELSE
              IF CAL-CONSUMO > TAR-FAIXA-MINIMA
                 COMPUTE WS-EXCEDENTE = CAL-CONSUMO - TAR-FAIXA-MINIMA
                 COMPUTE CAL-VL-AGUA = CAL-VL-AGUA
                       + WS-EXCEDENTE * TAR-RES-MEDIA
              END-IF
           END-IF
           IF CAL-SOCIAL AND CAL-CONSUMO NOT > TAR-FAIXA-MEDIA
              COMPUTE CAL-VL-AGUA = CAL-VL-AGUA * TAR-DESC-SOCIAL
           END-IF.

       2000-COMERCIAL.
           MOVE TAR-COM-MINIMO TO CAL-VL-AGUA
           IF CAL-CONSUMO > TAR-FAIXA-MINIMA
              COMPUTE WS-EXCEDENTE = CAL-CONSUMO - TAR-FAIXA-MINIMA
              COMPUTE CAL-VL-AGUA = CAL-VL-AGUA
                    + WS-EXCEDENTE * TAR-COM-EXCEDENTE
           END-IF.

       3000-TOTALIZAR.
           IF CAL-TEM-ESGOTO = 'S'
              COMPUTE CAL-VL-ESGOTO ROUNDED =
                      CAL-VL-AGUA * TAR-PERC-ESGOTO
           END-IF
           COMPUTE CAL-VL-TOTAL = CAL-VL-AGUA + CAL-VL-ESGOTO.
