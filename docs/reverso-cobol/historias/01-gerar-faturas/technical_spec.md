**Status:** Rascunho

# Especificação técnica — US-01 Processar leituras e gerar faturas

## Entradas e saídas
- Entrada: arquivo de leituras com cabeçalho, registros e trailer; referência e vencimento vêm do cabeçalho. (RN-AGUB010-001, RN-AGUB010-002)
- Consulta a ligação por identificador; cálculo tarifário recebe categoria, indicador de esgoto e consumo e devolve valores e retorno. (RN-AGUB010-003, RN-AGUB010-007)
- Saída: fatura gravada quando aceita; leitura rejeitada não tem destino persistente no modelo novo, por DEC-013. O transporte/aviso de rejeição não está definido nos insumos e não é inventado.

## Validações na ordem
1. Verificar abertura dos dois arquivos e primeiro registro (cabeçalho); falha fatal retorna 16. (RN-AGUB010-001, RN-AGUB010-011)
2. Laço termina em EOF ou trailer. Sem trailer, EOF prevalece e define retorno 8; divergência de quantidade define retorno 4 sem impedir COMMIT. (RN-AGUB010-002)
3. Todo registro não trailer entra no tratamento como leitura, sem validação de tipo detalhe. Rejeição interrompe as etapas posteriores daquele registro. (RN-AGUB010-004, RN-AGUB010-013)
4. Buscar ligação; exige situação `A`. SQLCODE 100 e ligação inativa rejeitam; outro código aborta. (RN-AGUB010-003)
5. Apurar consumo na ordem impedida, troca, menor que anterior, demais. Na estimativa selecionar leituras reais da ligação com referência `>= referência inicial`, sem teto; COALESCE nulo para zero, substituindo zero por 10. (RN-AGUB010-005, RN-AGUB010-006, DEC-011)
6. Invocar cálculo tarifário e rejeitar retorno diferente de zero. (RN-AGUB010-007, DEC-005)
7. Inserir fatura: SQLCODE 0 continua, -803 rejeita, outros códigos abortam. Atualizar última leitura/data apenas se não impedida; SQLCODE 0 é suficiente mesmo sem teste de linhas afetadas. (RN-AGUB010-008, RN-AGUB010-009, DEC-006)
8. Registro não detalhe também é tratado conforme os campos redefinidos; status de READ diferente de EOF não tem tratamento funcional definido. (RN-AGUB010-013, RN-AGUB010-014)

## Leituras e escritas por tabela
- `AGU_LIGACAO`: ler categoria, situação, esgoto e última leitura por ligação; em leitura não impedida atualizar `NR_ULT_LEITURA` e `DT_ULT_LEITURA`. Mapeiam para `ligacao.ultima_leitura` e `ligacao.data_leitura`, conforme `dicionario-novo.md`. (RN-AGUB010-003, RN-AGUB010-009)
- `AGU_FATURA`: leitura da média real por ligação e referência mínima; inserir ligação, referência, vencimento, consumo, valores de água/esgoto/total, multa/juros zero e situação aberta. Campos mapeados em `dicionario-novo.md`; `IN_LEITURA` não tem destino (DEC-012). (RN-AGUB010-006, RN-AGUB010-008, DEC-012)
- `fatura.id` obrigatório e sem origem legada e `fatura.canal_envio` obrigatório sem regra/origem explícita: estratégia/valor não definido, dependências DEC-014/DEC-015; não inventar valores. A tabela/registro de rejeitos não é migrada (DEC-013).

## Transação e falhas
- Erros fatais cobertos exibem mensagem e SQLCODE, executam rollback e retornam 16. Rejeições de negócio não seguem o fluxo fatal. (RN-AGUB010-011)
- No encerramento tenta COMMIT e CLOSE sem verificar SQLCODE/FILE STATUS; não declarar confirmação efetiva. (RN-AGUB010-015, DEC-009)
- Não definir resultado para conversão fracionária ou overflow de AVG além da decisão DEC-011; a precisão de valores acima do domínio dos campos tarifários segue DEC-008. (RN-AGUB010-006, RN-AGUS020-003, RN-AGUS020-005, RN-AGUS020-007, DEC-008, DEC-011)

## Mensagens
- Preservar mensagens funcionais especificadas: `ERRO NA ABERTURA DOS ARQUIVOS`, `ARQUIVO SEM CABECALHO`, `LEITURA MENOR QUE A ANTERIOR`, `CATEGORIA SEM TARIFA`, `FATURA JA EMITIDA NA REFERENCIA`, `ERRO AO GRAVAR FATURA`, `ERRO AO ATUALIZAR LIGACAO`, `AGUB010 ARQUIVO SEM TRAILER` e `AGUB010 QUANTIDADE DIFERENTE DO TRAILER`. (RN-AGUB010-001 a RN-AGUB010-003, RN-AGUB010-005, RN-AGUB010-007 a RN-AGUB010-009, RN-AGUB010-002)
- Contadores exibem lidos, faturados e rejeitados conforme as regras. (RN-AGUB010-012)

## Pendências
- Decisões fechadas, mas sem solução técnica especificada nos insumos: conversão/overflow da média (DEC-011), identificador de fatura (DEC-014) e canal de envio (DEC-015).
- Nenhum comportamento alternativo de READ não EOF ou notificação de rejeição foi definido; não ampliar a regra. (RN-AGUB010-014, DEC-013)
