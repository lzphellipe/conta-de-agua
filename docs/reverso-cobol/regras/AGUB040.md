# Regras — AGUB040

## RN-AGUB040-001 — Encerrar o programa se um arquivo não abrir
- **Tipo:** mensagem
- **Regra:** Se a abertura de `PAGTOS` ou `REJEITOS` não retornar status `'00'`, o programa define a mensagem `ERRO NA ABERTURA DOS ARQUIVOS` e chama `9000-ABORTAR`. O parágrafo executa `STOP RUN`, encerrando o programa sem seguir para `1000-LER` nem para o laço principal.
- **Condições:** Basta que um dos dois status seja diferente de `'00'`.
- **Exceções:** Nenhuma encontrada.
- **Fonte:** `cbl/AGUB040.cbl:37-43`
- **Trecho:** `OPEN INPUT PAGTOS OUTPUT REJEITOS ... IF WS-STATUS-PAG NOT = '00' OR WS-STATUS-REJ NOT = '00'`
- **Fonte:** `cbl/AGUB040.cbl:137-142`
- **Trecho:** `9000-ABORTAR. ... EXEC SQL ROLLBACK END-EXEC ... MOVE 16 TO RETURN-CODE ... STOP RUN.`
- **Fatos:** COND-AGUB040-38, MSG-AGUB040-39
- **Confiança:** alta

## RN-AGUB040-002 — Aplicar as condições de aceitação na ordem do código
- **Tipo:** elegibilidade
- **Regra:** Para cada pagamento, o programa procura a fatura pela ligação e referência. Se a consulta não encontrar linha (`SQLCODE = 100`), rejeita com `FATURA NAO ENCONTRADA`; se retornar outro código diferente de zero, chama `9000-ABORTAR`, que executa `STOP RUN` e encerra o programa com `ERRO AO LER FATURA`. Com consulta bem-sucedida, rejeita primeiro fatura já na situação `'P'` com `PAGAMENTO EM DUPLICIDADE`, e depois pagamento menor que o total com `VALOR MENOR QUE O DEVIDO`. Apenas os demais casos seguem para a baixa e a tentativa de religação.
- **Condições:** As condições são avaliadas na ordem acima; o teste de situação `'P'` precede o teste `PAG-VALOR < FAT-VL-TOTAL`.
- **Exceções:** O erro de consulta encerra o programa após o `ROLLBACK` e a atribuição de `RETURN-CODE` 16. As demais rejeições são gravadas em `REJEITOS` conforme RN-AGUB040-003.
- **Fonte:** `cbl/AGUB040.cbl:56-83`
- **Trecho:** `SELECT CD_SITUACAO, VL_TOTAL ... WHERE NR_LIGACAO = :FAT-LIGACAO AND AA_MM_REF = :FAT-REFERENCIA ... WHEN SQLCODE = 100 ... WHEN SQLCODE NOT = 0 ... WHEN FAT-SITUACAO = 'P' ... WHEN PAG-VALOR < FAT-VL-TOTAL ... WHEN OTHER`
- **Fonte:** `cbl/AGUB040.cbl:137-142`
- **Trecho:** `9000-ABORTAR. ... EXEC SQL ROLLBACK END-EXEC ... MOVE 16 TO RETURN-CODE ... STOP RUN.`
- **Fatos:** SQL-AGUB040-58, MSG-AGUB040-67, MSG-AGUB040-70, COND-AGUB040-72, MSG-AGUB040-73, COND-AGUB040-75, MSG-AGUB040-76, COND-AGUB040-78
- **Confiança:** alta

## RN-AGUB040-003 — Gravar no arquivo os pagamentos rejeitados
- **Tipo:** persistência
- **Regra:** Ao rejeitar um pagamento, o programa incrementa o contador de rejeitados, prepara um registro de `REJEITOS` inicialmente limpo, preenche o programa com `AGUB040`, a ligação e a referência do pagamento e a mensagem que motivou a rejeição, e tenta gravá-lo.
- **Condições:** É chamado pelos caminhos de rejeição da RN-AGUB040-002.
- **Exceções:** O programa não verifica o status do `WRITE` nem trata explicitamente falha de gravação; portanto, o código não garante que o registro tenha sido gravado com sucesso.
- **Fonte:** `cbl/AGUB040.cbl:129-135`
- **Trecho:** `ADD 1 TO WS-REJEITADOS ... MOVE 'AGUB040' TO REJ-PROGRAMA ... WRITE REG-REJEITO`
- **Fatos:** ARQ-AGUB040-135
- **Confiança:** alta

## RN-AGUB040-004 — Baixar a fatura com os dados do pagamento aceito
- **Tipo:** persistência
- **Regra:** Para os demais casos da RN-AGUB040-002, o programa define a situação da fatura como `'P'`, usa a data e o valor do registro de pagamento nos campos de pagamento da fatura e atualiza a linha identificada pela ligação e referência. O valor é aceito quando é igual ou superior ao total; se for superior, o valor integral recebido é gravado em `VL_PAGO`.
- **Condições:** O fluxo chega a `2100-BAIXAR` apenas pelo `WHEN OTHER` da avaliação da RN-AGUB040-002.
- **Exceções:** Se o `UPDATE` retornar `SQLCODE` diferente de zero, define `ERRO AO BAIXAR FATURA` e chama `9000-ABORTAR`, que executa `ROLLBACK`, define `RETURN-CODE` como 16 e encerra o programa com `STOP RUN`. Nesse caminho não incrementa `WS-BAIXADOS` nem tenta religar.
- **Fonte:** `cbl/AGUB040.cbl:78-100`
- **Trecho:** `WHEN OTHER ... PERFORM 2100-BAIXAR ... MOVE 'P' TO FAT-SITUACAO ... MOVE PAG-VALOR TO FAT-VL-PAGO ... UPDATE AGU.AGU_FATURA ... WHERE NR_LIGACAO = :FAT-LIGACAO AND AA_MM_REF = :FAT-REFERENCIA ... IF SQLCODE NOT = 0 ... ADD 1 TO WS-BAIXADOS`
- **Fonte:** `cbl/AGUB040.cbl:138-142`
- **Trecho:** `EXEC SQL ROLLBACK END-EXEC ... MOVE 16 TO RETURN-CODE ... STOP RUN.`
- **Fatos:** SQL-AGUB040-88, FIXO-AGUB040-85, MSG-AGUB040-97
- **Confiança:** alta

## RN-AGUB040-005 — Religar a ligação somente sem faturas vencidas
- **Tipo:** persistência
- **Regra:** Depois da baixa, o programa conta as faturas da mesma ligação com situação `'V'`. Somente quando a contagem é zero tenta atualizar a ligação de situação `'C'` para `'A'`, e somente para a mesma ligação. Código SQL diferente de zero na contagem chama `9000-ABORTAR` com `ERRO AO CONTAR FATURAS VENCIDAS`; no `UPDATE` de religação, `SQLCODE` 0 e 100 são tolerados, enquanto outros códigos chamam `9000-ABORTAR` com `ERRO AO RELIGAR`.
- **Condições:** A atualização da ligação só ocorre se a contagem foi bem-sucedida e `WS-QT-VENCIDAS = 0`.
- **Exceções:** Com uma ou mais faturas vencidas, não há tentativa de religação. `SQLCODE = 100` no `UPDATE` não é tratado como erro. Erro na contagem ou SQLCODE diferente de 0 e 100 no `UPDATE` chama `9000-ABORTAR`, que executa `ROLLBACK`, define `RETURN-CODE` como 16 e encerra o programa com `STOP RUN`.
- **Fonte:** `cbl/AGUB040.cbl:104-128`
- **Trecho:** `SELECT COUNT(*) ... WHERE NR_LIGACAO = :FAT-LIGACAO AND CD_SITUACAO = 'V' ... IF WS-QT-VENCIDAS = 0 ... SET CD_SITUACAO = 'A' ... AND CD_SITUACAO = 'C' ... IF SQLCODE NOT = 0 AND SQLCODE NOT = 100`
- **Fonte:** `cbl/AGUB040.cbl:138-142`
- **Trecho:** `EXEC SQL ROLLBACK END-EXEC ... MOVE 16 TO RETURN-CODE ... STOP RUN.`
- **Fatos:** SQL-AGUB040-104, MSG-AGUB040-112, COND-AGUB040-115, SQL-AGUB040-116, MSG-AGUB040-123
- **Confiança:** alta

## RN-AGUB040-006 — Tentar confirmar o lote e encerrar o programa no aborto
- **Tipo:** persistência
- **Regra:** Depois que o laço de pagamentos termina por `WS-FIM-EOF = 'S'`, o programa executa `COMMIT`, mas não verifica o `SQLCODE` nem trata explicitamente falha do `COMMIT`; no fluxo normal, segue para fechar os arquivos e exibir os totais. Quando ocorre uma falha que chama `9000-ABORTAR`, o parágrafo exibe `AGUB040`, a mensagem e o `SQLCODE`, executa `ROLLBACK`, define `RETURN-CODE` como 16 e encerra o programa com `STOP RUN`.
- **Condições:** O `COMMIT` ocorre após o processamento até `WS-FIM-EOF = 'S'`; o `ROLLBACK` ocorre quando o fluxo executa `9000-ABORTAR`.
- **Exceções:** Os caminhos de erro que chamam `9000-ABORTAR` não alcançam o `COMMIT` nem as instruções posteriores do fluxo principal.
- **Fonte:** `cbl/AGUB040.cbl:42-47`
- **Trecho:** `PERFORM 2000-TRATAR-PAGAMENTO UNTIL WS-FIM-EOF = 'S' ... EXEC SQL COMMIT END-EXEC ... CLOSE PAGTOS REJEITOS ... DISPLAY 'AGUB040 BAIXADOS   ' WS-BAIXADOS`
- **Fonte:** `cbl/AGUB040.cbl:140-142`
- **Trecho:** `EXEC SQL ROLLBACK END-EXEC ... MOVE 16 TO RETURN-CODE ... STOP RUN.`
- **Fatos:** SQL-AGUB040-44, SQL-AGUB040-140, FIXO-AGUB040-141
- **Confiança:** alta
