# Contrato da correção do sistema novo

Fonte única para os agentes desta correção. O COBOL em `cbl/` é a referência e
não muda. Pedido de Luiz Felipe, 2026-12-29: corrigir direto na `main`, com
agentes em paralelo. Quem muda este contrato é só o maestro.

## Itens

| Id | Hoje | Deve ser | Prova no COBOL |
| --- | --- | --- | --- |
| C1 | Social com 11, 13, 15, 17 ou 19 m³ dá erro 500 e desfaz o lote | Água da tarifa social cortada em duas casas, sem arredondar. 15 m³ com esgoto: água 26,37, esgoto 21,10, total 47,47 | `cbl/AGUS020.cbl:46-48` (sem `ROUNDED`) |
| C2 | Média 15,5 vira 16 | Média com a fração descartada: 15,5 vira 15. Se o inteiro der zero, usa 10 | `cbl/AGUB010.cbl:37`, `:136-152`; no DB2, `AVG` de `INTEGER` perde a fração |
| C3 | Média inclui faturas estimadas | Só faturas com leitura real entram na média | `cbl/AGUB010.cbl:141` |
| C4 | Lote sem quantidade do trailer devolve 0 | Devolve 8 e avisa. Quantidade diferente devolve 4 e avisa. Nos dois casos as faturas continuam gravadas | `cbl/AGUB010.cbl:220-230` |

## Interfaces

**Banco.** Migração nova `V2__add_tipo_leitura.sql`; a `V1` não muda. Coluna
`fatura.tipo_leitura VARCHAR(10) NOT NULL`, valores `REAL` e `ESTIMADA`, com
`CHECK`. Linhas que já existirem recebem `REAL` na migração (a versão anterior
contava todas como reais) e depois a coluna fica sem valor padrão. O SQL roda em H2
e em PostgreSQL.

**Domínio.** `domain.TipoLeitura { REAL, ESTIMADA }`. O construtor passa a ser
`Fatura(Ligacao, YearMonth, LocalDate vencimento, int consumoM3, TipoLeitura, BigDecimal agua, BigDecimal esgoto, BigDecimal total)`, com `getTipoLeitura()`.
Só ocorrência `IMPEDIDA` gera `ESTIMADA`; `NORMAL` e `TROCA` geram `REAL`.

**API** `POST /api/faturas/processar`, só acréscimos, HTTP 200 como antes:

- `FaturaBatchResponse(int lidos, int faturados, int rejeitados, int codigoRetorno, String mensagemRetorno, List<LeituraResultado> resultados)`
- `mensagemRetorno`: `null` no código 0; `QUANTIDADE DIFERENTE DO TRAILER` no 4; `ARQUIVO SEM TRAILER` no 8.
- `LeituraResultado(Long ligacaoId, boolean faturada, String mensagem, UUID faturaId, Integer consumoM3, TipoLeitura tipoLeitura)`; `tipoLeitura` é `null` quando rejeitada.

**Tela.** Faturas mostra o aviso quando o código não é 0, deixa claro que as
faturas foram gravadas e mostra se o consumo de cada leitura é real ou estimado.
O campo da quantidade explica o que ocorre se ficar vazio.

## Donos

| Agente | Escreve só em | Entrega |
| --- | --- | --- |
| arquitetura | `docs/correcao-java/ADR-*.md`, `backend/README.md`, `frontend/README.md` | decisões, documentação e revisão deste contrato contra o COBOL |
| backend | `backend/src/main/**` | C1 a C4 |
| frontend | `frontend/src/**`, menos `*.spec.ts` | tela e modelos da API |
| testes | `backend/src/test/**`, `frontend/src/**/*.spec.ts` | um teste por item e a comparação do lote com o COBOL |
| revisor | nada | veredito por item, sem ter visto o trabalho dos outros |

Ninguém escreve em `cbl/`, `cpy/`, `dclgen/`, `jcl/`, `ddl/`, `dados/`,
`insumos/`, `docs/reverso-cobol/`, `.agents/` ou `.github/`. Só o maestro faz commit.

## Mensagens

Cada agente termina com este bloco, e o maestro o registra em `CICLO.md`:

```markdown
- **De:** agente
- **Ato:** ENTREGAR | PERGUNTAR | BLOQUEAR | CONFIRMAR | REFUTAR
- **Itens:** C1, C2 …
- **Prova:** comando rodado e resultado contado
- **Precisa:** o que destrava, ou "nada"
```

## Trava e ciclo

1. Agentes constroem em paralelo.
2. A trava roda: `mvn test` em `backend/`, `npm test` e `npm run build` em `frontend/`.
3. O revisor tenta derrubar cada item, em contexto limpo.
4. Falha de teste ou `REFUTAR` volta só ao dono do arquivo, com a prova literal.
5. Sai do ciclo com a trava verde e todos os itens em `CONFIRMAR`. No máximo 3 voltas; depois disso, para e pergunta à pessoa.

Proibido para sair do ciclo: apagar, pular ou afrouxar teste, e mudar o valor
esperado para igualar o que o Java devolve.

## Segunda entrega (respostas de Luiz Felipe, 2026-12-29)

| Id | Deve ser | Decisão |
| --- | --- | --- |
| E1 | `fatura.canal_envio` obrigatória, `CORREIO` ou `EMAIL`. O lote traz `canalEnvio`, que vale para todas as faturas dele; sem ele, `CORREIO`. Outro valor devolve 400 e não grava nada. Faturas antigas ficam `CORREIO` | DEC-017 |
| E2 | Cada ligação cortada grava, na mesma transação, uma `ordem_servico` de tipo `CORTE`, situação `PENDENTE`, com a ligação e a data de processamento, os dados que o COBOL passa à `AGUX900`. Rodar de novo não duplica | DEC-018 |

Banco: migração `V3`, em H2 e PostgreSQL; `V1` e `V2` não mudam. Tela: escolha do
canal em Faturas e aviso da ordem em Cortes.

## Fora desta correção

- Envio da conta pelo canal escolhido e cadastro do e-mail do cliente.
- Consulta, conclusão e cancelamento da ordem de serviço.
