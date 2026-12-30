**Status:** Rascunho

# Especificação técnica — US-03 Atualizar encargos de faturas vencidas

## Entradas e saídas
- Entrada: data de processamento por SYSIN; o único teste de entrada é diferente de espaços. (RN-AGUB030-001, DEC-001)
- Saída: atualização da fatura selecionada e quantidade de atualizações, que conta apenas depois de SQLCODE 0. (RN-AGUB030-003)
- O JCL avalia `COND=(8,LT,BAIXA)`: ENCARGOS só é ignorado se retorno BAIXA for maior que 8. (RN-AGUB030-001)

## Validações na ordem
1. Espaços: exibir `DATA DE PROCESSAMENTO NAO INFORMADA`, rollback, retorno 16 e encerramento. Não validar formato/validade para valor não vazio. (RN-AGUB030-001, DEC-001)
2. Selecionar `CD_SITUACAO IN ('A','V')` e `DT_VENCIMENTO < data de processamento`, ordenado por ligação/referência; SQLCODE 100 encerra cursor e outros códigos de abertura/leitura abortam. (RN-AGUB030-002)
3. Para cada registro, base = água + esgoto. Situação `A`: multa 2% com ROUNDED; `V`: preservar multa lida. Calcular juros a 0,00033 por dia e total sem ROUNDED explícito; definir situação `V`. (RN-AGUB030-003, DEC-010)
4. Atualizar multa, juros, total e situação com chave ligação/referência; SQLCODE diferente de zero aborta, SQLCODE 0 incrementa contador sem teste de linhas afetadas. (RN-AGUB030-003)

## Leituras e escritas por tabela
- `AGU_FATURA`: ler campos de ligação, referência, água, esgoto, multa, situação e dias de atraso; atualizar multa, juros, total e situação. Correspondem a `fatura.ligacao_id`, `referencia`, `valor_agua`, `valor_esgoto`, `valor_multa`, `valor_juros`, `valor_total` e `situacao`, conforme `dicionario-novo.md`. (RN-AGUB030-002, RN-AGUB030-003)
- A data de vencimento é mapeada para `fatura.vencimento`; a data de processamento é entrada externa, sem atribuir coluna. (RN-AGUB030-001, RN-AGUB030-002)

## Transação e falhas
- Falhas verificadas de cursor ou UPDATE chamam abortador, fazem rollback e retorno 16. COMMIT é executado, mas seu SQLCODE não é testado; não declarar confirmação efetiva. (RN-AGUB030-001 a RN-AGUB030-003, DEC-009)
- Não afirmar valor persistido de juros/total ou resolver arredondamento/overflow com suposição: DEC-010 limita a especificação aos cálculos executados e UPDATE emitido. (RN-AGUB030-003, DEC-010)

## Mensagens
- Preservar `DATA DE PROCESSAMENTO NAO INFORMADA`, `ERRO AO ABRIR FATURAS VENCIDAS`, `ERRO AO LER FATURAS VENCIDAS` e `ERRO AO ATUALIZAR FATURA`. (RN-AGUB030-001 a RN-AGUB030-003)
- Exibir o contador de faturas atualizadas ao final normal. (RN-AGUB030-001, RN-AGUB030-003)

## Pendências
- DEC-009 mantém sem garantia a confirmação efetiva de COMMIT. DEC-010 não autoriza afirmar valores persistidos sem evidência de ambiente e arredondamento.
