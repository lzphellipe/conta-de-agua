**Status:** Rascunho

# Especificação técnica — US-04 Selecionar e cortar ligações elegíveis

## Entradas e saídas
- Entrada: data de processamento e registros das faturas/ligações. Saída: atualização para situação cortada, chamada AGUX900 e contador. (RN-AGUB030-004, RN-AGUB030-005)
- Não inferir parâmetros ou efeitos internos da rotina AGUX900 além de ligação e data de processamento na chamada. Seu fonte está ausente e a rotina está fora do escopo. (RN-AGUB030-005)

## Validações na ordem
1. Selecionar faturas `V` com `DAYS(data de processamento) - DAYS(vencimento) > 30`; relacionar ligação em situação `A` e categoria diferente de `S`; agrupar por ligação e exigir `COUNT(*) >= 2`. (RN-AGUB030-004)
2. Na abertura/leitura do cursor, SQLCODE 100 encerra leitura; outros erros abortam com rollback e retorno 16. (RN-AGUB030-004)
3. Para cada ligação retornada, emitir UPDATE para `C`, chamar AGUX900 com ligação/data, depois incrementar contador. Não condicionar chamada/contagem a teste de SQLCODE ou resultado da rotina. (RN-AGUB030-005, DEC-002)

## Leituras e escritas por tabela
- `AGU_FATURA`: ler ligação, situação e vencimento para predicados de elegibilidade. Vencimento mapeia a `fatura.vencimento`; situação a `fatura.situacao`; ligação a `fatura.ligacao_id`, conforme `dicionario-novo.md`. (RN-AGUB030-004)
- `AGU_LIGACAO`: ler situação/categoria e gravar situação `C` pela ligação. Mapeia para `ligacao.situacao`, `ligacao.categoria` e `ligacao.id`, conforme `dicionario-novo.md`. (RN-AGUB030-004, RN-AGUB030-005)
- AGUX900 recebe ligação e data; não mapear seu efeito interno a entidade ou tabela. (RN-AGUB030-005)

## Transação e falhas
- Falha verificada na abertura/leitura do cursor aborta com rollback e retorno 16. O UPDATE de corte não tem verificação explícita de SQLCODE/linhas afetadas; conforme DEC-002, a chamada e contagem seguem sem confirmação. (RN-AGUB030-004, RN-AGUB030-005, DEC-002)
- Commit e encerramento do batch são definidos em US-03; não afirmar confirmação efetiva da transação. (RN-AGUB030-001, DEC-009)

## Mensagens
- Preservar `ERRO AO ABRIR LIGACOES PARA CORTE` e `ERRO AO LER LIGACOES PARA CORTE`; contagem de cortes segue a sequência descrita. (RN-AGUB030-004, RN-AGUB030-005)

## Pendências
- Efeito de ordem de serviço depende de definição futura da rotina AGUX900, ausente no pacote e fora do escopo. Não completar por inferência. (RN-AGUB030-005)
