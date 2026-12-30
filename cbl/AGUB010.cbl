       IDENTIFICATION DIVISION.
       PROGRAM-ID. AGUB010.
      *----------------------------------------------------------------*
      * CONTA DE AGUA - FATURAMENTO MENSAL                             *
      * LE AS LEITURAS DO MES, CALCULA E GRAVA AS FATURAS.             *
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT LEITURAS  ASSIGN TO LEITURAS
                  FILE STATUS IS WS-STATUS-LEI.
           SELECT REJEITOS  ASSIGN TO REJEITOS
                  FILE STATUS IS WS-STATUS-REJ.
       DATA DIVISION.
       FILE SECTION.
       FD  LEITURAS
           RECORDING MODE IS F.
           COPY AGULEIT.
       FD  REJEITOS
           RECORDING MODE IS F.
           COPY AGUREJE.
       WORKING-STORAGE SECTION.
       01  WS-CONTROLE.
           05  WS-STATUS-LEI           PIC X(02).
           05  WS-STATUS-REJ           PIC X(02).
           05  WS-FIM-EOF              PIC X(01)      VALUE 'N'.
           05  WS-REJEITADO            PIC X(01).
           05  WS-RETORNO              PIC 9(02)      VALUE ZERO.
       01  WS-CABECALHO.
           05  WS-REFERENCIA           PIC 9(06).
           05  WS-VENCIMENTO           PIC X(10).
           05  WS-DT-LEITURA           PIC X(10).
       01  WS-TOTAIS.
           05  WS-LIDOS                PIC 9(07)      VALUE ZERO.
           05  WS-FATURADOS            PIC 9(07)      VALUE ZERO.
           05  WS-REJEITADOS           PIC 9(07)      VALUE ZERO.
       01  WS-MEDIA                    PIC S9(9)      COMP.
       01  WS-REF-INICIAL              PIC S9(9)      COMP.
       01  WS-MENSAGEM                 PIC X(40).
       01  WS-SQLCODE-ED               PIC -(8)9.
           COPY AGUCALC.
           EXEC SQL INCLUDE SQLCA END-EXEC.
           EXEC SQL INCLUDE AGULIGA END-EXEC.
           EXEC SQL INCLUDE AGUFATU END-EXEC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           PERFORM 1000-INICIO
           PERFORM 2000-TRATAR-LEITURA
               UNTIL WS-FIM-EOF = 'S' OR LEI-E-TRAILER
           PERFORM 3000-FIM
           GOBACK.

       1000-INICIO.
           OPEN INPUT LEITURAS OUTPUT REJEITOS
           IF WS-STATUS-LEI NOT = '00' OR WS-STATUS-REJ NOT = '00'
              MOVE 'ERRO NA ABERTURA DOS ARQUIVOS' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           PERFORM 1100-LER
           IF WS-FIM-EOF = 'S' OR NOT LEI-E-CABECALHO
              MOVE 'ARQUIVO SEM CABECALHO' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           MOVE LEI-REFERENCIA TO WS-REFERENCIA
           MOVE LEI-VENCIMENTO TO WS-VENCIMENTO
           MOVE LEI-DT-LEITURA TO WS-DT-LEITURA
           PERFORM 1100-LER.

       1100-LER.
           READ LEITURAS
               AT END MOVE 'S' TO WS-FIM-EOF
           END-READ.

       2000-TRATAR-LEITURA.
           ADD 1 TO WS-LIDOS
           MOVE 'N' TO WS-REJEITADO
           PERFORM 2100-BUSCAR-LIGACAO
           IF WS-REJEITADO = 'N'
              PERFORM 2200-APURAR-CONSUMO
           END-IF
           IF WS-REJEITADO = 'N'
              PERFORM 2300-CALCULAR
           END-IF
           IF WS-REJEITADO = 'N'
              PERFORM 2400-GRAVAR-FATURA
           END-IF
           IF WS-REJEITADO = 'N'
              PERFORM 2500-ATUALIZAR-LIGACAO
              ADD 1 TO WS-FATURADOS
           END-IF
           PERFORM 1100-LER.

       2100-BUSCAR-LIGACAO.
           MOVE LEI-LIGACAO TO LIG-LIGACAO
           EXEC SQL
                SELECT CD_CATEGORIA, CD_SITUACAO, IN_ESGOTO,
                       NR_ULT_LEITURA
                  INTO :LIG-CATEGORIA, :LIG-SITUACAO, :LIG-ESGOTO,
                       :LIG-ULT-LEITURA
                  FROM AGU.AGU_LIGACAO
                 WHERE NR_LIGACAO = :LIG-LIGACAO
           END-EXEC
           EVALUATE SQLCODE
              WHEN 0
                 IF LIG-SITUACAO NOT = 'A'
                    MOVE 'LIGACAO NAO ESTA ATIVA' TO WS-MENSAGEM
                    PERFORM 2900-REJEITAR
                 END-IF
              WHEN 100
                 MOVE 'LIGACAO NAO CADASTRADA' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN OTHER
                 MOVE 'ERRO AO LER LIGACAO' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
           END-EVALUATE.

       2200-APURAR-CONSUMO.
           MOVE 'R' TO FAT-TIPO-LEITURA
           EVALUATE TRUE
              WHEN LEI-IMPEDIDA
                 PERFORM 2210-ESTIMAR
              WHEN LEI-TROCA
                 MOVE LEI-MEDIDOR TO FAT-CONSUMO
              WHEN LEI-MEDIDOR < LIG-ULT-LEITURA
                 MOVE 'LEITURA MENOR QUE A ANTERIOR' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN OTHER
                 COMPUTE FAT-CONSUMO =
                         LEI-MEDIDOR - LIG-ULT-LEITURA
           END-EVALUATE.

      * SEM ACESSO AO HIDROMETRO: USA A MEDIA DO QUE JA FOI FATURADO.
       2210-ESTIMAR.
           MOVE 'E' TO FAT-TIPO-LEITURA
           COMPUTE WS-REF-INICIAL = WS-REFERENCIA - 100
           EXEC SQL
                SELECT COALESCE(AVG(QT_CONSUMO), 0)
                  INTO :WS-MEDIA
                  FROM AGU.AGU_FATURA
                 WHERE NR_LIGACAO = :LIG-LIGACAO
                   AND IN_LEITURA = 'R'
                   AND AA_MM_REF >= :WS-REF-INICIAL
           END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO CALCULAR A MEDIA' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           IF WS-MEDIA = 0
              MOVE 10 TO FAT-CONSUMO
           ELSE
              MOVE WS-MEDIA TO FAT-CONSUMO
           END-IF.

       2300-CALCULAR.
           MOVE LIG-CATEGORIA TO CAL-CATEGORIA
           MOVE LIG-ESGOTO    TO CAL-TEM-ESGOTO
           MOVE FAT-CONSUMO   TO CAL-CONSUMO
           CALL 'AGUS020' USING AREA-CALCULO
           IF CAL-RETORNO NOT = 0
              MOVE 'CATEGORIA SEM TARIFA' TO WS-MENSAGEM
              PERFORM 2900-REJEITAR
           END-IF.

       2400-GRAVAR-FATURA.
           MOVE LIG-LIGACAO    TO FAT-LIGACAO
           MOVE WS-REFERENCIA  TO FAT-REFERENCIA
           MOVE WS-VENCIMENTO  TO FAT-VENCIMENTO
           MOVE CAL-VL-AGUA    TO FAT-VL-AGUA
           MOVE CAL-VL-ESGOTO  TO FAT-VL-ESGOTO
           MOVE CAL-VL-TOTAL   TO FAT-VL-TOTAL
           MOVE 'A'            TO FAT-SITUACAO
           EXEC SQL
                INSERT INTO AGU.AGU_FATURA
                     ( NR_LIGACAO, AA_MM_REF, DT_VENCIMENTO,
                       QT_CONSUMO, IN_LEITURA, VL_AGUA, VL_ESGOTO,
                       VL_MULTA, VL_JUROS, VL_TOTAL, CD_SITUACAO )
                VALUES
                     ( :FAT-LIGACAO, :FAT-REFERENCIA, :FAT-VENCIMENTO,
                       :FAT-CONSUMO, :FAT-TIPO-LEITURA, :FAT-VL-AGUA,
                       :FAT-VL-ESGOTO, 0, 0, :FAT-VL-TOTAL,
                       :FAT-SITUACAO )
           END-EXEC
           EVALUATE SQLCODE
              WHEN 0
                 CONTINUE
              WHEN -803
                 MOVE 'FATURA JA EMITIDA NA REFERENCIA' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN OTHER
                 MOVE 'ERRO AO GRAVAR FATURA' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
           END-EVALUATE.

       2500-ATUALIZAR-LIGACAO.
           IF NOT LEI-IMPEDIDA
              MOVE LEI-MEDIDOR   TO LIG-ULT-LEITURA
              MOVE WS-DT-LEITURA TO LIG-DT-LEITURA
              EXEC SQL
                   UPDATE AGU.AGU_LIGACAO
                      SET NR_ULT_LEITURA = :LIG-ULT-LEITURA,
                          DT_ULT_LEITURA = :LIG-DT-LEITURA
                    WHERE NR_LIGACAO = :LIG-LIGACAO
              END-EXEC
              IF SQLCODE NOT = 0
                 MOVE 'ERRO AO ATUALIZAR LIGACAO' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
              END-IF
           END-IF.

       2900-REJEITAR.
           MOVE 'S' TO WS-REJEITADO
           ADD 1 TO WS-REJEITADOS
           MOVE SPACES        TO REG-REJEITO
           MOVE 'AGUB010'     TO REJ-PROGRAMA
           MOVE LEI-LIGACAO   TO REJ-LIGACAO
           MOVE WS-REFERENCIA TO REJ-REFERENCIA
           MOVE WS-MENSAGEM   TO REJ-MENSAGEM
           WRITE REG-REJEITO.

       3000-FIM.
           IF WS-FIM-EOF = 'S'
              DISPLAY 'AGUB010 ARQUIVO SEM TRAILER'
              MOVE 8 TO WS-RETORNO
           ELSE
              IF LEI-QTDE NOT = WS-LIDOS
                 DISPLAY 'AGUB010 QUANTIDADE DIFERENTE DO TRAILER'
                 MOVE 4 TO WS-RETORNO
              END-IF
           END-IF
           EXEC SQL COMMIT END-EXEC
           CLOSE LEITURAS REJEITOS
           DISPLAY 'AGUB010 LIDOS      ' WS-LIDOS
           DISPLAY 'AGUB010 FATURADOS  ' WS-FATURADOS
           DISPLAY 'AGUB010 REJEITADOS ' WS-REJEITADOS
           MOVE WS-RETORNO TO RETURN-CODE.

       9000-ABORTAR.
           MOVE SQLCODE TO WS-SQLCODE-ED
           DISPLAY 'AGUB010 ' WS-MENSAGEM ' SQLCODE ' WS-SQLCODE-ED
           EXEC SQL ROLLBACK END-EXEC
           MOVE 16 TO RETURN-CODE
           STOP RUN.
