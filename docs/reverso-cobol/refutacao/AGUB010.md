# Refutação — AGUB010

- **Regras sha256:** `46a11065360404c082c7dd1254ae543dc665706e535bb2c94303b4c5f1a33627`
- **Contexto limpo:** sim
- **Descartes:** reli o único descarte registrado, `ARQ-AGUB040-51`; o fato pertence a AGUB040 e não é feito de AGUB010, portanto não altera esta revisão.
- **Regras que faltam:** nenhuma, conferi os parágrafos `0000-PRINCIPAL`, `1000-INICIO`, `1100-LER`, `2000-TRATAR-LEITURA`, `2100-BUSCAR-LIGACAO`, `2200-APURAR-CONSUMO`, `2210-ESTIMAR`, `2300-CALCULAR`, `2400-GRAVAR-FATURA`, `2500-ATUALIZAR-LIGACAO`, `2900-REJEITAR`, `3000-FIM` e `9000-ABORTAR`.

| RN | Veredito | Tentativa | Motivo |
| --- | --- | --- | --- |
| RN-AGUB010-001 | CONFIRMADA | Testei abertura, primeira leitura, cabeçalho e o caminho fatal. | `OPEN INPUT LEITURAS OUTPUT REJEITOS` verifica ambos os `FILE STATUS`; EOF ou registro diferente de nível `'1'` executa `9000-ABORTAR`, que faz `ROLLBACK` e retorna 16. |
| RN-AGUB010-002 | CONFIRMADA | Comparei o `UNTIL`, `READ AT END` e o encerramento. | O laço para em EOF ou no nível trailer. Em `3000-FIM`, EOF é testado primeiro e prevalece; sem EOF, `LEI-QTDE NOT = WS-LIDOS` decide o retorno 4. |
| RN-AGUB010-003 | CONFIRMADA | Percorri SQLCODE 0, 100 e OTHER e a comparação da situação. | `NR_LIGACAO = :LIG-LIGACAO`; com 0, somente situação `'A'` continua, enquanto situação inativa, 100 e erro geral seguem os respectivos caminhos. |
| RN-AGUB010-004 | CONFIRMADA | Segui uma rejeição em cada etapa até o fim do registro. | `WS-REJEITADO` começa `'N'`; os testes após ligação, consumo, cálculo e gravação impedem a próxima etapa após `2900-REJEITAR` mudar o indicador para `'S'`. |
| RN-AGUB010-005 | CONFIRMADA | Comparei impedida, troca, medidor menor e `WHEN OTHER` na ordem do `EVALUATE TRUE`. | Os níveis `I` e `T` usam os caminhos respectivos; abaixo da última leitura rejeita e os demais casos calculam `LEI-MEDIDOR - LIG-ULT-LEITURA`. |
| RN-AGUB010-006 | CONFIRMADA | Conferi referência, predicados, `COALESCE`, zero e o destino `WS-MEDIA`. | A consulta usa somente ligação, leitura real e referência mínima, sem limite superior. A regra não afirma arredondamento nem overflow como fato do fonte e remete essas lacunas à `DEC-011`; ressalva: a conversão do `AVG` para `WS-MEDIA PIC S9(9) COMP` não é demonstrada pelo fonte. |
| RN-AGUB010-007 | CONFIRMADA | Conferi entradas, retorno e limites da chamada. | `LIG-CATEGORIA`, `LIG-ESGOTO` e `FAT-CONSUMO` são enviados a `AGUS020`; retorno diferente de zero rejeita e retorno zero usa os três valores retornados. A fórmula interna permanece fora deste fonte e está em `DEC-005`. |
| RN-AGUB010-008 | CONFIRMADA | Conferi todos os campos do `INSERT` e os três caminhos de `SQLCODE`. | Grava os campos descritos, multa e juros como 0 e situação `'A'`; 0 continua, -803 rejeita e outros códigos abortam. |
| RN-AGUB010-009 | CONFIRMADA | Testei ocorrências impedidas e não impedidas, chave do UPDATE e SQLCODE. | Em impedida não há UPDATE; nas demais ocorre o SET com medidor e data pela ligação e SQLCODE diferente de zero aborta. A falta de contagem de linhas está na `DEC-006`. |
| RN-AGUB010-010 | CONFIRMADA | Segui todas as chamadas a `2900-REJEITAR` e o conteúdo do `WRITE`. | Todas marcam rejeitado, incrementam o contador e escrevem programa, ligação, referência e mensagem; o status do `WRITE` não é testado e essa lacuna está na `DEC-007`. |
| RN-AGUB010-011 | CONFIRMADA | Tracei os caminhos fatais até `9000-ABORTAR`. | Exibe mensagem e SQLCODE, faz `ROLLBACK`, move 16 ao `RETURN-CODE` e executa `STOP RUN`; os caminhos de rejeição não chegam a ele. |
| RN-AGUB010-012 | CONFIRMADA | Conte os incrementos e o tratamento de impedida, rejeição e encerramento. | `WS-LIDOS` soma ao iniciar o registro não encerrado; `WS-FATURADOS` soma após atualização quando não rejeitado, inclusive impedida; `WS-REJEITADOS` soma em toda chamada a `2900-REJEITAR`. |
| RN-AGUB010-013 | CONFIRMADA | Procurei validação de detalhe após o cabeçalho e percorri o laço. | A condição só verifica EOF/trailer, não `LEI-E-DETALHE`; qualquer outro registro não encerrado entra em `2000-TRATAR-LEITURA` e usa a redefinição de detalhe. |
| RN-AGUB010-014 | CONFIRMADA | Verifiquei `READ`, `AT END`, `FILE STATUS` e o uso da leitura no laço. | `1100-LER` só trata `AT END`; não consulta `WS-STATUS-LEI` nem define caminho próprio para outro status de leitura. |
| RN-AGUB010-015 | CONFIRMADA | Testei execução de `COMMIT`, `CLOSE` e atribuição do retorno. | Não há teste de SQLCODE após COMMIT nem dos status após CLOSE; o programa continua para totais e retorna `WS-RETORNO` já definido. |
