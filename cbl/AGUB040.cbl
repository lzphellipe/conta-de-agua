       IDENTIFICATION DIVISION.
       PROGRAM-ID. AGUB040.
      *----------------------------------------------------------------*
      * CONTA DE AGUA - BAIXA DE PAGAMENTOS E RELIGACAO                *
      * LE OS PAGAMENTOS ENVIADOS PELO BANCO E BAIXA AS FATURAS.       *
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT PAGTOS    ASSIGN TO PAGTOS
                  FILE STATUS IS WS-STATUS-PAG.
           SELECT REJEITOS  ASSIGN TO REJEITOS
                  FILE STATUS IS WS-STATUS-REJ.
       DATA DIVISION.
       FILE SECTION.
       FD  PAGTOS
           RECORDING MODE IS F.
           COPY AGUPAGT.
       FD  REJEITOS
           RECORDING MODE IS F.
           COPY AGUREJE.
       WORKING-STORAGE SECTION.
       01  WS-CONTROLE.
           05  WS-STATUS-PAG           PIC X(02).
           05  WS-STATUS-REJ           PIC X(02).
           05  WS-FIM-EOF              PIC X(01)      VALUE 'N'.
       01  WS-TOTAIS.
           05  WS-BAIXADOS             PIC 9(07)      VALUE ZERO.
           05  WS-REJEITADOS           PIC 9(07)      VALUE ZERO.
       01  WS-QT-VENCIDAS              PIC S9(9)      COMP.
       01  WS-MENSAGEM                 PIC X(40).
       01  WS-SQLCODE-ED               PIC -(8)9.
           EXEC SQL INCLUDE SQLCA END-EXEC.
           EXEC SQL INCLUDE AGUFATU END-EXEC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT PAGTOS OUTPUT REJEITOS
           IF WS-STATUS-PAG NOT = '00' OR WS-STATUS-REJ NOT = '00'
              MOVE 'ERRO NA ABERTURA DOS ARQUIVOS' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           PERFORM 1000-LER
           PERFORM 2000-TRATAR-PAGAMENTO UNTIL WS-FIM-EOF = 'S'
           EXEC SQL COMMIT END-EXEC
           CLOSE PAGTOS REJEITOS
           DISPLAY 'AGUB040 BAIXADOS   ' WS-BAIXADOS
           DISPLAY 'AGUB040 REJEITADOS ' WS-REJEITADOS
           GOBACK.

       1000-LER.
           READ PAGTOS
               AT END MOVE 'S' TO WS-FIM-EOF
           END-READ.

       2000-TRATAR-PAGAMENTO.
           MOVE PAG-LIGACAO    TO FAT-LIGACAO
           MOVE PAG-REFERENCIA TO FAT-REFERENCIA
           EXEC SQL
                SELECT CD_SITUACAO, VL_TOTAL
                  INTO :FAT-SITUACAO, :FAT-VL-TOTAL
                  FROM AGU.AGU_FATURA
                 WHERE NR_LIGACAO = :FAT-LIGACAO
                   AND AA_MM_REF = :FAT-REFERENCIA
           END-EXEC
           EVALUATE TRUE
              WHEN SQLCODE = 100
                 MOVE 'FATURA NAO ENCONTRADA' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN SQLCODE NOT = 0
                 MOVE 'ERRO AO LER FATURA' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
              WHEN FAT-SITUACAO = 'P'
                 MOVE 'PAGAMENTO EM DUPLICIDADE' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN PAG-VALOR < FAT-VL-TOTAL
                 MOVE 'VALOR MENOR QUE O DEVIDO' TO WS-MENSAGEM
                 PERFORM 2900-REJEITAR
              WHEN OTHER
                 PERFORM 2100-BAIXAR
                 PERFORM 2200-RELIGAR
           END-EVALUATE
           PERFORM 1000-LER.

       2100-BAIXAR.
           MOVE 'P'       TO FAT-SITUACAO
           MOVE PAG-DATA  TO FAT-DT-PAGAMENTO
           MOVE PAG-VALOR TO FAT-VL-PAGO
           EXEC SQL
                UPDATE AGU.AGU_FATURA
                   SET CD_SITUACAO = :FAT-SITUACAO,
                       DT_PAGAMENTO = :FAT-DT-PAGAMENTO,
                       VL_PAGO = :FAT-VL-PAGO
                 WHERE NR_LIGACAO = :FAT-LIGACAO
                   AND AA_MM_REF = :FAT-REFERENCIA
           END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO BAIXAR FATURA' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           ADD 1 TO WS-BAIXADOS.

      * LIGACAO CORTADA VOLTA A FICAR ATIVA QUANDO NAO DEVE MAIS NADA.
       2200-RELIGAR.
           EXEC SQL
                SELECT COUNT(*)
                  INTO :WS-QT-VENCIDAS
                  FROM AGU.AGU_FATURA
                 WHERE NR_LIGACAO = :FAT-LIGACAO
                   AND CD_SITUACAO = 'V'
           END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO CONTAR FATURAS VENCIDAS' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           IF WS-QT-VENCIDAS = 0
              EXEC SQL
                   UPDATE AGU.AGU_LIGACAO
                      SET CD_SITUACAO = 'A'
                    WHERE NR_LIGACAO = :FAT-LIGACAO
                      AND CD_SITUACAO = 'C'
              END-EXEC
              IF SQLCODE NOT = 0 AND SQLCODE NOT = 100
                 MOVE 'ERRO AO RELIGAR' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
              END-IF
           END-IF.

       2900-REJEITAR.
           ADD 1 TO WS-REJEITADOS
           MOVE SPACES         TO REG-REJEITO
           MOVE 'AGUB040'      TO REJ-PROGRAMA
           MOVE PAG-LIGACAO    TO REJ-LIGACAO
           MOVE PAG-REFERENCIA TO REJ-REFERENCIA
           MOVE WS-MENSAGEM    TO REJ-MENSAGEM
           WRITE REG-REJEITO.

       9000-ABORTAR.
           MOVE SQLCODE TO WS-SQLCODE-ED
           DISPLAY 'AGUB040 ' WS-MENSAGEM ' SQLCODE ' WS-SQLCODE-ED
           EXEC SQL ROLLBACK END-EXEC
           MOVE 16 TO RETURN-CODE
           STOP RUN.
