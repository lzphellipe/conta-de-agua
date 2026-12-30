**Status:** Rascunho

# US-01 — Processar leituras e gerar faturas

**Como** responsável pelo processamento de leituras, **quero** validar cada registro e gerar a fatura quando elegível, **para** faturar o consumo da ligação conforme as regras confirmadas.

## Regras
1. Abrir os arquivos de entrada e saída e validar cabeçalho; processar até EOF ou trailer, com EOF prevalecendo na conferência do trailer. (RN-AGUB010-001, RN-AGUB010-002)
2. Tratar cada registro não trailer como leitura, sem exigir tipo detalhe; buscar ligação e só avançar com situação ativa. (RN-AGUB010-003, RN-AGUB010-004, RN-AGUB010-013)
3. Calcular consumo por ocorrência; em leitura impedida estimar pela média real desde a referência inicial, sem limite superior, usando 10 quando a média for zero. (RN-AGUB010-005, RN-AGUB010-006, DEC-011)
4. Calcular tarifa pelo serviço tarifário; rejeitar retorno diferente de zero. (RN-AGUB010-007, RN-AGUS020-001 a RN-AGUS020-007, DEC-005)
5. Gravar fatura ativa, com multa e juros iniciais zero; duplicidade é rejeição. Atualizar a última leitura apenas para leitura não impedida. (RN-AGUB010-008, RN-AGUB010-009, DEC-006)
6. Rejeições não devem criar registros persistentes de rejeito no modelo novo; o destino de `IN_LEITURA` não é definido. (DEC-012, DEC-013)
7. Erros fatais executam rollback e retornam 16; as conferências de quantidade, contadores e encerramento seguem as regras, sem presumir sucesso de COMMIT/CLOSE. (RN-AGUB010-002, RN-AGUB010-011, RN-AGUB010-012, RN-AGUB010-014, RN-AGUB010-015)

## Critérios de aceite

Cenário: Arquivo de entrada não abre
**Dado** que um dos arquivos não abre com status `00`
**Quando** o lote inicia
**Então** aborta com `ERRO NA ABERTURA DOS ARQUIVOS`, rollback e retorno 16. (RN-AGUB010-001, RN-AGUB010-011)

Cenário: Cabeçalho e fim do lote
**Dado** que a primeira leitura é EOF ou não é cabeçalho
**Quando** o cabeçalho é validado
**Então** aborta com `ARQUIVO SEM CABECALHO`; com cabeçalho válido e EOF antes do trailer informa `AGUB010 ARQUIVO SEM TRAILER`, retorno 8 e encerra normalmente. (RN-AGUB010-001, RN-AGUB010-002)

Cenário: Quantidade do trailer
**Dado** trailer cuja quantidade difere dos registros lidos
**Quando** o lote termina sem EOF anterior
**Então** informa `AGUB010 QUANTIDADE DIFERENTE DO TRAILER`, retorno 4 e ainda tenta COMMIT; quantidade igual não gera divergência. (RN-AGUB010-002)

Cenário: Condição de execução de ENCARGOS no JCL
**Dado** retorno BAIXA maior que 8, ou exatamente 8
**Quando** o JCL avalia `COND=(8,LT,BAIXA)`
**Então** ignora ENCARGOS somente para retorno maior que 8. (RN-AGUB030-001)

Cenário: Status de READ não EOF
**Dado** que READ retorna erro diferente de EOF
**Quando** não há tratamento próprio definido para esse status
**Então** não se presume resposta funcional além do fluxo descrito na regra. (RN-AGUB010-014)

Cenário: Registro não trailer que não é detalhe
**Dado** registro após o cabeçalho com tipo diferente de detalhe e trailer
**Quando** o laço o processa
**Então** trata-o como leitura usando os campos redefinidos como detalhe, sem validar tipo detalhe. (RN-AGUB010-013)

Cenário: Elegibilidade e parada após rejeição
**Dado** ligação ativa encontrada, inativa, inexistente ou erro SQL
**Quando** a ligação é consultada e o registro é tratado
**Então** a ativa prossegue, inativa/inexistente rejeita com a mensagem correspondente, erro SQL aborta, e qualquer rejeição impede etapas posteriores. (RN-AGUB010-003, RN-AGUB010-004)

Cenário: Consumo por ocorrência
**Dado** ocorrência impedida, troca, leitura menor ou outra ocorrência
**Quando** o consumo é apurado
**Então** impedida estima, troca usa leitura atual, leitura menor rejeita e demais usam diferença. (RN-AGUB010-005)

Cenário: Média estimada de leituras reais
**Dado** referência inicial da consulta e faturas antes, igual e depois dela
**Quando** calcula a média de leituras reais
**Então** exclui referência anterior, inclui a igual e posteriores sem limite superior, usa 10 se média for zero e move média não nula para consumo; conversão/overflow segue DEC-011. (RN-AGUB010-006, DEC-011)

Cenário: Cálculo tarifário e gravação da fatura
**Dado** retorno do cálculo zero, diferente de zero, duplicidade -803 ou outro SQLCODE no INSERT
**Quando** o registro chega ao cálculo e à gravação
**Então** retorno zero usa valores devolvidos e grava fatura aberta com multa/juros zero; retorno não zero e -803 rejeitam; demais SQLCODE abortam. (RN-AGUB010-007, RN-AGUB010-008, RN-AGUS020-002, DEC-005)

Cenário: Atualizar última leitura
**Dado** leitura não impedida ou impedida após gravação bem-sucedida
**Quando** atualiza a ligação
**Então** só a não impedida altera leitura/data; SQLCODE 0 conta como sucesso mesmo sem linha afetada, e outro código aborta. (RN-AGUB010-009, DEC-006)

Cenário: Destinos de rejeição e tipo de leitura
**Dado** leitura rejeitada ou com tipo real/estimada
**Quando** o modelo novo processa os dados
**Então** não persiste registro de rejeito (DEC-013), não inventa notificação alternativa e não preserva tipo sem destino definido (DEC-012).

Cenário: Contadores e encerramento
**Dado** processamento não fatal ou erro fatal coberto
**Quando** o registro ou lote é encerrado
**Então** conta lidos, faturados e rejeitados conforme regras, incluindo faturado para leitura impedida não rejeitada; erro fatal exibe mensagem/SQLCODE, faz rollback e retorna 16, e encerramento normal tenta COMMIT/CLOSE sem garantia de sucesso. (RN-AGUB010-011, RN-AGUB010-012, RN-AGUB010-015, DEC-009)

## Fora desta história
- Impressão de contas, cadastro de clientes, rotina AGUX900 e implementação de notificação alternativa de rejeições.
- Definição da conversão da média fracionária/overflow e destino de identificador/canal de envio: dependências DEC-011, DEC-014 e DEC-015.
