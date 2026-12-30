**Status:** Rascunho

# Especificação técnica — US-02 Calcular tarifas da fatura

## Entradas e saídas
- Entrada: categoria, indicador de esgoto e consumo da leitura, enviados pelo processo de faturamento. Saída: valor de água, esgoto, total e retorno. (RN-AGUB010-007, RN-AGUS020-001)
- Não definir arquitetura, API ou forma de armazenamento: os insumos não especificam tecnologia. (RN-AGUS020-001)

## Validações na ordem
1. Inicializar água, esgoto, total e retorno. Encaminhar `R`/`S` ao cálculo residencial e `C` ao comercial. (RN-AGUS020-001)
2. Para categoria desconhecida atribuir retorno 8 e não totalizar; saídas permanecem zero. (RN-AGUS020-002)
3. Residencial/social: até 10, mínimo 30,00; acima de 10 até 20, soma excedente a 4,55; acima de 20, soma dez unidades médias e excedente acima de 20 a 7,85. Não impor limite inferior ao consumo. (RN-AGUS020-003)
4. Social: aplicar multiplicador 0,50 somente se consumo não excede 20. (RN-AGUS020-004, DEC-003)
5. Comercial: até 10, mínimo 55,00; acima de 10 soma excedente a 9,20. Não impor limite inferior ao consumo. (RN-AGUS020-005)
6. Com retorno zero, calcular esgoto somente para indicador `S`, a 80% e arredondado a duas casas; totalizar água + esgoto. (RN-AGUS020-006, RN-AGUS020-007)

## Leituras e escritas por tabela
- Este cálculo não tem leitura ou escrita de tabela definida nas regras nem nos insumos; recebe e devolve valores ao processo chamador. (RN-AGUB010-007, RN-AGUS020-001 a RN-AGUS020-007)
- A gravação dos valores da fatura está em US-01 e segue o mapeamento `AGU_FATURA` para `fatura` de `dicionario-novo.md`. (RN-AGUB010-008)

## Transação e falhas
- Retorno 8 para categoria não suportada; não inventar outros códigos de erro. (RN-AGUS020-002)
- Valores calculados excedendo R$ 9.999.999,99 podem ultrapassar os campos representáveis; não afirmar valor final nem instituir política de overflow. (RN-AGUS020-003, RN-AGUS020-005, RN-AGUS020-007, DEC-008)
- Desconto social somente até 20 é comportamento confirmado e fechado em DEC-003; não generalizar para consumo maior. (RN-AGUS020-004, DEC-003)

## Mensagens
- Não há mensagem definida pelo cálculo tarifário; o chamador trata retorno diferente de zero como categoria sem tarifa. (RN-AGUB010-007, RN-AGUS020-002)

## Pendências
- DEC-008 determina preservar o comportamento efetivo do compilador/opções após identificação; o pacote não identifica esse ambiente, portanto o resultado de overflow segue sem especificação verificável.
