**Status:** Rascunho

# US-04 — Selecionar e cortar ligações elegíveis

**Como** responsável pela cobrança, **quero** identificar ligações com faturas vencidas suficientes e marcá-las para corte, **para** aplicar o critério de corte definido.

## Regras
1. Selecionar ligação ativa, categoria diferente de `S`, com pelo menos duas faturas vencidas e atraso estritamente superior a 30 dias. Erro de cursor aborta. (RN-AGUB030-004)
2. Para cada seleção, gravar situação cortada, chamar AGUX900 com ligação e data de processamento e contar o corte sem verificar o resultado do UPDATE ou da chamada. (RN-AGUB030-005, DEC-002)
3. O efeito interno de AGUX900 está fora do escopo por falta do fonte da rotina; não o especificar além da chamada definida. (RN-AGUB030-005)

## Critérios de aceite

Cenário: Quantidade mínima de faturas
**Dado** ligação ativa não social com uma, duas ou mais faturas em situação `V` e atraso superior a 30 dias
**Quando** seleciona cortes
**Então** uma fatura não basta e duas ou mais atendem o mínimo. (RN-AGUB030-004)

Cenário: Limite de atraso estrito
**Dado** faturas vencidas com 30 ou 31 dias de atraso
**Quando** avalia `> 30`
**Então** as de 30 dias não contam e as de 31 dias contam. (RN-AGUB030-004)

Cenário: Situação e categoria da ligação
**Dado** ligação inativa, ativa social ou ativa não social
**Quando** aplica os predicados de elegibilidade
**Então** somente ligação ativa e não social pode ser selecionada; SQLCODE 100 encerra e erros de cursor abortam com mensagem correspondente. (RN-AGUB030-004)

Cenário: Atualizar, chamar e contar corte
**Dado** ligação retornada pelo cursor
**Quando** processa o corte
**Então** emite UPDATE para situação `C`, chama AGUX900 com ligação e data e incrementa o contador nessa sequência, sem condicionar a confirmação do UPDATE/chamada. (RN-AGUB030-005, DEC-002)

Cenário: Limite do escopo de AGUX900
**Dado** chamada a AGUX900
**Quando** o sistema emite a chamada
**Então** não presume efeito interno além do contrato de ligação e data, pois o fonte não está disponível. (RN-AGUB030-005)

## Fora desta história
- Ordem de serviço e operação de campo internas de AGUX900; regularização de ligação e pagamento, cobertos por US-05.
