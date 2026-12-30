# ADR-002: arredondamento e retorno do lote

- **Data:** 2026-12-30
- **Estado:** adotada pelo contrato desta correção (itens C1, C2 e C4)

## Contexto

O sistema novo diferia do COBOL em três pontos:

- **Tarifa social:** a metade do valor da água pode ter três casas. O Java
  exigia duas casas exatas, dava erro 500 e desfazia o lote.
- **Média de consumo:** o Java arredondava 15,5 para 16.
- **Fim do lote:** sem a quantidade do trailer, o Java devolvia 0, como se
  estivesse tudo certo.

## Decisão

**Cada conta segue a regra do COBOL.** Não há um arredondamento único.

| Conta | Regra | Prova |
| --- | --- | --- |
| Água da tarifa social | Corta em duas casas | `cbl/AGUS020.cbl:46-48`, sem `ROUNDED` |
| Esgoto | Arredonda em duas casas, com meio centavo para cima | `cbl/AGUS020.cbl:60-61`, com `ROUNDED` |
| Média de consumo | Descarta a fração; se der zero, usa 10 | `cbl/AGUB010.cbl:37` e `:136-152` |

Exemplo, social com 15 m³ e esgoto: a água dá 26,375 e vira 26,37. O esgoto é
80% de 26,37, ou 21,096, e vira 21,10. O total é 47,47.

**O lote avisa quando a quantidade não confere**, como em
`cbl/AGUB010.cbl:220-230`:

| Situação | `codigoRetorno` | `mensagemRetorno` |
| --- | --- | --- |
| Quantidade igual à de leituras | 0 | `null` |
| Quantidade diferente | 4 | `QUANTIDADE DIFERENTE DO TRAILER` |
| Quantidade não informada | 8 | `ARQUIVO SEM TRAILER` |

Nos três casos a resposta é HTTP 200 e as faturas são gravadas. O COBOL também
confirma a gravação (`COMMIT`) com retorno 4 ou 8.

## Alternativas

| Alternativa | Por que não |
| --- | --- |
| Arredondar a água da tarifa social | 15 m³ daria 26,38, um centavo a mais que o COBOL |
| Calcular o esgoto antes de cortar a água | Daria 21,10 neste exemplo, mas o COBOL usa a água já cortada |
| Desfazer o lote com código 4 ou 8 | O COBOL grava as faturas nesses casos |
| Responder com erro HTTP | Quem chama poderia entender que nada foi gravado e reenviar |
| Tornar a quantidade obrigatória | Mudaria a API; o COBOL trata a falta como aviso |

## Consequências

- Quem usa a API precisa olhar `codigoRetorno`; HTTP 200 não basta.
- Quem não enviava `quantidadeTrailer` recebia 0 e passa a receber 8.
- Código 4 ou 8 não pede reenvio do lote inteiro: as faturas já foram gravadas.
  O certo é conferir a quantidade na origem e enviar só as leituras que faltaram.
- Faturas já gravadas não são recalculadas.
- O descarte da fração da média vem do `AVG` de `INTEGER` no DB2 e do campo
  `WS-MEDIA`, que não tem casas decimais. A DEC-011 pedia para preservar esse
  comportamento; falta comparar com uma execução no ambiente real do legado.
