**Status:** Rascunho

# US-05 — Baixar pagamentos e religar quando elegível

**Como** responsável pelo recebimento, **quero** validar pagamentos contra as faturas e baixar os aceitos, **para** registrar a quitação e religar ligações sem faturas vencidas.

## Regras
1. Exigir abertura válida dos arquivos; localizar fatura por ligação/referência e avaliar falta, erro, duplicidade e valor menor nessa ordem. (RN-AGUB040-001, RN-AGUB040-002)
2. Aceitar pagamento igual ou superior ao total; gravar situação paga, data e valor integral recebido. (RN-AGUB040-004)
3. Após baixa, contar faturas vencidas da ligação; somente contagem zero tenta mudar ligação cortada para ativa. SQLCODE 100 no UPDATE é tolerado. (RN-AGUB040-005)
4. Não persistir registros de rejeição no modelo novo; falhas fatais revertem e encerram imediatamente. Encerramento normal tenta COMMIT sem confirmar seu resultado. (RN-AGUB040-003, RN-AGUB040-006, DEC-004, DEC-013)

## Critérios de aceite

Cenário: Abertura dos arquivos
**Dado** PAGTOS ou REJEITOS com status diferente de `00`
**Quando** o lote inicia
**Então** informa `ERRO NA ABERTURA DOS ARQUIVOS`, faz rollback e encerra com retorno 16. (RN-AGUB040-001, RN-AGUB040-006)

Cenário: Consulta da fatura
**Dado** consulta que não encontra fatura, retorna SQLCODE 0 ou outro código diferente de 0/100
**Quando** busca ligação e referência
**Então** 100 rejeita com `FATURA NAO ENCONTRADA`, outro erro aborta com `ERRO AO LER FATURA` e 0 segue para validação. (RN-AGUB040-002)

Cenário: Ordem das rejeições
**Dado** fatura paga com valor abaixo do total ou fatura não paga com valor abaixo do total
**Quando** verifica situação e valor
**Então** no primeiro caso prevalece `PAGAMENTO EM DUPLICIDADE`; no segundo rejeita com `VALOR MENOR QUE O DEVIDO`. (RN-AGUB040-002)

Cenário: Limite do valor pago
**Dado** pagamento abaixo, igual ou acima do total devido
**Quando** valida o valor
**Então** abaixo rejeita; igual e acima são aceitos, e valor acima é gravado integralmente. (RN-AGUB040-002, RN-AGUB040-004)

Cenário: Baixa de fatura
**Dado** pagamento aceito e UPDATE com SQLCODE zero ou diferente de zero
**Quando** baixa a fatura
**Então** grava situação `P`, data e valor do pagamento; erro aborta antes de contar baixado ou religar. (RN-AGUB040-004, DEC-004)

Cenário: Religação após baixa
**Dado** contagem de faturas `V` zero ou maior que zero
**Quando** considera religação
**Então** somente contagem zero tenta alterar ligação `C` para `A`; no UPDATE SQLCODE 0/100 é tolerado e outros códigos abortam. (RN-AGUB040-005)

Cenário: Rejeição sem persistência no modelo novo
**Dado** pagamento rejeitado
**Quando** o novo sistema processa o lote
**Então** não grava registro persistente de rejeição; mensagem/canal alternativo não está definido. (RN-AGUB040-003, DEC-013)

Cenário: Encerramento normal ou fatal
**Dado** fim normal do arquivo ou falha fatal
**Quando** encerra o lote
**Então** no fim normal tenta COMMIT, fecha arquivos e exibe totais sem afirmar sucesso do COMMIT; na falha faz rollback, retorna 16 e encerra imediatamente, sem prosseguir no chamador. (RN-AGUB040-006, DEC-004)

## Fora desta história
- Definição de canal alternativo para comunicação de rejeição, impressão de contas, cadastro de clientes e rotinas de campo.
