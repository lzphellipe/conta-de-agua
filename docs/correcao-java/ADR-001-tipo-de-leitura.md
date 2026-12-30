# ADR-001: guardar o tipo de leitura na fatura

- **Data:** 2026-12-30
- **Estado:** adotada pelo contrato desta correção (item C3)
- **Decisão da pessoa:** DEC-016, em `docs/reverso-cobol/decisoes.md`, que
  substitui a DEC-012.

## Contexto

Quando não há acesso ao hidrômetro, o COBOL cobra a média das faturas da
ligação desde a mesma referência do ano anterior. Só entram as faturas com
leitura real (`cbl/AGUB010.cbl:136-143`, filtro na linha 141).

O sistema novo não guardava se a leitura era real ou estimada. Por isso, uma
estimativa entrava no cálculo da estimativa seguinte.

## Decisão

- Criar `fatura.tipo_leitura`, obrigatória, com `REAL` ou `ESTIMADA`, na
  migração `V2__add_tipo_leitura.sql`. A `V1` não muda.
- Só a ocorrência `IMPEDIDA` gera `ESTIMADA`. `NORMAL` e `TROCA` geram `REAL`.
- A média usa só faturas `REAL`.
- As linhas que já existem recebem `REAL`. Depois disso, a coluna fica sem
  valor padrão: quem gravar uma fatura precisa informar o tipo.
- A API devolve `tipoLeitura` em cada leitura faturada.

## Alternativas

| Alternativa | Por que não |
| --- | --- |
| Continuar sem guardar o tipo | A média continua diferente da do COBOL |
| Aceitar nulo nas linhas antigas | Mostra o que é desconhecido, mas toda consulta precisa tratar um terceiro caso; o contrato pede coluna obrigatória |
| Manter `REAL` como valor padrão | Uma carga que esqueça o tipo passaria sem erro |
| Guardar `R` e `E`, como no DB2 | As outras colunas do modelo novo usam a palavra inteira |

## Consequências

**Risco das linhas antigas.** `REAL` é uma suposição para as faturas gravadas
antes da `V2`. As que foram estimadas ficam marcadas errado e seguem entrando
na média enquanto estiverem no período consultado. O banco novo, sozinho, não
permite descobrir quais são. É preciso comparar com a origem:

- fatura vinda do legado: usar `AGU_FATURA.IN_LEITURA`, pela ligação e referência;
- fatura gerada pelo sistema novo: usar o lote de leituras enviado, se foi guardado.

**Carga do legado.** A carga precisa levar `AGU_FATURA.IN_LEITURA` para
`fatura.tipo_leitura`:

| Legado | Novo |
| --- | --- |
| `R` | `REAL` |
| `E` | `ESTIMADA` |

Qualquer outro valor deve parar a carga, sem virar `REAL`. Se a carga rodar
depois da `V2` e não informar o tipo, o banco recusa a linha. Se já rodou antes,
os tipos precisam ser corrigidos pela origem antes do próximo lote.

O de-para em `docs/reverso-cobol/dados/de-para.md` ainda mostra `IN_LEITURA` sem
destino. Até ele ser atualizado, vale a tabela acima.
