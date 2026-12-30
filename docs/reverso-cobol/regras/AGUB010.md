# Regras — AGUB010

## RN-AGUB010-001 — Recusar arquivo de entrada sem cabeçalho ou com erro de abertura
- **Tipo:** validação
- **Regra:** Ao iniciar, o programa abre `LEITURAS` para entrada e `REJEITOS` para saída. Se o status de qualquer arquivo não for `'00'`, aborta com `ERRO NA ABERTURA DOS ARQUIVOS`. Depois da primeira leitura, também aborta com `ARQUIVO SEM CABECALHO` se atingiu fim de arquivo ou o registro não for do tipo cabeçalho.
- **Condições:** `WS-STATUS-LEI NOT = '00' OR WS-STATUS-REJ NOT = '00'`; depois, `WS-FIM-EOF = 'S' OR NOT LEI-E-CABECALHO`.
- **Exceções:** `9000-ABORTAR` exibe a mensagem com SQLCODE, executa ROLLBACK e retorna 16.
- **Fonte:** `cbl/AGUB010.cbl:53-62`
- **Trecho:** `OPEN INPUT LEITURAS OUTPUT REJEITOS … IF WS-STATUS-LEI NOT = '00' OR WS-STATUS-REJ NOT = '00' … MOVE 'ERRO NA ABERTURA DOS ARQUIVOS' TO WS-MENSAGEM … IF WS-FIM-EOF = 'S' OR NOT LEI-E-CABECALHO … MOVE 'ARQUIVO SEM CABECALHO' TO WS-MENSAGEM`
- **Fatos:** COND-AGUB010-55, MSG-AGUB010-56, COND-AGUB010-60, MSG-AGUB010-61
- **Confiança:** alta

## RN-AGUB010-002 — Encerrar lote no trailer e informar divergência da quantidade
- **Tipo:** agendamento
- **Regra:** A leitura de `LEITURAS` define EOF quando não há próximo registro, e o laço principal termina quando encontra EOF ou quando o registro corrente é trailer. No fim, se EOF ocorreu antes de um trailer, o programa exibe `AGUB010 ARQUIVO SEM TRAILER` e define retorno 8. Caso contrário, se a quantidade declarada no trailer (`LEI-QTDE`) for diferente de `WS-LIDOS`, exibe `AGUB010 QUANTIDADE DIFERENTE DO TRAILER` e define retorno 4. O fim normal executa COMMIT e fecha os dois arquivos.
- **Condições:** fim por `WS-FIM-EOF = 'S'` tem prioridade; só não sendo EOF compara `LEI-QTDE NOT = WS-LIDOS`.
- **Exceções:** Divergência de trailer não aborta a rotina; o COMMIT ainda é executado. O retorno padrão não é definido neste trecho.
- **Fonte:** `cbl/AGUB010.cbl:49-49`
- **Trecho:** `UNTIL WS-FIM-EOF = 'S' OR LEI-E-TRAILER`
- **Fonte:** `cbl/AGUB010.cbl:221-230`
- **Trecho:** `IF WS-FIM-EOF = 'S' … DISPLAY 'AGUB010 ARQUIVO SEM TRAILER' … IF LEI-QTDE NOT = WS-LIDOS … DISPLAY 'AGUB010 QUANTIDADE DIFERENTE DO TRAILER' … EXEC SQL COMMIT END-EXEC`
- **Fonte:** `cbl/AGUB010.cbl:70-71`
- **Trecho:** `READ LEITURAS AT END MOVE 'S' TO WS-FIM-EOF`
- **Fatos:** COND-AGUB010-49, ARQ-AGUB010-70, FIXO-AGUB010-71, COND-AGUB010-221, FIXO-AGUB010-223, COND-AGUB010-225, FIXO-AGUB010-227, SQL-AGUB010-230
- **Confiança:** alta

## RN-AGUB010-003 — Exigir ligação ativa para tratar uma leitura
- **Tipo:** elegibilidade
- **Regra:** Para a ligação informada no registro, o programa consulta categoria, situação, indicador de esgoto e última leitura em `AGU.AGU_LIGACAO`. Com SQLCODE 0, só prossegue se `LIG-SITUACAO = 'A'`; situação diferente de ativa rejeita a leitura com `LIGACAO NAO ESTA ATIVA`. SQLCODE 100 rejeita com `LIGACAO NAO CADASTRADA`; qualquer outro SQLCODE aborta com `ERRO AO LER LIGACAO`.
- **Condições:** SELECT pela igualdade `NR_LIGACAO = :LIG-LIGACAO`; tratamento em ordem de SQLCODE 0, 100 e OTHER.
- **Exceções:** Erro diferente de 0 ou 100 aciona `9000-ABORTAR`, que executa ROLLBACK e retorna 16.
- **Fonte:** `cbl/AGUB010.cbl:95-115`
- **Trecho:** `SELECT CD_CATEGORIA, CD_SITUACAO, IN_ESGOTO, … NR_ULT_LEITURA … FROM AGU.AGU_LIGACAO WHERE NR_LIGACAO = :LIG-LIGACAO` … `WHEN 0 … IF LIG-SITUACAO NOT = 'A'` … `WHEN 100` … `WHEN OTHER`
- **Fatos:** SQL-AGUB010-95, COND-AGUB010-103, COND-AGUB010-104, COND-AGUB010-105, MSG-AGUB010-106, COND-AGUB010-109, MSG-AGUB010-110, COND-AGUB010-112, MSG-AGUB010-113
- **Confiança:** alta

## RN-AGUB010-004 — Interromper as etapas seguintes após rejeição
- **Tipo:** validação
- **Regra:** Ao tratar cada leitura, o programa reinicializa `WS-REJEITADO` para `'N'` e executa, nesta ordem, a busca da ligação, apuração do consumo, cálculo, gravação da fatura e atualização da ligação. Cada etapa posterior só é executada se `WS-REJEITADO = 'N'`; assim, uma rejeição impede as demais etapas.
- **Condições:** Os quatro testes de `WS-REJEITADO = 'N'` protegem, respectivamente, apuração, cálculo, gravação e atualização.
- **Exceções:** A regra depende das rotinas chamadas para definir `WS-REJEITADO`.
- **Fonte:** `cbl/AGUB010.cbl:74-89`
- **Trecho:** `MOVE 'N' TO WS-REJEITADO … PERFORM 2100-BUSCAR-LIGACAO … IF WS-REJEITADO = 'N' … PERFORM 2200-APURAR-CONSUMO … IF WS-REJEITADO = 'N' … PERFORM 2300-CALCULAR … IF WS-REJEITADO = 'N' … PERFORM 2400-GRAVAR-FATURA … IF WS-REJEITADO = 'N' … PERFORM 2500-ATUALIZAR-LIGACAO`
- **Fatos:** FIXO-AGUB010-76, COND-AGUB010-78, COND-AGUB010-81, COND-AGUB010-84, COND-AGUB010-87
- **Confiança:** alta

## RN-AGUB010-005 — Apurar consumo conforme ocorrência de leitura
- **Tipo:** cálculo
- **Regra:** O tipo da leitura começa como `'R'`. Para ocorrência impedida (`'I'`), o consumo é estimado. Para troca de medidor (`'T'`), o consumo é o valor atual de `LEI-MEDIDOR`. Se não for esses casos e a leitura atual for menor que a última registrada, a leitura é rejeitada com `LEITURA MENOR QUE A ANTERIOR`; caso contrário, o consumo é a diferença entre leitura atual e anterior.
- **Condições:** Os casos são avaliados nesta ordem: impedida, troca, medidor atual menor que o anterior, demais ocorrências.
- **Exceções:** A ocorrência impedida segue a estimativa descrita na RN-AGUB010-006.
- **Fonte:** `cbl/AGUB010.cbl:117-130`
- **Trecho:** `MOVE 'R' TO FAT-TIPO-LEITURA … EVALUATE TRUE … WHEN LEI-IMPEDIDA … WHEN LEI-TROCA … WHEN LEI-MEDIDOR < LIG-ULT-LEITURA … MOVE 'LEITURA MENOR QUE A ANTERIOR' TO WS-MENSAGEM … WHEN OTHER … COMPUTE FAT-CONSUMO = LEI-MEDIDOR - LIG-ULT-LEITURA`
- **Fonte:** `cpy/AGULEIT.cpy:18-21`
- **Trecho:** `88  LEI-TROCA       VALUE 'T'. … 88  LEI-IMPEDIDA    VALUE 'I'.`
- **Fatos:** FIXO-AGUB010-118, COND-AGUB010-120, COND-AGUB010-122, COND-AGUB010-124, MSG-AGUB010-125, COND-AGUB010-127, CALC-AGUB010-128
- **Confiança:** alta

## RN-AGUB010-006 — Estimar consumo pela média de leituras reais a partir de uma referência
- **Tipo:** cálculo
- **Regra:** Para leitura impedida, o programa marca o tipo como `'E'` e consulta a média de `QT_CONSUMO` das faturas da mesma ligação com `IN_LEITURA = 'R'` e `AA_MM_REF >= WS-REFERENCIA - 100`; o `SELECT` não estabelece limite superior de referência. `COALESCE` transforma uma média nula em zero. O resultado é recebido em `WS-MEDIA`, declarado `PIC S9(9) COMP` sem casas decimais, e esse campo é comparado a zero; se for zero, usa consumo 10; caso contrário, move o valor para `FAT-CONSUMO`. O fonte não comprova por si só a conversão de uma média fracionária nem o resultado caso `AVG` exceda a capacidade de `WS-MEDIA`; essas lacunas estão em DEC-011.
- **Condições:** A consulta começa em `WS-REFERENCIA - 100`; a estimativa só é calculada para `LEI-IMPEDIDA`.
- **Exceções:** SQLCODE diferente de 0 aciona aborto com `ERRO AO CALCULAR A MEDIA`.
- **Fonte:** `cbl/AGUB010.cbl:134-152`
- **Trecho:** `MOVE 'E' TO FAT-TIPO-LEITURA … COMPUTE WS-REF-INICIAL = WS-REFERENCIA - 100 … SELECT COALESCE(AVG(QT_CONSUMO), 0) … WHERE NR_LIGACAO = :LIG-LIGACAO … AND IN_LEITURA = 'R' … AND AA_MM_REF >= :WS-REF-INICIAL … IF SQLCODE NOT = 0 … IF WS-MEDIA = 0 … MOVE 10 TO FAT-CONSUMO … MOVE WS-MEDIA TO FAT-CONSUMO`
- **Fonte:** `cbl/AGUB010.cbl:37-38`
- **Trecho:** `01  WS-MEDIA                    PIC S9(9)      COMP.`
- **Fatos:** FIXO-AGUB010-134, CALC-AGUB010-135, SQL-AGUB010-136, COND-AGUB010-144, MSG-AGUB010-145, COND-AGUB010-148, FIXO-AGUB010-149
- **Confiança:** alta

## RN-AGUB010-007 — Calcular valores da fatura pela rotina de tarifas
- **Tipo:** cálculo
- **Regra:** O programa envia à rotina `AGUS020` a categoria da ligação, o indicador de esgoto e o consumo apurado. Se `CAL-RETORNO` for diferente de zero, rejeita a leitura com `CATEGORIA SEM TARIFA`; com retorno zero, prossegue usando os valores de água, esgoto e total devolvidos pela rotina. A fórmula de cálculo não está neste programa.
- **Condições:** A chamada ocorre após apuração do consumo; o retorno diferente de zero rejeita.
- **Exceções:** A fórmula e os critérios internos de `AGUS020` não são demonstrados no fonte analisado; pendência em DEC-005.
- **Fonte:** `cbl/AGUB010.cbl:153-160`
- **Trecho:** `MOVE LIG-CATEGORIA TO CAL-CATEGORIA … MOVE LIG-ESGOTO TO CAL-TEM-ESGOTO … MOVE FAT-CONSUMO TO CAL-CONSUMO … CALL 'AGUS020' USING AREA-CALCULO … IF CAL-RETORNO NOT = 0 … MOVE 'CATEGORIA SEM TARIFA' TO WS-MENSAGEM`
- **Fonte:** `cpy/AGUCALC.cpy:4-16`
- **Trecho:** `05  CAL-ENTRADA. … 05  CAL-SAIDA. … 10  CAL-VL-AGUA … 10  CAL-VL-ESGOTO … 10  CAL-VL-TOTAL … 10  CAL-RETORNO`
- **Fatos:** CALL-AGUB010-158, COND-AGUB010-159, MSG-AGUB010-160, COPY-AGUB010-41
- **Confiança:** média (cálculo delegado ao módulo não analisado)

## RN-AGUB010-008 — Gravar fatura ativa e rejeitar duplicidade na referência
- **Tipo:** persistência
- **Regra:** Após cálculo bem-sucedido, grava em `AGU.AGU_FATURA` a ligação, referência e vencimento do cabeçalho, consumo e tipo da leitura, valores de água, esgoto e total calculados. A gravação fixa multa e juros em zero e situação em `'A'`. SQLCODE 0 considera a gravação concluída; SQLCODE -803 rejeita com `FATURA JA EMITIDA NA REFERENCIA`; qualquer outro código aborta com `ERRO AO GRAVAR FATURA`.
- **Condições:** A rotina é chamada somente enquanto a leitura não estiver rejeitada.
- **Exceções:** Erro diferente de -803 e 0 aciona aborto; duplicidade é rejeição.
- **Fonte:** `cbl/AGUB010.cbl:165-190`
- **Trecho:** `MOVE LIG-LIGACAO TO FAT-LIGACAO … MOVE WS-REFERENCIA TO FAT-REFERENCIA … MOVE CAL-VL-AGUA TO FAT-VL-AGUA … MOVE 'A' TO FAT-SITUACAO … INSERT INTO AGU.AGU_FATURA … VL_MULTA, VL_JUROS … 0, 0 … WHEN 0 … WHEN -803 … MOVE 'FATURA JA EMITIDA NA REFERENCIA' TO WS-MENSAGEM … WHEN OTHER … MOVE 'ERRO AO GRAVAR FATURA' TO WS-MENSAGEM`
- **Fatos:** FIXO-AGUB010-171, SQL-AGUB010-172, COND-AGUB010-183, COND-AGUB010-184, COND-AGUB010-186, MSG-AGUB010-187, COND-AGUB010-189, MSG-AGUB010-190
- **Confiança:** alta

## RN-AGUB010-009 — Atualizar a última leitura da ligação, exceto para leitura impedida
- **Tipo:** persistência
- **Regra:** Depois de gravar a fatura, se a leitura não for impedida, o programa atualiza em `AGU.AGU_LIGACAO` a última leitura com `LEI-MEDIDOR` e a data com `WS-DT-LEITURA`, para a mesma ligação. SQLCODE diferente de zero aciona aborto com `ERRO AO ATUALIZAR LIGACAO`.
- **Condições:** `IF NOT LEI-IMPEDIDA`; o UPDATE filtra por `NR_LIGACAO = :LIG-LIGACAO`.
- **Exceções:** O código não testa quantas linhas o UPDATE alterou; somente SQLCODE diferente de zero é tratado como erro. A lacuna está em DEC-006.
- **Fonte:** `cbl/AGUB010.cbl:195-208`
- **Trecho:** `IF NOT LEI-IMPEDIDA … MOVE LEI-MEDIDOR TO LIG-ULT-LEITURA … MOVE WS-DT-LEITURA TO LIG-DT-LEITURA … UPDATE AGU.AGU_LIGACAO … WHERE NR_LIGACAO = :LIG-LIGACAO … IF SQLCODE NOT = 0 … MOVE 'ERRO AO ATUALIZAR LIGACAO' TO WS-MENSAGEM`
- **Fatos:** COND-AGUB010-195, SQL-AGUB010-198, COND-AGUB010-204, MSG-AGUB010-205
- **Confiança:** alta

## RN-AGUB010-010 — Registrar leituras rejeitadas no arquivo de rejeitos
- **Tipo:** persistência
- **Regra:** Ao rejeitar uma leitura, o programa marca `WS-REJEITADO` como `'S'`, incrementa o contador de rejeições e grava em `REJEITOS` o identificador do programa (`AGUB010`), a ligação e a referência da leitura, junto com a mensagem da causa.
- **Condições:** A rotina de rejeição recebe a mensagem definida pela validação ou pelo tratamento do cálculo.
- **Exceções:** O trecho não verifica o resultado do `WRITE REG-REJEITO`; a consequência desejada está em DEC-007.
- **Fonte:** `cbl/AGUB010.cbl:211-218`
- **Trecho:** `MOVE 'S' TO WS-REJEITADO … MOVE 'AGUB010' TO REJ-PROGRAMA … MOVE LEI-LIGACAO TO REJ-LIGACAO … MOVE WS-REFERENCIA TO REJ-REFERENCIA … MOVE WS-MENSAGEM TO REJ-MENSAGEM … WRITE REG-REJEITO`
- **Fatos:** FIXO-AGUB010-211, CALC-AGUB010-212, FIXO-AGUB010-214, ARQ-AGUB010-218
- **Confiança:** alta

## RN-AGUB010-011 — Reverter a transação em erro fatal
- **Tipo:** persistência
- **Regra:** Quando o programa aciona `9000-ABORTAR`, exibe o nome do programa, a mensagem e o SQLCODE, executa ROLLBACK e retorna código 16.
- **Condições:** A rotina recebe os erros fatais de abertura, leitura SQL, estimativa, gravação e atualização.
- **Exceções:** Rejeições de negócio seguem para o arquivo de rejeitos e não chamam esta rotina nos caminhos descritos.
- **Fonte:** `cbl/AGUB010.cbl:238-241`
- **Trecho:** `MOVE SQLCODE TO WS-SQLCODE-ED … DISPLAY 'AGUB010 ' WS-MENSAGEM ' SQLCODE ' WS-SQLCODE-ED … EXEC SQL ROLLBACK END-EXEC … MOVE 16 TO RETURN-CODE`
- **Fatos:** SQL-AGUB010-240, FIXO-AGUB010-241
- **Confiança:** alta

## RN-AGUB010-012 — Contabilizar leituras processadas, faturadas e rejeitadas
- **Tipo:** mensagem
- **Regra:** O programa incrementa `WS-LIDOS` ao iniciar o tratamento de cada registro não encerrado por EOF ou trailer; incrementa `WS-FATURADOS` depois de executar `2500-ATUALIZAR-LIGACAO` quando a leitura não foi rejeitada; e incrementa `WS-REJEITADOS` em `2900-REJEITAR`. No encerramento, exibe os três totais.
- **Condições:** Para `WS-FATURADOS`, o incremento ocorre mesmo em leitura impedida, porque `2500-ATUALIZAR-LIGACAO` é executado sem rejeição e não faz o UPDATE nesse caso; para `WS-REJEITADOS`, cada chamada a `2900-REJEITAR` faz o incremento.
- **Exceções:** Não há incremento de `WS-LIDOS` nem de `WS-FATURADOS` pelo registro trailer. As mensagens de lote sem trailer ou com quantidade diferente são tratadas em RN-AGUB010-002.
- **Fonte:** `cbl/AGUB010.cbl:75-89`
- **Trecho:** `ADD 1 TO WS-LIDOS … IF WS-REJEITADO = 'N' … ADD 1 TO WS-FATURADOS`
- **Fonte:** `cbl/AGUB010.cbl:211-212`
- **Trecho:** `ADD 1 TO WS-REJEITADOS`
- **Fonte:** `cbl/AGUB010.cbl:195-208`
- **Trecho:** `IF NOT LEI-IMPEDIDA … UPDATE AGU.AGU_LIGACAO … IF SQLCODE NOT = 0`
- **Fonte:** `cbl/AGUB010.cbl:232-234`
- **Trecho:** `DISPLAY 'AGUB010 LIDOS      ' WS-LIDOS … DISPLAY 'AGUB010 FATURADOS  ' WS-FATURADOS … DISPLAY 'AGUB010 REJEITADOS ' WS-REJEITADOS`
- **Fatos:** CALC-AGUB010-75, CALC-AGUB010-89, CALC-AGUB010-212
- **Confiança:** alta

## RN-AGUB010-013 — Tratar todo registro não trailer como leitura
- **Tipo:** validação
- **Regra:** Depois do cabeçalho, o laço encerra somente por EOF ou quando o registro corrente é trailer. Para qualquer registro corrente que não seja trailer, chama o tratamento de leitura sem testar `LEI-E-DETALHE`; esse tratamento incrementa `WS-LIDOS` e usa os campos redefinidos como detalhe. Assim, inclusive um tipo de registro diferente de detalhe é submetido ao fluxo de leitura, sem validação do tipo.
- **Condições:** A condição do laço testa EOF ou `LEI-E-TRAILER`; o tratamento começa diretamente pelo incremento de `WS-LIDOS` e pela busca da ligação.
- **Exceções:** A continuação do fluxo pode rejeitar a leitura ou acionar erro fatal, conforme os dados usados nas etapas seguintes.
- **Fonte:** `cbl/AGUB010.cbl:48-50`
- **Trecho:** `PERFORM 2000-TRATAR-LEITURA … UNTIL WS-FIM-EOF = 'S' OR LEI-E-TRAILER`
- **Fonte:** `cbl/AGUB010.cbl:73-78`
- **Trecho:** `2000-TRATAR-LEITURA. … ADD 1 TO WS-LIDOS … PERFORM 2100-BUSCAR-LIGACAO`
- **Fonte:** `cpy/AGULEIT.cpy:5-18`
- **Trecho:** `05  LEI-TIPO … 88  LEI-E-CABECALHO VALUE '1'. … 88  LEI-E-DETALHE VALUE '2'. … 88  LEI-E-TRAILER VALUE '9'. … 05  LEI-DETALHE REDEFINES LEI-DADOS.`
- **Fatos:** COND-AGUB010-49, CALC-AGUB010-75, COPY-AGUB010-18
- **Confiança:** alta

## RN-AGUB010-014 — Não tratar explicitamente status de erro na leitura
- **Tipo:** validação
- **Regra:** O parágrafo de leitura trata somente `AT END`, marcando `WS-FIM-EOF = 'S'`. Não verifica `WS-STATUS-LEI` nem possui outro tratamento para status de leitura diferente de `'00'`; após o `READ`, o fluxo segue para as instruções chamadoras.
- **Condições:** O tratamento ocorre em `1100-LER`; a condição do laço considera EOF ou trailer, sem consultar o status do arquivo.
- **Exceções:** O fonte não define um caminho próprio para falha de `READ` diferente de `AT END`; não se afirma aqui o conteúdo do registro após tal falha.
- **Fonte:** `cbl/AGUB010.cbl:70-72`
- **Trecho:** `READ LEITURAS AT END MOVE 'S' TO WS-FIM-EOF END-READ`
- **Fonte:** `cbl/AGUB010.cbl:48-50`
- **Trecho:** `PERFORM 2000-TRATAR-LEITURA … UNTIL WS-FIM-EOF = 'S' OR LEI-E-TRAILER`
- **Fatos:** ARQ-AGUB010-70, FIXO-AGUB010-71, COND-AGUB010-49
- **Confiança:** alta

## RN-AGUB010-015 — Prosseguir sem verificar falhas de COMMIT ou CLOSE
- **Tipo:** persistência
- **Regra:** No encerramento, o programa executa `COMMIT` e fecha `LEITURAS` e `REJEITOS`, mas não testa o `SQLCODE` do `COMMIT` nem os `FILE STATUS` após o `CLOSE`; em seguida, exibe os totais e atribui o retorno já definido a `RETURN-CODE`.
- **Condições:** O trecho é executado no caminho de encerramento em `3000-FIM`.
- **Exceções:** Não há tratamento explícito no programa para falha dessas operações.
- **Fonte:** `cbl/AGUB010.cbl:230-235`
- **Trecho:** `EXEC SQL COMMIT END-EXEC … CLOSE LEITURAS REJEITOS … DISPLAY 'AGUB010 LIDOS      ' WS-LIDOS … MOVE WS-RETORNO TO RETURN-CODE`
- **Fatos:** SQL-AGUB010-230
- **Confiança:** alta
