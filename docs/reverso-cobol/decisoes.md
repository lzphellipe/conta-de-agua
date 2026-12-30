# Decisões

<!-- Uma por bloco. Só a pessoa fecha.
## DEC-nnn — título
- **Pergunta:**
- **Opções:** A) … B) …
- **Recomendação:**
- **Regras afetadas:** RN-…
- **Estado:** aberta
- **Resposta:**
- **Decidido por:**
-->

## DEC-001 — Formato da data de processamento
- **Pergunta:** A data WS-DATA-PROC não vazia deve ser validada antes dos cursores, além do teste atual de espaços?
- **Opções:** A) Não: manter o comportamento legado; a execução SQL trata datas inválidas. B) Sim: validar formato e validade da data e abortar antes de abrir os cursores.
- **Recomendação:** A, até o responsável pelo processo definir a validação adicional; o programa só testa espaços.
- **Regras afetadas:** RN-AGUB030-001
- **Estado:** fechada
- **Resposta:** A) Não validar formato além de espaços; manter o tratamento legado.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB030

## DEC-002 — Falha no corte da ligação
- **Pergunta:** Se o UPDATE da ligação falhar ou não alterar linha, deve o batch ainda chamar AGUX900 e contar o corte como faz hoje?
- **Opções:** A) Sim: preservar a sequência atual, sem verificar SQLCODE/linhas afetadas antes da chamada e da contagem. B) Não: interromper ou tratar o erro antes de chamar AGUX900 e contar o corte.
- **Recomendação:** B para evitar solicitar corte sem confirmação da gravação; confirmar com o responsável pelo processo.
- **Regras afetadas:** RN-AGUB030-005
- **Estado:** fechada
- **Resposta:** A) Preservar a sequência atual: chamar AGUX900 e contar o corte sem verificar resultado.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB030

## DEC-003 — Limite do desconto social
- **Pergunta:** O desconto social de 50% deve deixar de ser aplicado quando o consumo ultrapassa 20 unidades, como faz o código atual?
- **Opções:** A) Sim: mantém o código atual, sem desconto acima de 20. B) Não: aplicar o desconto social também acima de 20 altera o valor de água.
- **Recomendação:** A, até confirmação do responsável, pois esse é o comportamento provado pelo fonte.
- **Regras afetadas:** RN-AGUS020-004
- **Estado:** fechada
- **Resposta:** A) Sim: manter o desconto social somente até consumo 20.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUS020

## DEC-004 — Continuidade após o tratador de erro
- **Pergunta:** Após uma falha que chama 9000-ABORTAR, o processamento deve encerrar imediatamente ou prosseguir no fluxo chamador como o código atual faz?
- **Opções:** A) Encerrar imediatamente após ROLLBACK e RETURN-CODE 16. B) Prosseguir após PERFORM 9000-ABORTAR, como está codificado.
- **Recomendação:** A, pois o tratador é chamado nos caminhos de erro e define código 16; a continuação atual pode executar operações adicionais após o ROLLBACK.
- **Regras afetadas:** RN-AGUB040-001,RN-AGUB040-002,RN-AGUB040-004,RN-AGUB040-005,RN-AGUB040-006
- **Estado:** fechada
- **Resposta:** A) Encerrar imediatamente após ROLLBACK e RETURN-CODE 16.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB040

## DEC-005 — Cálculo tarifário delegado
- **Pergunta:** A análise deve incluir AGUS020 para apurar como categoria, esgoto e consumo produzem os valores de água, esgoto e total?
- **Opções:** A) Sim: analisar AGUS020 e documentar a fórmula efetiva. B) Não: documentar somente a interface e manter a fórmula fora do escopo.
- **Recomendação:** A, pois AGUB010 apenas envia entradas e grava os valores retornados.
- **Regras afetadas:** RN-AGUB010-007
- **Estado:** fechada
- **Resposta:** A) Sim: analisar AGUS020 e documentar as fórmulas efetivas.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB010

## DEC-006 — UPDATE sem ligação correspondente
- **Pergunta:** Como tratar SQLCODE 0 quando o UPDATE da última leitura não afetar nenhuma linha da ligação?
- **Opções:** A) Preservar o comportamento: considerar sucesso com base apenas no SQLCODE. B) Considerar ausência de linha atualizada um erro e reverter a transação.
- **Recomendação:** A, até confirmação do responsável, pois o programa só testa SQLCODE.
- **Regras afetadas:** RN-AGUB010-009
- **Estado:** fechada
- **Resposta:** A) Preservar o comportamento: considerar sucesso apenas pelo SQLCODE.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB010

## DEC-007 — Falha ao gravar registro de rejeição
- **Pergunta:** O que deve ocorrer se WRITE REG-REJEITO falhar?
- **Opções:** A) Preservar o comportamento atual, que não testa o status do WRITE. B) Tratar a falha como fatal, exibir erro e reverter a transação.
- **Recomendação:** A, até confirmação do responsável, para não atribuir ao legado um tratamento que ele não implementa.
- **Regras afetadas:** RN-AGUB010-010
- **Estado:** fechada
- **Resposta:** A) Preservar o comportamento atual, sem testar o status do WRITE.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB010

## DEC-008 — Cálculo excede a capacidade dos campos
- **Pergunta:** Qual resultado deve valer quando água ou total ultrapassam a capacidade positiva de CAL-VL-AGUA/CAL-VL-TOTAL? O fonte não define o valor armazenado nesses casos.
- **Opções:** A) Preservar o comportamento efetivo do compilador e opções em uso, após identificá-los. B) Definir tratamento explícito de overflow e o valor/retorno produzido, alterando o comportamento atual.
- **Recomendação:** A, para preservar o legado, mas é necessário identificar compilador e opções; sem isso o valor armazenado não é comprovável.
- **Regras afetadas:** RN-AGUS020-003,RN-AGUS020-005,RN-AGUS020-007
- **Estado:** fechada
- **Resposta:** A) Preservar o comportamento efetivo do compilador e opções após identificá-los; sem regra nova.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUS020

## DEC-009 — Efetividade da confirmação da transação
- **Pergunta:** A execução do COMMIT no AGUB030 pode ser considerada garantia de que a transação foi confirmada?
- **Opções:** A) Não: preservar apenas o comportamento observado, pois SQLCODE do COMMIT não é testado. B) Sim: tratar a instrução COMMIT como confirmação efetiva, desde que seja comprovado o ambiente de execução.
- **Recomendação:** A, até haver prova do resultado do COMMIT no ambiente efetivo.
- **Regras afetadas:** RN-AGUB030-001
- **Estado:** fechada
- **Resposta:** A) Não: preservar apenas o comportamento observado, pois SQLCODE do COMMIT não é testado.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou tomar a melhor decisao para preservar o legado e retirar o bloqueio”
- **Aberta por:** analista/AGUB030

## DEC-010 — Resultado efetivo de juros e total
- **Pergunta:** Os valores efetivamente armazenados em VL_JUROS e VL_TOTAL podem ser confirmados pelo cálculo e pelo UPDATE sem ROUNDED explícito e sem verificar linhas afetadas?
- **Opções:** A) Não: documentar somente os cálculos executados e o UPDATE emitido, sem garantia do valor persistido. B) Sim: tratar os destinos COMP-3 como prova suficiente do valor efetivo, após confirmar regras de arredondamento e linhas correspondentes.
- **Recomendação:** A, até haver definição do ambiente de compilação e um teste do resultado persistido.
- **Regras afetadas:** RN-AGUB030-003
- **Estado:** fechada
- **Resposta:** A) Não: documentar somente os cálculos executados e o UPDATE emitido, sem garantia do valor persistido.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou tomar a melhor decisao para preservar o legado e retirar o bloqueio”
- **Aberta por:** analista/AGUB030

## DEC-011 — Média fracionária e capacidade de WS-MEDIA
- **Pergunta:** Como a média fracionária deve ser convertida e como deve ser tratado um resultado de AVG que exceda PIC S9(9) COMP de WS-MEDIA?
- **Opções:** A) Preservar o comportamento efetivo do compilador e do DB2 para conversão, arredondamento e excesso de capacidade. B) Definir regra explícita de conversão, arredondamento e tratamento de overflow antes de mover para FAT-CONSUMO.
- **Recomendação:** A, até identificar compilador, opções e conversão DB2/COBOL no ambiente efetivo; o fonte não determina o resultado.
- **Regras afetadas:** RN-AGUB010-006
- **Estado:** fechada
- **Resposta:** A) Preservar o comportamento efetivo do compilador e DB2 para conversão e overflow até identificá-lo.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao de melhor preservacao do legado”
- **Aberta por:** analista/AGUB010

## DEC-012 — Destino do tipo de leitura
- **Pergunta:** O tipo IN_LEITURA (real/estimada) deve ser preservado no modelo novo?
- **Opções:** A) Não preservar esse dado. B) Definir/adicionar um destino para o tipo de leitura.
- **Recomendação:** Não escolher destino nem descartar o dado sem decisão do responsável; dicionario-novo.md não especifica destino para IN_LEITURA.
- **Regras afetadas:** RN-AGUB010-008
- **Estado:** fechada
- **Resposta:** A) Não preservar o tipo IN_LEITURA no modelo novo até haver estrutura explicitamente definida.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao conservadora para destino de dados ausentes”
- **Aberta por:** dados

## DEC-013 — Destino dos registros de rejeição
- **Pergunta:** Onde devem ser preservados os campos gravados em REG-REJEITO?
- **Opções:** A) Não migrar os registros de rejeição. B) Definir uma estrutura de destino e o mapeamento dos campos.
- **Recomendação:** Não presumir tabela nem correspondências: dicionario-novo.md não define estrutura de destino para rejeições.
- **Regras afetadas:** RN-AGUB010-010,RN-AGUB040-003
- **Estado:** fechada
- **Resposta:** A) Não migrar registros de rejeição até a estrutura de destino ser definida.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao conservadora para destino de dados ausentes”
- **Aberta por:** dados

## DEC-014 — Geração de fatura.id
- **Pergunta:** Como gerar o identificador obrigatório de fatura, que não é preenchido por nenhuma coluna legada gravada?
- **Opções:** A) Definir uma geração de identificador no sistema novo. B) Revisar a necessidade/obrigatoriedade da coluna.
- **Recomendação:** Aguardar definição: dicionario-novo.md não especifica estratégia de geração e não há origem legada explícita para fatura.id.
- **Regras afetadas:** 
- **Estado:** fechada
- **Resposta:** A) Definir geração de fatura.id no sistema novo, sem origem legada atribuída.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao conservadora para destino de dados ausentes”
- **Aberta por:** dados

## DEC-015 — Preenchimento de fatura.canal_envio
- **Pergunta:** Como preencher fatura.canal_envio, obrigatório e sem coluna legada gravada correspondente?
- **Opções:** A) Definir uma regra ou valor de preenchimento no sistema novo. B) Revisar a necessidade/obrigatoriedade da coluna.
- **Recomendação:** Aguardar definição: dicionario-novo.md não contém regra nem origem explícita para fatura.canal_envio.
- **Regras afetadas:** 
- **Estado:** fechada
- **Resposta:** A) Definir uma regra ou valor para fatura.canal_envio no sistema novo; não inferir do legado.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Autorizou a decisao conservadora para destino de dados ausentes”
- **Aberta por:** dados

## DEC-016 — Tipo de leitura no modelo novo (substitui a DEC-012)
- **Pergunta:** A média da leitura impedida usa só faturas reais (RN-AGUB010-006). O tipo IN_LEITURA deve voltar a ser guardado no modelo novo?
- **Opções:** A) Sim: guardar em fatura.tipo_leitura (R = REAL, E = ESTIMADA). B) Não: manter a DEC-012, e a média passa a incluir estimativas.
- **Recomendação:** A, porque sem o tipo a regra da média não pode ser cumprida.
- **Regras afetadas:** RN-AGUB010-006,RN-AGUB010-008
- **Estado:** fechada
- **Resposta:** A) Guardar em fatura.tipo_leitura (R = REAL, E = ESTIMADA). Substitui a DEC-012.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Pode fazer direto na main”
- **Aberta por:** dados

## DEC-017 — Valores de fatura.canal_envio (completa a DEC-015)
- **Pergunta:** Quais valores fatura.canal_envio aceita no sistema novo?
- **Opções:** A) CORREIO e EMAIL, escolhidos no lote; sem escolha, CORREIO. B) Um único valor fixo para todas as faturas.
- **Recomendação:** A, porque atende os dois canais sem inventar cadastro de cliente.
- **Regras afetadas:** 
- **Estado:** fechada
- **Resposta:** A) CORREIO e EMAIL. A escolha por lote e o padrão CORREIO são detalhe da implementação, ainda sem confirmação.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Canal de envio pode ser por correio e e-mail”
- **Aberta por:** dados

## DEC-018 — Aviso do corte à área de campo no lugar da AGUX900
- **Pergunta:** Como o sistema novo avisa a área de campo quando corta uma ligação, sem a rotina AGUX900?
- **Opções:** A) Gravar uma ordem de serviço pendente em tabela, junto com o corte. B) Só mudar a situação da ligação, sem aviso.
- **Recomendação:** A, porque o corte não se perde e a integração pode ser feita depois.
- **Regras afetadas:** RN-AGUB030-005
- **Estado:** fechada
- **Resposta:** A) Gravar uma ordem de serviço pendente em tabela, junto com o corte.
- **Decidido por:** Luiz Felipe, 2026-12-30: “Aceito a sugestão de gravar a ordem de serviço pendente em tabela”
- **Aberta por:** dados
