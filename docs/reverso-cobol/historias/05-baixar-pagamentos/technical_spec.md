**Status:** Rascunho

# Especificação técnica — US-05 Baixar pagamentos e religar quando elegível

## Entradas e saídas
- Entrada: arquivo de pagamentos com ligação, referência, valor e data; consultas e atualizações da fatura/ligação. Saída: baixa aceita, contador e tentativa de religação quando elegível. (RN-AGUB040-002, RN-AGUB040-004, RN-AGUB040-005)
- Registros de rejeição não são migrados para destino persistente (DEC-013). Canal de apresentação/retorno de rejeições não está especificado nos insumos.

## Validações na ordem
1. Abrir PAGTOS e REJEITOS; status diferente de `00` em qualquer um aborta. (RN-AGUB040-001)
2. Buscar fatura por ligação/referência. SQLCODE 100 rejeita; outro não zero aborta. Após sucesso, verificar primeiro situação `P`, depois pagamento menor que total; `WHEN OTHER` segue para baixa. (RN-AGUB040-002)
3. Na baixa, definir situação `P`, data e valor pago do registro; SQLCODE diferente de zero aborta imediatamente, sem contar baixado nem tentar religar. Valor igual/superior é aceito e não há teto adicional definido. (RN-AGUB040-004, DEC-004)
4. Contar faturas `V` da mesma ligação. Só zero tenta UPDATE de ligação `C` para `A`; SQLCODE 0/100 tolerado; demais códigos abortam. (RN-AGUB040-005)
5. Após EOF, executar COMMIT sem testar SQLCODE, fechar arquivos e exibir totais. Aborto faz rollback, retorno 16 e termina sem retornar ao fluxo chamador. (RN-AGUB040-006, DEC-004)

## Leituras e escritas por tabela
- `AGU_FATURA`: ler situação/total pela chave ligação e referência; gravar situação, data e valor do pagamento. Mapeamentos para `fatura.situacao`, `fatura.valor_total`, `fatura.ligacao_id`, `fatura.referencia`, `fatura.data_pagamento` e `fatura.valor_pago` em `dicionario-novo.md`. (RN-AGUB040-002, RN-AGUB040-004)
- `AGU_FATURA`: contar faturas da mesma ligação com situação `V`, sem alteração nesse passo. (RN-AGUB040-005)
- `AGU_LIGACAO`: quando contagem é zero, tentar alteração de `C` para `A` para a ligação atual; mapeamento `ligacao.situacao`/`ligacao.id` em `dicionario-novo.md`. (RN-AGUB040-005)
- Não mapear arquivo REJEITOS para tabela; DEC-013 fecha a decisão de não migrar os registros.

## Transação e falhas
- Falha fatal chama rollback, define retorno 16 e encerra imediatamente; não executar etapas posteriores após falha. (RN-AGUB040-002, RN-AGUB040-004 a RN-AGUB040-006, DEC-004)
- WRITE de rejeito na regra de origem não verifica status; para o novo sistema não há persistência de rejeitos (DEC-013). Não atribuir garantias ao COMMIT sem teste; segue para fechamento e totais. (RN-AGUB040-003, RN-AGUB040-006)

## Mensagens
- Preservar mensagens de abertura/consulta e rejeição descritas nas regras: `ERRO NA ABERTURA DOS ARQUIVOS`, `ERRO AO LER FATURA`, `FATURA NAO ENCONTRADA`, `PAGAMENTO EM DUPLICIDADE`, `VALOR MENOR QUE O DEVIDO`, `ERRO AO BAIXAR FATURA`, `ERRO AO CONTAR FATURAS VENCIDAS` e `ERRO AO RELIGAR`. (RN-AGUB040-001 a RN-AGUB040-005)
- Exibir contadores de baixados e rejeitados conforme regras, sem inferir que registro rejeitado foi persistido. (RN-AGUB040-003, RN-AGUB040-006)

## Pendências
- Canal e formato para informar rejeição ao operador/consumidor não são definidos pelos insumos; solicitar definição antes de implementar apresentação. (DEC-013)
