       IDENTIFICATION DIVISION.
       PROGRAM-ID. AGUB030.
      *----------------------------------------------------------------*
      * CONTA DE AGUA - ENCARGOS POR ATRASO E CORTE                    *
      * RODA TODO DIA, DEPOIS DA BAIXA DE PAGAMENTOS (AGUB040).        *
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-DATA-PROC                PIC X(10).
       01  WS-FIM-EOF                  PIC X(01)      VALUE 'N'.
       01  WS-DIAS                     PIC S9(9)      COMP.
       01  WS-QT-VENCIDAS              PIC S9(9)      COMP.
       01  WS-BASE                     PIC S9(7)V99   COMP-3.
       01  WS-TOTAIS.
           05  WS-ATUALIZADAS          PIC 9(07)      VALUE ZERO.
           05  WS-CORTES               PIC 9(07)      VALUE ZERO.
       01  WS-MENSAGEM                 PIC X(40).
       01  WS-SQLCODE-ED               PIC -(8)9.
           EXEC SQL INCLUDE SQLCA END-EXEC.
           EXEC SQL INCLUDE AGULIGA END-EXEC.
           EXEC SQL INCLUDE AGUFATU END-EXEC.
           EXEC SQL
                DECLARE C-VENCIDAS CURSOR FOR
                SELECT NR_LIGACAO, AA_MM_REF, VL_AGUA, VL_ESGOTO,
                       VL_MULTA, CD_SITUACAO,
                       DAYS(:WS-DATA-PROC) - DAYS(DT_VENCIMENTO)
                  FROM AGU.AGU_FATURA
                 WHERE CD_SITUACAO IN ('A', 'V')
                   AND DT_VENCIMENTO < :WS-DATA-PROC
                 ORDER BY NR_LIGACAO, AA_MM_REF
           END-EXEC.
           EXEC SQL
                DECLARE C-CORTE CURSOR FOR
                SELECT F.NR_LIGACAO, COUNT(*)
                  FROM AGU.AGU_FATURA F, AGU.AGU_LIGACAO L
                 WHERE F.NR_LIGACAO = L.NR_LIGACAO
                   AND F.CD_SITUACAO = 'V'
                   AND DAYS(:WS-DATA-PROC) - DAYS(F.DT_VENCIMENTO) > 30
                   AND L.CD_SITUACAO = 'A'
                   AND L.CD_CATEGORIA <> 'S'
                 GROUP BY F.NR_LIGACAO
                HAVING COUNT(*) >= 2
           END-EXEC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           ACCEPT WS-DATA-PROC FROM SYSIN
           IF WS-DATA-PROC = SPACES
              MOVE 'DATA DE PROCESSAMENTO NAO INFORMADA' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           PERFORM 1000-ENCARGOS
           PERFORM 2000-CORTES
           EXEC SQL COMMIT END-EXEC
           DISPLAY 'AGUB030 FATURAS ATUALIZADAS ' WS-ATUALIZADAS
           DISPLAY 'AGUB030 LIGACOES CORTADAS   ' WS-CORTES
           GOBACK.

       1000-ENCARGOS.
           EXEC SQL OPEN C-VENCIDAS END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO ABRIR FATURAS VENCIDAS' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           PERFORM 1100-LER-VENCIDA
           PERFORM UNTIL WS-FIM-EOF = 'S'
              PERFORM 1200-ATUALIZAR-FATURA
              PERFORM 1100-LER-VENCIDA
           END-PERFORM
           EXEC SQL CLOSE C-VENCIDAS END-EXEC.

       1100-LER-VENCIDA.
           EXEC SQL
                FETCH C-VENCIDAS
                 INTO :FAT-LIGACAO, :FAT-REFERENCIA, :FAT-VL-AGUA,
                      :FAT-VL-ESGOTO, :FAT-VL-MULTA, :FAT-SITUACAO,
                      :WS-DIAS
           END-EXEC
           EVALUATE SQLCODE
              WHEN 0
                 CONTINUE
              WHEN 100
                 MOVE 'S' TO WS-FIM-EOF
              WHEN OTHER
                 MOVE 'ERRO AO LER FATURAS VENCIDAS' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
           END-EVALUATE.

      * MULTA DE 2 POR CENTO UMA VEZ SO. JUROS DE 0,033 POR CENTO/DIA.
       1200-ATUALIZAR-FATURA.
           COMPUTE WS-BASE = FAT-VL-AGUA + FAT-VL-ESGOTO
           IF FAT-SITUACAO = 'A'
              COMPUTE FAT-VL-MULTA ROUNDED = WS-BASE * 0.02
           END-IF
           COMPUTE FAT-VL-JUROS = WS-BASE * 0.00033 * WS-DIAS
           COMPUTE FAT-VL-TOTAL =
                   WS-BASE + FAT-VL-MULTA + FAT-VL-JUROS
           MOVE 'V' TO FAT-SITUACAO
           EXEC SQL
                UPDATE AGU.AGU_FATURA
                   SET VL_MULTA = :FAT-VL-MULTA,
                       VL_JUROS = :FAT-VL-JUROS,
                       VL_TOTAL = :FAT-VL-TOTAL,
                       CD_SITUACAO = :FAT-SITUACAO
                 WHERE NR_LIGACAO = :FAT-LIGACAO
                   AND AA_MM_REF = :FAT-REFERENCIA
           END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO ATUALIZAR FATURA' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           ADD 1 TO WS-ATUALIZADAS.

       2000-CORTES.
           MOVE 'N' TO WS-FIM-EOF
           EXEC SQL OPEN C-CORTE END-EXEC
           IF SQLCODE NOT = 0
              MOVE 'ERRO AO ABRIR LIGACOES PARA CORTE' TO WS-MENSAGEM
              PERFORM 9000-ABORTAR
           END-IF
           PERFORM 2100-LER-CORTE
           PERFORM UNTIL WS-FIM-EOF = 'S'
              PERFORM 2200-CORTAR
              PERFORM 2100-LER-CORTE
           END-PERFORM
           EXEC SQL CLOSE C-CORTE END-EXEC.

       2100-LER-CORTE.
           EXEC SQL
                FETCH C-CORTE INTO :LIG-LIGACAO, :WS-QT-VENCIDAS
           END-EXEC
           EVALUATE SQLCODE
              WHEN 0
                 CONTINUE
              WHEN 100
                 MOVE 'S' TO WS-FIM-EOF
              WHEN OTHER
                 MOVE 'ERRO AO LER LIGACOES PARA CORTE' TO WS-MENSAGEM
                 PERFORM 9000-ABORTAR
           END-EVALUATE.

      * AGUX900 E DA AREA DE CAMPO: GERA A ORDEM DE SERVICO DO CORTE.
       2200-CORTAR.
           EXEC SQL
                UPDATE AGU.AGU_LIGACAO
                   SET CD_SITUACAO = 'C'
                 WHERE NR_LIGACAO = :LIG-LIGACAO
           END-EXEC
           CALL 'AGUX900' USING LIG-LIGACAO WS-DATA-PROC
           ADD 1 TO WS-CORTES.

       9000-ABORTAR.
           MOVE SQLCODE TO WS-SQLCODE-ED
           DISPLAY 'AGUB030 ' WS-MENSAGEM ' SQLCODE ' WS-SQLCODE-ED
           EXEC SQL ROLLBACK END-EXEC
           MOVE 16 TO RETURN-CODE
           STOP RUN.
