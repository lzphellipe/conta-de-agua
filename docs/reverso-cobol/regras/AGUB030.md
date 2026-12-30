# Regras — AGUB030

## RN-AGUB030-001 — Executa entrada, processamento e instruções de encerramento
- **Tipo:** validação
- **Regra:** No JCL, `COND=(8,LT,BAIXA)` testa `8 < retorno(BAIXA)`: a condição é verdadeira e o passo ENCARGOS é ignorado somente quando o retorno de BAIXA é maior que 8; com retorno exatamente 8, o passo não é ignorado. Ao executar o programa, a data de processamento é recebida separadamente pela entrada `SYSIN` em `ACCEPT WS-DATA-PROC FROM SYSIN`. Se `WS-DATA-PROC` for espaços, exibe `DATA DE PROCESSAMENTO NAO INFORMADA` e chama `9000-ABORTAR`. Se não for espaços, executa encargos e cortes, em seguida executa `COMMIT`, exibe os contadores e termina com `GOBACK`. A instrução `COMMIT` não tem `SQLCODE` testado, portanto sua execução não demonstra por si só que a confirmação foi efetiva; DEC-009 mantém essa dúvida.
- **Condições:** O teste JCL usa `COND=(8,LT,BAIXA)` e ignora ENCARGOS quando `8 < retorno(BAIXA)`. No programa, `WS-DATA-PROC = SPACES` seleciona o caminho de entrada inválida; qualquer valor diferente de espaços segue o fluxo normal de encargos e cortes, salvo falha detectada que chame o abortador.
- **Exceções:** A entrada composta por espaços chama `9000-ABORTAR`. Nas falhas SQL verificadas de abertura/leitura dos cursores ou atualização da fatura, o programa também chama esse parágrafo; ele exibe a mensagem definida, executa `ROLLBACK`, atribui retorno 16 e termina com `STOP RUN`. O `SQLCODE` do `COMMIT` e do `ROLLBACK` não é testado. Não há validação explícita do formato ou validade da data. DEC-009 registra a dúvida sobre o efeito efetivo da confirmação.
- **Fonte:** `AGUDIA.jcl:11-14`; `cbl/AGUB030.cbl:46-56`; `cbl/AGUB030.cbl:150-156`
- **Trecho:** `COND=(8,LT,BAIXA)`
- **Trecho:** `ACCEPT WS-DATA-PROC FROM SYSIN` … `IF WS-DATA-PROC = SPACES` … `PERFORM 1000-ENCARGOS` … `PERFORM 2000-CORTES` … `EXEC SQL COMMIT END-EXEC` … `DISPLAY 'AGUB030 FATURAS ATUALIZADAS ' WS-ATUALIZADAS` … `GOBACK.`
- **Trecho:** `9000-ABORTAR.` … `EXEC SQL ROLLBACK END-EXEC` … `MOVE 16 TO RETURN-CODE` … `STOP RUN.`
- **Fatos:** COND-AGUB030-47, MSG-AGUB030-48, SQL-AGUB030-53, SQL-AGUB030-154, FIXO-AGUB030-155
- **Confiança:** alta

## RN-AGUB030-002 — Seleciona faturas vencidas elegíveis para encargos
- **Tipo:** elegibilidade
- **Regra:** Para calcular encargos, o programa percorre faturas cuja situação seja `A` ou `V` e cujo vencimento seja anterior à data de processamento. O cursor retorna ligação, referência, valores de água, esgoto e multa, situação e dias entre a data de processamento e o vencimento, na ordem de ligação e referência.
- **Condições:** O cursor de encargos é aberto; após cada leitura válida processa a fatura e busca a próxima. SQLCODE 100 encerra a leitura; outro SQLCODE diferente de zero na abertura ou leitura aborta com rollback e retorno 16.
- **Exceções:** Falha ao abrir: `ERRO AO ABRIR FATURAS VENCIDAS`. Falha na leitura: `ERRO AO LER FATURAS VENCIDAS`.
- **Fonte:** `cbl/AGUB030.cbl:22-30`; `cbl/AGUB030.cbl:58-69`; `cbl/AGUB030.cbl:71-84`
- **Trecho:** `DECLARE C-VENCIDAS CURSOR FOR` … `WHERE CD_SITUACAO IN ('A', 'V')` … `AND DT_VENCIMENTO < :WS-DATA-PROC` … `ORDER BY NR_LIGACAO, AA_MM_REF`
- **Trecho:** `OPEN C-VENCIDAS` … `IF SQLCODE NOT = 0` … `ERRO AO ABRIR FATURAS VENCIDAS`
- **Trecho:** `FETCH C-VENCIDAS` … `EVALUATE SQLCODE` … `WHEN 100` … `ERRO AO LER FATURAS VENCIDAS`
- **Fatos:** SQL-AGUB030-22, MSG-AGUB030-61, COND-AGUB030-79, COND-AGUB030-81, COND-AGUB030-83, MSG-AGUB030-84
- **Confiança:** alta

## RN-AGUB030-003 — Executa cálculos e emissão de atualização por fatura vencida
- **Tipo:** cálculo
- **Regra:** Para cada fatura obtida pelo cursor, o programa executa `COMPUTE WS-BASE = FAT-VL-AGUA + FAT-VL-ESGOTO`. Se `FAT-SITUACAO = 'A'`, recalcula a multa com `COMPUTE FAT-VL-MULTA ROUNDED = WS-BASE * 0.02`; se a situação for `V`, preserva `FAT-VL-MULTA` recebido pelo cursor, sem recalculá-la. Em seguida, calcula os juros com `COMPUTE FAT-VL-JUROS = WS-BASE * 0.00033 * WS-DIAS` e o total com `COMPUTE FAT-VL-TOTAL = WS-BASE + FAT-VL-MULTA + FAT-VL-JUROS`, sem `ROUNDED` em nenhum dos dois. `WS-BASE`, `FAT-VL-MULTA`, `FAT-VL-JUROS` e `FAT-VL-TOTAL` são `PIC S9(7)V99 COMP-3`. Não há `ON SIZE ERROR` nem verificação de linhas afetadas. O programa move a situação para `V` e emite o UPDATE de multa, juros, total e situação usando ligação e referência; o contador só aumenta depois de SQLCODE 0 no UPDATE. Não se garante o valor efetivamente persistido: DEC-010 fechada determina documentar somente os cálculos executados e o UPDATE emitido.
- **Condições:** A execução ocorre para cada linha obtida pelo cursor de vencidas; o `COMPUTE` da multa ocorre somente quando a situação buscada é `A`.
- **Exceções:** SQLCODE diferente de zero no UPDATE executa `ERRO AO ATUALIZAR FATURA`, chama o abortador e encerra com retorno 16. Não há `ON SIZE ERROR` nas contas nem verificação de linhas afetadas. DEC-010 está fechada pela opção A: não se afirma o valor efetivamente armazenado.
- **Fonte:** `cbl/AGUB030.cbl:22-31`; `cbl/AGUB030.cbl:72-77`; `cbl/AGUB030.cbl:89-112`; `AGUFATU.cpy:27-29`
- **Trecho:** `VL_MULTA, CD_SITUACAO`
- **Trecho:** `FETCH C-VENCIDAS INTO :FAT-LIGACAO, :FAT-REFERENCIA, :FAT-VL-AGUA, :FAT-VL-ESGOTO, :FAT-VL-MULTA, :FAT-SITUACAO, :WS-DIAS`
- **Trecho:** `COMPUTE WS-BASE = FAT-VL-AGUA + FAT-VL-ESGOTO` … `IF FAT-SITUACAO = 'A'` … `COMPUTE FAT-VL-MULTA ROUNDED = WS-BASE * 0.02` … `COMPUTE FAT-VL-JUROS = WS-BASE * 0.00033 * WS-DIAS` … `COMPUTE FAT-VL-TOTAL =` … `WS-BASE + FAT-VL-MULTA + FAT-VL-JUROS` … `MOVE 'V' TO FAT-SITUACAO` … `UPDATE AGU.AGU_FATURA` … `WHERE NR_LIGACAO = :FAT-LIGACAO` … `AND AA_MM_REF = :FAT-REFERENCIA` … `IF SQLCODE NOT = 0` … `ERRO AO ATUALIZAR FATURA` … `ADD 1 TO WS-ATUALIZADAS`
- **Trecho:** `10  FAT-VL-MULTA            PIC S9(7)V99   COMP-3.` … `10  FAT-VL-JUROS            PIC S9(7)V99   COMP-3.` … `10  FAT-VL-TOTAL            PIC S9(7)V99   COMP-3.`
- **Fatos:** SQL-AGUB030-22, SQL-AGUB030-72, CALC-AGUB030-90, COND-AGUB030-91, CALC-AGUB030-92, CALC-AGUB030-94, CALC-AGUB030-95, FIXO-AGUB030-97, SQL-AGUB030-98, COND-AGUB030-107, MSG-AGUB030-108, CALC-AGUB030-111
- **Confiança:** alta

## RN-AGUB030-004 — Seleciona ligações elegíveis para corte
- **Tipo:** elegibilidade
- **Regra:** O cursor de corte agrupa por ligação as faturas em situação `V` com mais de 30 dias de atraso, vinculadas a uma ligação em situação `A` e categoria diferente de `S`. Só seleciona ligações com pelo menos duas dessas faturas; o número encontrado é retornado como quantidade. A abertura/leitura com SQLCODE diferente de zero aborta com rollback e retorno 16; SQLCODE 100 encerra a leitura.
- **Condições:** A contagem é por ligação; o limite é `COUNT(*) >= 2` e o atraso é estritamente maior que 30 dias.
- **Exceções:** Falha ao abrir: `ERRO AO ABRIR LIGACOES PARA CORTE`. Falha na leitura: `ERRO AO LER LIGACOES PARA CORTE`.
- **Fonte:** `cbl/AGUB030.cbl:32-43`; `cbl/AGUB030.cbl:113-126`; `cbl/AGUB030.cbl:127-138`
- **Trecho:** `DECLARE C-CORTE CURSOR FOR` … `F.CD_SITUACAO = 'V'` … `DAYS(:WS-DATA-PROC) - DAYS(F.DT_VENCIMENTO) > 30` … `L.CD_SITUACAO = 'A'` … `L.CD_CATEGORIA <> 'S'` … `HAVING COUNT(*) >= 2`
- **Trecho:** `OPEN C-CORTE` … `IF SQLCODE NOT = 0` … `ERRO AO ABRIR LIGACOES PARA CORTE`
- **Trecho:** `FETCH C-CORTE INTO :LIG-LIGACAO, :WS-QT-VENCIDAS` … `WHEN 0` … `WHEN 100` … `ERRO AO LER LIGACOES PARA CORTE`
- **Fatos:** SQL-AGUB030-32, MSG-AGUB030-117, COND-AGUB030-132, COND-AGUB030-134, COND-AGUB030-136, MSG-AGUB030-137
- **Confiança:** alta

## RN-AGUB030-005 — Marca a ligação selecionada como cortada e solicita ordem de serviço
- **Tipo:** persistência
- **Regra:** Para cada ligação selecionada para corte, o programa grava situação `C` em `AGU_LIGACAO` usando o número da ligação como chave, chama `AGUX900` com o número da ligação e a data de processamento, e incrementa o contador de cortes. O comentário do fonte identifica AGUX900 como responsável por gerar a ordem de serviço; o comportamento interno do módulo não está demonstrado neste programa. O programa não verifica o SQLCODE do UPDATE nem trata explicitamente resultado da chamada antes de contar o corte.
- **Condições:** A rotina é chamada para cada registro retornado pelo cursor de corte.
- **Exceções:** Nenhum tratamento explícito de falha do UPDATE ou da chamada aparece nesta rotina.
- **Fonte:** `cbl/AGUB030.cbl:140-149`
- **Trecho:** `UPDATE AGU.AGU_LIGACAO` … `SET CD_SITUACAO = 'C'` … `WHERE NR_LIGACAO = :LIG-LIGACAO` … `CALL 'AGUX900' USING LIG-LIGACAO WS-DATA-PROC`
- **Fatos:** SQL-AGUB030-143, CALL-AGUB030-148
- **Confiança:** alta
