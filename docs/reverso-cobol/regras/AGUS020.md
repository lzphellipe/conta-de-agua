# Regras — AGUS020

## RN-AGUS020-001 — Encaminhar o cálculo conforme a categoria
- **Tipo:** cálculo
- **Regra:** O programa zera os valores de água, esgoto, total e retorno; para categoria residencial (`R`) ou social (`S`), executa o cálculo residencial; para categoria comercial (`C`), executa o cálculo comercial.
- **Condições:** avaliação da categoria pela ordem dos `WHEN`.
- **Exceções:** categoria não reconhecida segue `WHEN OTHER`; o retorno é tratado em RN-AGUS020-002.
- **Fonte:** `cbl/AGUS020.cbl:15-22`
- **Trecho:** `MOVE ZERO TO CAL-VL-AGUA CAL-VL-ESGOTO CAL-VL-TOTAL`
- **Fonte:** `cbl/AGUS020.cbl:18-22`
- **Trecho:** `WHEN CAL-RESIDENCIAL`
- **Fonte:** `cbl/AGUS020.cbl:19-20`
- **Trecho:** `WHEN CAL-SOCIAL`
- **Fonte:** `cbl/AGUS020.cbl:21-22`
- **Trecho:** `WHEN CAL-COMERCIAL`
- **Fatos:** COND-AGUS020-18, COND-AGUS020-19, COND-AGUS020-21
- **Confiança:** alta

## RN-AGUS020-002 — Informar categoria não reconhecida
- **Tipo:** validação
- **Regra:** Para categoria diferente de `R`, `S` ou `C`, o programa define `CAL-RETORNO` como 8. Como a totalização só é chamada quando o retorno é zero, os valores de saída de água, esgoto e total permanecem zerados.
- **Condições:** `WHEN OTHER`; os campos de saída são zerados antes da seleção.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:15-16`
- **Trecho:** `MOVE ZERO TO CAL-VL-AGUA CAL-VL-ESGOTO CAL-VL-TOTAL`
- **Fonte:** `cbl/AGUS020.cbl:23-24`
- **Trecho:** `MOVE 8 TO CAL-RETORNO`
- **Fonte:** `cbl/AGUS020.cbl:26-27`
- **Trecho:** `IF CAL-RETORNO = 0`
- **Fatos:** COND-AGUS020-23, FIXO-AGUS020-24
- **Confiança:** alta

## RN-AGUS020-003 — Calcular água para residencial e social por faixas
- **Tipo:** cálculo
- **Regra:** O cálculo residencial começa pela tarifa mínima de R$ 30,00. Até 10 unidades de consumo, inclusive, mantém esse valor; acima de 10 e até 20, acrescenta o excedente sobre 10 à tarifa média de R$ 4,55 por unidade; acima de 20, acrescenta 10 unidades à tarifa média e o excedente sobre 20 à tarifa alta de R$ 7,85 por unidade. Assim, consumo negativo também mantém a tarifa mínima, pois não há validação de limite inferior neste trecho. Essas fórmulas e seus resultados são limitados ao domínio representável por `CAL-VL-AGUA`, que vai até R$ 9.999.999,99 (`PIC S9(07)V99 COMP-3`). Na faixa alta, o valor representado é `75,50 + (consumo - 20) * 7,85` somente quando essa conta não ultrapassa R$ 9.999.999,99; o maior consumo inteiro nessa faixa que fica dentro do limite é 1.293.895, produzindo R$ 9.999.994,25. Nas faixas baixa e média, o resultado cabe na capacidade para todo consumo inteiro até 20 e também para consumo negativo; na categoria social, o desconto subsequente ocorre apenas nessas faixas e não altera a representabilidade. Acima desses limites de resultado, a atribuição não tem `ON SIZE ERROR`; o valor armazenado não é determinado pelo fonte e fica preservado em DEC-008, sem afirmar comportamento de compilador.
- **Condições:** categoria `R` ou `S`; para a faixa alta, consumo maior que 20; caso contrário, para a faixa média, consumo maior que 10.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:31-43`
- **Trecho:** `COMPUTE WS-EXCEDENTE = CAL-CONSUMO - TAR-FAIXA-MEDIA`
- **Fonte:** `cpy/AGUTARI.cpy:5-6`
- **Trecho:** `05  TAR-FAIXA-MINIMA        PIC 9(03)      VALUE 10.`
- **Fonte:** `cpy/AGUTARI.cpy:6-6`
- **Trecho:** `05  TAR-FAIXA-MEDIA         PIC 9(03)      VALUE 20.`
- **Fonte:** `cpy/AGUTARI.cpy:7-7`
- **Trecho:** `05  TAR-RES-MINIMO          PIC 9(05)V99   VALUE 30.00.`
- **Fonte:** `cpy/AGUTARI.cpy:8-8`
- **Trecho:** `05  TAR-RES-MEDIA           PIC 9(03)V99   VALUE 4.55.`
- **Fonte:** `cpy/AGUTARI.cpy:9-9`
- **Trecho:** `05  TAR-RES-ALTA            PIC 9(03)V99   VALUE 7.85.`
- **Fonte:** `cpy/AGUCALC.cpy:11-11`
- **Trecho:** `10  CAL-CONSUMO         PIC S9(07)     COMP-3.`
- **Fonte:** `cpy/AGUCALC.cpy:13-13`
- **Trecho:** `10  CAL-VL-AGUA         PIC S9(07)V99  COMP-3.`
- **Fatos:** COND-AGUS020-33, CALC-AGUS020-34, CALC-AGUS020-35, COND-AGUS020-40, CALC-AGUS020-41, CALC-AGUS020-42
- **Confiança:** média (o resultado armazenado acima da capacidade depende de compilador/opções, não especificados no pacote; DEC-008)

## RN-AGUS020-004 — Aplicar desconto social somente até 20 unidades
- **Tipo:** cálculo
- **Regra:** Para categoria social (`S`) e consumo que não seja maior que 20 (isto é, até 20 inclusive), o programa multiplica o valor de água já calculado pela tarifa de desconto social de 0,50. Para consumo acima de 20, este trecho não aplica o desconto.
- **Condições:** `CAL-SOCIAL` e `CAL-CONSUMO NOT > TAR-FAIXA-MEDIA`.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:46-47`
- **Trecho:** `IF CAL-SOCIAL AND CAL-CONSUMO NOT > TAR-FAIXA-MEDIA`
- **Fonte:** `cpy/AGUTARI.cpy:12-12`
- **Trecho:** `05  TAR-DESC-SOCIAL         PIC 9V99       VALUE 0.50.`
- **Fatos:** COND-AGUS020-46, CALC-AGUS020-47
- **Confiança:** alta

## RN-AGUS020-005 — Calcular água comercial acima da tarifa mínima
- **Tipo:** cálculo
- **Regra:** O cálculo comercial começa pela tarifa mínima de R$ 55,00. Para consumo acima de 10, acrescenta ao valor o excedente sobre 10 multiplicado pela tarifa comercial de R$ 9,20 por unidade; até 10, inclusive, mantém somente a tarifa mínima. Não há validação de limite inferior neste trecho. A fórmula comercial do campo de água é limitada ao domínio representável de `CAL-VL-AGUA`, até R$ 9.999.999,99 (`PIC S9(07)V99 COMP-3`): `55,00 + (consumo - 10) * 9,20` vale somente quando essa conta não ultrapassa esse limite. O maior consumo inteiro nessa faixa que fica dentro do limite é 1.086.960, produzindo R$ 9.999.995,00. Na faixa até 10 o resultado mínimo de R$ 55,00 cabe no campo. Acima desse limite de resultado, a atribuição não tem `ON SIZE ERROR`; o valor armazenado não é determinado pelo fonte e fica preservado em DEC-008, sem afirmar comportamento de compilador.
- **Condições:** categoria `C`; acréscimo somente se o consumo for maior que 10.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:49-55`
- **Trecho:** `COMPUTE WS-EXCEDENTE = CAL-CONSUMO - TAR-FAIXA-MINIMA`
- **Fonte:** `cpy/AGUTARI.cpy:5-5`
- **Trecho:** `05  TAR-FAIXA-MINIMA        PIC 9(03)      VALUE 10.`
- **Fonte:** `cpy/AGUTARI.cpy:10-11`
- **Trecho:** `05  TAR-COM-MINIMO          PIC 9(05)V99   VALUE 55.00.`
- **Fonte:** `cpy/AGUTARI.cpy:11-11`
- **Trecho:** `05  TAR-COM-EXCEDENTE       PIC 9(03)V99   VALUE 9.20.`
- **Fonte:** `cpy/AGUCALC.cpy:11-13`
- **Trecho:** `10  CAL-CONSUMO         PIC S9(07)     COMP-3.`
- **Fatos:** COND-AGUS020-52, CALC-AGUS020-53, CALC-AGUS020-54
- **Confiança:** média (o resultado armazenado acima da capacidade depende de compilador/opções, não especificados no pacote; DEC-008)

## RN-AGUS020-006 — Calcular esgoto quando indicado
- **Tipo:** cálculo
- **Regra:** Na totalização, se `CAL-TEM-ESGOTO` for `S`, o valor de esgoto é 80% do valor de água, com arredondamento para o campo de duas casas decimais `CAL-VL-ESGOTO` (`PIC S9(07)V99 COMP-3`; tarifa em `AGUTARI.cpy:13`, campo em `AGUCALC.cpy:14`). Se o indicador não for `S`, o esgoto permanece zero, conforme a inicialização de RN-AGUS020-001.
- **Condições:** retorno igual a zero para executar a totalização; indicador de esgoto igual a `S` para calcular o valor.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:26-27`
- **Trecho:** `IF CAL-RETORNO = 0`
- **Fonte:** `cbl/AGUS020.cbl:59-61`
- **Trecho:** `COMPUTE CAL-VL-ESGOTO ROUNDED =`
- **Fonte:** `cbl/AGUS020.cbl:59-59`
- **Trecho:** `IF CAL-TEM-ESGOTO = 'S'`
- **Fonte:** `cpy/AGUTARI.cpy:13-13`
- **Trecho:** `05  TAR-PERC-ESGOTO         PIC 9V99       VALUE 0.80.`
- **Fonte:** `cpy/AGUCALC.cpy:14-14`
- **Trecho:** `10  CAL-VL-ESGOTO       PIC S9(07)V99  COMP-3.`
- **Fatos:** COND-AGUS020-26, COND-AGUS020-59, CALC-AGUS020-60
- **Confiança:** alta

## RN-AGUS020-007 — Somar água e esgoto no total
- **Tipo:** cálculo
- **Regra:** Ao executar a totalização (retorno igual a zero), o programa define o total como a soma do valor de água e do valor de esgoto. Água, esgoto e total são `PIC S9(07)V99 COMP-3`, com máximo positivo de R$ 9.999.999,99 (`AGUCALC.cpy:13-15`). A fórmula da soma é limitada a essa capacidade: sem esgoto, ela vale enquanto o valor de água não ultrapassa R$ 9.999.999,99; com esgoto indicado, o esgoto é 80% do valor de água arredondado para duas casas decimais, de modo que a soma representável exige valor de água não superior a R$ 5.555.555,55. Nesse domínio, por exemplo, consumo comercial 603.868 resulta em água R$ 5.555.548,60 e esgoto R$ 4.444.438,88, cuja soma R$ 9.999.987,48 cabe no total. A soma não tem `ON SIZE ERROR`; quando a soma excede o limite, o valor armazenado não é determinado pelo fonte e fica preservado em DEC-008, sem afirmar comportamento de compilador.
- **Condições:** `CAL-RETORNO = 0`, que habilita a chamada da totalização.
- **Exceções:** nenhuma encontrada.
- **Fonte:** `cbl/AGUS020.cbl:26-27`
- **Trecho:** `IF CAL-RETORNO = 0`
- **Fonte:** `cbl/AGUS020.cbl:63-63`
- **Trecho:** `COMPUTE CAL-VL-TOTAL = CAL-VL-AGUA + CAL-VL-ESGOTO`
- **Fatos:** COND-AGUS020-26, CALC-AGUS020-63
- **Confiança:** média (o resultado armazenado acima da capacidade depende de compilador/opções, não especificados no pacote; DEC-008)
