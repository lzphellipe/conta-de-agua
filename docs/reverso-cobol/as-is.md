# AS-IS - conta de agua

## Processo de negocio

O sistema recebe leituras de hidrômetros, valida a ligação e calcula o consumo
da referência. Em seguida, calcula água, esgoto e total da fatura e grava ou
rejeita cada leitura conforme os dados e os erros encontrados.

Depois do vencimento, o lote aplica multa e juros às faturas vencidas. Uma
ligação é enviada a corte quando reúne pelo menos duas faturas vencidas há mais
de 30 dias. Pagamentos posteriores baixam as faturas e podem religar a ligação
quando não restam faturas vencidas.

## Alcance documentado

- **Processos mensais:** faturamento em `AGUB010`.
- **Processos do vencimento:** encargos e corte em `AGUB030`.
- **Pagamentos:** baixa e religação em `AGUB040`.
- **Tarifas:** cálculo residencial, social e comercial em `AGUS020`.
- **Execução:** `AGUMES.jcl` inicia a faturação; `AGUDIA.jcl` executa baixa antes
  de encargos.
- **Fora do escopo:** cadastro de clientes, impressão da conta e `AGUX900`, cuja
  implementação não está no pacote analisado.
- **Fonte ausente:** rotina `AGUX900`, chamada pelo processo de corte.

## Jornada atual

### 1. Faturamento mensal

O lote `AGUB010` abre o arquivo de leituras e o arquivo de rejeições. A entrada
começa por um registro de cabeçalho e termina por EOF ou por um registro
trailer.

Para cada leitura:

1. Consulta a ligação em `AGU.AGU_LIGACAO`.
2. Prossegue somente com situação `A`.
3. Calcula o consumo conforme o tipo da ocorrência:
   - ocorrência real: diferença entre a leitura atual e a última leitura;
   - troca de medidor: usa o valor informado no registro atual;
   - impedida: estima pela média das leituras reais da ligação;
   - leitura menor que a anterior: rejeita.
4. Para impedida, usa consumo 10 quando a média calculada é zero.
5. Chama `AGUS020` para calcular água, esgoto e total.
6. Insere a fatura em `AGU.AGU_FATURA`.
7. Atualiza a última leitura da ligação, exceto para leitura impedida.

Uma ligação não ativa, leitura menor que a anterior, consumo sem tarifa,
duplicidade de fatura ou falha SQL pode impedir as etapas posteriores da leitura.
Rejeições são escritas no arquivo `REJEITOS`.

Ao fechar o lote, conta leituras, faturadas e rejeitadas. Divergência de
quantidade no trailer não aborta o lote. Ausência de trailer define retorno 8;
quantidade divergente define retorno 4.

### 2. Encargos

O JCL diário chama `AGUB040` antes de `AGUB030`. Em `AGUDIA.jcl`, `ENCARGOS`
não é executado quando o retorno de `BAIXA` é maior que 8.

O programa `AGUB030` recebe uma data de processamento. Considera vencidas as
faturas em situação `A` ou `V` cujo vencimento seja anterior à data informada.

Para cada fatura vencida:

- situação `A`: recalcula multa de 2% sobre água mais esgoto;
- situação `V`: preserva a multa já existente;
- calcula juros com taxa fixa de 0,033% ao dia;
- calcula o total pela soma de água, esgoto, multa e juros;
- muda a situação da fatura para `V`.

O cálculo depende da execução e dos campos no ambiente COBOL/DB2; o material
analisado não demonstra o valor efetivamente persistido para todos os casos.

### 3. Corte

Uma ligação é elegível ao corte quando:

- está ativa;
- não pertence à categoria social;
- tem pelo menos duas faturas vencidas;
- cada fatura vencida está atrasada em mais de 30 dias.

Para cada ligação elegível, o sistema muda a situação para `C` e chama
`AGUX900`, passando ligação e data de processamento. O pacote não contém o
fonte nem o comportamento efetivo dessa rotina.

### 4. Pagamento e baixa

O lote `AGUB040` recebe pagamentos e consulta a fatura pela ligação e referência.

Ordem de validação:

1. fatura não encontrada;
2. fatura já paga;
3. pagamento menor que o total;
4. demais casos seguem para baixa.

O pagamento aceito grava situação `P`, a data do pagamento e o valor integral
recebido. Depois, conta as faturas vencidas da ligação:

- quando nenhuma permanece vencida, tenta mudar de `C` para `A`;
- quando existe pelo menos uma fatura vencida, não religa a ligação.

Falhas SQL verificadas causam rollback e retorno 16. Pagamentos rejeitados são
tentados no arquivo `REJEITOS`, mas o código não verifica o status da gravação.

## Tarifas atuais

### Residencial

- consumo até 10 m3: mínimo de R$ 30,00;
- consumo de 11 a 20 m3: R$ 30,00 mais R$ 4,55 por unidade acima de 10;
- consumo acima de 20 m3: R$ 75,50 mais R$ 7,85 por unidade acima de 20;
- consumo negativo mantém a tarifa mínima.

### Social

- recebe a mesma faixa residencial;
- aplica 50% sobre o valor de água somente até consumo 20 m3;
- não aplica desconto acima de 20 m3.

### Comercial

- consumo até 10 m3: mínimo de R$ 55,00;
- consumo acima de 10 m3: R$ 55,00 mais R$ 9,20 por unidade excedente;
- consumo negativo mantém a tarifa mínima.

### Esgoto e total

- com indicador de esgoto `S`, o esgoto é 80% da água, arredondado para duas casas;
- sem indicador `S`, o esgoto permanece zero;
- o total é água mais esgoto.

## Dados

As correspondências documentadas incluem ligação, referência, vencimento,
consumo, valores de água, esgoto, multa, juros e total, situação da fatura,
pagamento e leitura da ligação.

Os seguintes dados não têm destino confirmado no modelo informado:

- `IN_LEITURA`, que identifica leitura real ou estimada;
- registros de rejeição;
- identificador obrigatório `fatura.id`;
- canal de envio obrigatório `fatura.canal_envio`.

As decisões registradas em `decisoes.md` não são decisões técnicas derivadas
do fonte; foram fechadas pela pessoa para preservar o comportamento legado ou
formular o tratamento conservador de lacunas.

## Riscos e lacunas

1. **Trabalho de corte externo não verificado:** `AGUX900` não está no pacote;
   nenhum resultado da chamada é testado antes da contagem do corte.
2. **Resultado efetivo de cálculos não comprovado:** encargos, juros, conversões
   de média e operações próximas à capacidade dos campos podem depender de
   arredondamento, compilador ou opções não identificadas.
3. **Falhas de confirmação não verificadas:** arquivos, COMMIT e CLOSE não são
   todos tratados ou validados pelo código.
4. **Ausência de destino para dados:** tipo de leitura, rejeições e campos
   obrigatórios do modelo novo precisam de decisão antes da migração.
5. **Status de leitura, UPDATE e WRITE não uniformes:** alguns caminhos contam
   sucesso sem verificar linhas afetadas ou status da operação.

## Evidencias da documentação

A análise cobre 4 programas COBOL e 33 regras:

- `AGUB010`: 15 regras;
- `AGUB030`: 5 regras;
- `AGUB040`: 6 regras;
- `AGUS020`: 7 regras.

Há 15 decisões registradas em `decisoes.md`, uma amostra do auditor em
`auditoria/parecer.md` e uma paridade com 33 regras em `paridade.md`.

O parecer do auditor registra `BLOQUEAR` por ausência de confirmação explícita
de contexto limpo. Portanto, a presente documentação não substitui uma revisão
independente aprovada. Ela descreve o comportamento encontrado no fonte e
mantém lacunas como decisões, sem atribuir comportamento presumido ao legado.
