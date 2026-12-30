**Status:** Rascunho

# US-03 — Atualizar encargos de faturas vencidas

**Como** responsável pelo ciclo de faturamento, **quero** atualizar encargos das faturas vencidas na data de processamento, **para** que multa, juros e situação sigam as condições definidas.

## Regras
1. Aceitar data de processamento não vazia sem validação adicional de formato; data vazia aborta. O JCL ignora ENCARGOS somente se o retorno de BAIXA for maior que 8. (RN-AGUB030-001, DEC-001)
2. Selecionar faturas abertas ou vencidas com vencimento estritamente anterior à data, em ordem de ligação e referência; erros de cursor abortam. (RN-AGUB030-002)
3. Calcular base e encargos pela situação; emitir atualização de situação vencida e incrementar contador somente com SQLCODE 0, sem afirmar valor efetivamente persistido. (RN-AGUB030-003, DEC-009, DEC-010)

## Critérios de aceite

Cenário: Entrada de processamento
**Dado** data em branco ou não vazia
**Quando** o batch inicia
**Então** em branco informa `DATA DE PROCESSAMENTO NAO INFORMADA`, faz rollback e retorna 16; não vazia não é validada além do teste de espaços. (RN-AGUB030-001, DEC-001)

Cenário: Elegibilidade de fatura para encargos
**Dado** fatura em situação `A` ou `V` com vencimento anterior, igual ou posterior à data de processamento
**Quando** abre e percorre a seleção
**Então** somente `A`/`V` anteriores são elegíveis; SQLCODE 100 encerra e erro na abertura/leitura aborta. (RN-AGUB030-002)

Cenário: Condição JCL para ENCARGOS
**Dado** retorno BAIXA 9 ou 8
**Quando** o JCL avalia `COND=(8,LT,BAIXA)`
**Então** ignora ENCARGOS para 9 e não ignora para 8. (RN-AGUB030-001)

Cenário: Encargos por situação da fatura
**Dado** situação `A` ou `V`, base água + esgoto e dias de atraso
**Quando** calcula os encargos
**Então** `A` recalcula multa a 2% com ROUNDED, `V` preserva multa lida, juros são base × 0,00033 × dias e total soma base, multa e juros sem ROUNDED explícito. (RN-AGUB030-003, DEC-010)

Cenário: Atualização e contador
**Dado** fatura selecionada e UPDATE com SQLCODE 0 ou diferente de zero
**Quando** atualiza pela ligação e referência
**Então** define situação `V`, atualiza multa/juros/total e só conta após SQLCODE 0; outro código aborta, sem exigir confirmação de linhas afetadas. (RN-AGUB030-003)

Cenário: Limites e valor persistido
**Dado** cálculo dentro ou além da capacidade dos campos
**Quando** emite a atualização
**Então** não declara valor efetivamente persistido nem política de overflow não definida. (RN-AGUB030-003, DEC-010)

## Fora desta história
- Seleção e execução da rotina de corte (US-04), emissão da conta e validação de formato de data além da decisão DEC-001.
