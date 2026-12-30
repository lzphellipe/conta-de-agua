# Paridade

| RN | Resultado | História | Prova |
| --- | --- | --- | --- |
| RN-AGUB010-001 | COBERTA | US-01 | abertura: status diferente de `00` exige mensagem de abertura e fatal; cabeçalho: EOF ou não cabeçalho exige `ARQUIVO SEM CABECALHO` e rollback/retorno 16. |
| RN-AGUB010-002 | COBERTA | US-01 | EOF prevalece sobre trailer e define retorno 8 com `AGUB010 ARQUIVO SEM TRAILER`; sem EOF, quantidade declarada diferente de lidos define retorno 4 e ainda tenta COMMIT; quantidade igual não diverge. |
| RN-AGUB010-003 | COBERTA | US-01 | consulta por ligação exige situação `A`: ativa prossegue, inativa dá rejeição, SQLCODE 100 dá não cadastrada e outro SQLCODE aborta com rollback/16. |
| RN-AGUB010-004 | COBERTA | US-01 | rejeição interrompe apuração, cálculo, gravação e atualização subsequentes; o cenário de elegibilidade declara que qualquer rejeição impede etapas posteriores. |
| RN-AGUB010-005 | COBERTA | US-01 | ordem preservada: impedida estima, troca usa medidor atual, menor que anterior rejeita e demais usam diferença; para igual usa diferença zero. |
| RN-AGUB010-006 | COBERTA | US-01 | impedida usa leituras reais da mesma ligação desde referência inicial inclusive, sem teto; nulo vira zero, zero vira consumo 10 e a conversão/overflow permanece DEC-011. |
| RN-AGUB010-007 | COBERTA | US-01 | retorno não zero é rejeitado como categoria sem tarifa; retorno zero usa água, esgoto e total da rotina, com fórmulas detalhadas em US-02 e delegação DEC-005. |
| RN-AGUB010-008 | FORA | | DEC-012 fechada determina não preservar o tipo `IN_LEITURA`; o restante da gravação da fatura permanece coberto pela US-01. |
| RN-AGUB010-009 | COBERTA | US-01 | só leitura não impedida atualiza leitura/data; SQLCODE 0 conta como sucesso mesmo sem contar linhas e outros códigos abortam, conforme DEC-006. |
| RN-AGUB010-010 | FORA | | DEC-013 fechada determina não migrar/persistir registros de rejeição no modelo novo; o registro próprio de `REJEITOS` fica fora. |
| RN-AGUB010-011 | COBERTA | US-01 | erro fatal cobre mensagem/SQLCODE, rollback e retorno 16; as histórias aplicam o mesmo abortador antes de prosseguir. |
| RN-AGUB010-012 | COBERTA | US-01 | reproduz contagens de lidos, faturados e rejeitados e inclui o faturado para impedida não rejeitada; os totais são exibidos no fechamento. |
| RN-AGUB010-013 | COBERTA | US-01 | todo registro não trailer é tratado como leitura e usa campos redefinidos de detalhe, sem exigir tipo detalhe. |
| RN-AGUB010-014 | COBERTA | US-01 | o status de READ não EOF não recebe tratamento funcional próprio e fica explicitamente fora de uma resposta presumida pela história. |
| RN-AGUB010-015 | COBERTA | US-01 | fecha após tentar COMMIT e CLOSE sem testar SQLCODE/FILE STATUS, exibindo totais e sem declarar sucesso de COMMIT/CLOSE. |
| RN-AGUB030-001 | COBERTA | US-03 | preserva `COND=(8,LT,BAIXA)`: ignora ENCARGOS somente acima de 8; data vazia aborta/16 e não vazia não valida formato; COMMIT não é declarado confirmado pela DEC-009. |
| RN-AGUB030-002 | COBERTA | US-03 | condição reproduz situação `A` ou `V` e vencimento estritamente anterior à data, em ligação/referência; SQLCODE 100 encerra e outros erros abortam. |
| RN-AGUB030-003 | COBERTA | US-03 | situação `A` aplica multa 2% com ROUNDED; `V` preserva multa; juros e total seguem os cálculos sem arredondamento explícito; UPDATE com chave ligação/referência só conta após SQLCODE 0 e DEC-010 limita persistência efetiva. |
| RN-AGUB030-004 | COBERTA | US-04 | exige ligação ativa, categoria diferente de `S`, pelo menos duas faturas `V` e atraso estritamente maior que 30; 30 não conta e 31 conta, com SQLCODE 100 encerrando e outros erros abortando. |
| RN-AGUB030-005 | COBERTA | US-04 | para cada ligação selecionada reproduz UPDATE para `C`, chamada `AGUX900` com ligação/data e contador na sequência, sem condicionar a confirmação do UPDATE/chamada pela DEC-002. |
| RN-AGUB040-001 | COBERTA | US-05 | qualquer status diferente de `00` em PAGTOS ou REJEITOS exige mensagem fatal, rollback e término com 16, sem entrar no processamento. |
| RN-AGUB040-002 | COBERTA | US-05 | consulta por ligação/referência: 100 rejeita não encontrada, outro não zero aborta e 0 segue; situação `P` prevalece sobre valor menor e só os demais casos seguem para baixa. |
| RN-AGUB040-003 | FORA | | DEC-013 fechada determina não persistir registros de rejeição no modelo novo; o WRITE em `REJEITOS` e seu status não são transportados. |
| RN-AGUB040-004 | COBERTA | US-05 | aceita pagamento maior ou igual ao total, grava situação `P`, data e valor integral recebido; UPDATE não zero aborta antes de contar ou religar. |
| RN-AGUB040-005 | COBERTA | US-05 | conta faturas `V`: zero tenta ligar `C` para `A`; SQLCODE 0/100 é tolerado no UPDATE e outros códigos abortam; contagem positiva não religa. |
| RN-AGUB040-006 | COBERTA | US-05 | após EOF tenta COMMIT sem validar SQLCODE e fecha/totaliza; falha chama rollback, retorno 16 e encerra imediatamente conforme DEC-004, sem prosseguir. |
| RN-AGUS020-001 | COBERTA | US-02 | inicializa saídas; encaminha `R`/`S` ao residencial e `C` ao comercial, sem adicionar categoria além dessas. |
| RN-AGUS020-002 | COBERTA | US-02 | categoria diferente de `R`, `S` e `C` retorna 8 e mantém água/esgoto/total zerados, sem totalizar. |
| RN-AGUS020-003 | COBERTA | US-02 | residencial/social reproduz mínimo 30 até 10, acresce 4,55 acima de 10 até 20 e 7,85 acima de 20; consumo negativo permanece mínimo e overflow permanece DEC-008. |
| RN-AGUS020-004 | COBERTA | US-02 | social aplica 50% somente quando consumo <= 20, incluindo 20; para 21 ou mais não aplica, conforme DEC-003. |
| RN-AGUS020-005 | COBERTA | US-02 | comercial reproduz mínimo 55 até 10 e acrescenta 9,20 por unidade acima de 10; negativo permanece no mínimo e overflow permanece DEC-008. |
| RN-AGUS020-006 | COBERTA | US-02 | com retorno zero e indicador `S`, esgoto é 80% da água arredondado a duas casas; outro indicador mantém esgoto zero. |
| RN-AGUS020-007 | COBERTA | US-02 | total é água mais esgoto somente na totalização com retorno zero; soma acima da capacidade fica sem resultado presumido pela DEC-008. |
