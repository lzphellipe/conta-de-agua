**Status:** Rascunho

# US-02 — Calcular tarifas da fatura

**Como** responsável pelo faturamento, **quero** calcular água, esgoto e total segundo categoria e consumo, **para** compor a fatura com as tarifas confirmadas.

## Regras
1. Zerar saídas; encaminhar categorias residenciais e sociais ao cálculo residencial e comerciais ao comercial; categoria não reconhecida retorna 8 sem totalizar. (RN-AGUS020-001, RN-AGUS020-002)
2. Residencial/social: mínimo 30,00; faixas acima de 10 e acima de 20 usam os excedentes a 4,55 e 7,85; consumo negativo permanece no mínimo. Social recebe 50% de desconto somente até 20, inclusive. (RN-AGUS020-003, RN-AGUS020-004, DEC-003)
3. Comercial: mínimo 55,00; acima de 10 acrescenta excedente a 9,20. (RN-AGUS020-005)
4. Com esgoto indicado, esgoto é 80% da água arredondado a duas casas; total é água mais esgoto quando retorno é zero. Resultados além da capacidade não são definidos pelo fonte. (RN-AGUS020-006, RN-AGUS020-007, DEC-008)

## Critérios de aceite

Cenário: Tarifas residencial e social por faixa
**Dado** categoria `R` ou `S` e consumo 10, 11, 20 ou 21
**Quando** calcula a água antes do desconto social
**Então** os valores são respectivamente 30,00, 34,55, 75,50 e 83,35; consumo negativo permanece em 30,00. (RN-AGUS020-001, RN-AGUS020-003)

Cenário: Limite do desconto social
**Dado** categoria `S` e consumo 20 ou 21
**Quando** calcula o desconto
**Então** aplica 50% para 20 e não aplica para 21. (RN-AGUS020-004, DEC-003)

Cenário: Tarifa comercial
**Dado** categoria `C` e consumo 10, 11 ou negativo
**Quando** calcula água
**Então** os valores são 55,00, 64,20 e 55,00, respectivamente. (RN-AGUS020-005)

Cenário: Categoria não reconhecida
**Dado** categoria diferente de `R`, `S` e `C`
**Quando** calcula
**Então** retorna 8 e mantém água, esgoto e total zerados; categoria reconhecida segue seu cálculo. (RN-AGUS020-001, RN-AGUS020-002)

Cenário: Esgoto e total
**Dado** retorno zero e indicador de esgoto `S` ou diferente de `S`
**Quando** totaliza
**Então** para `S`, esgoto é 80% da água arredondado a duas casas; caso contrário é zero; total é água mais esgoto. (RN-AGUS020-006, RN-AGUS020-007)

Cenário: Capacidade dos campos de valores
**Dado** resultado dentro ou acima da capacidade de água ou total
**Quando** calcula a tarifa
**Então** dentro da capacidade usa a fórmula; acima não presume valor armazenado, que depende do ambiente não especificado. (RN-AGUS020-003, RN-AGUS020-005, RN-AGUS020-007, DEC-008)

## Fora desta história
- Definir uma política nova de overflow ou alterar o limite do desconto social sem decisão adicional. (DEC-003, DEC-008)
- Transporte da saída, persistência da fatura e decisão sobre confirmação de transação, cobertos por US-01.
