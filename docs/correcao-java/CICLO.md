# Ciclo da correção

Registro das voltas previstas em `CONTRATO.md`. Escrito pelo maestro.

## Volta 1

- **De:** arquitetura · **Ato:** ENTREGAR · **Itens:** C1 a C4
  - **Prova:** contrato conferido contra `cbl/`, `cpy/` e `ddl/`; ADR-001, ADR-002 e README
  - **Precisa:** registrar que a DEC-012 foi substituída (feito: DEC-016)
- **De:** backend · **Ato:** ENTREGAR · **Itens:** C1 a C4
  - **Prova:** 11 chamadas à API com os valores esperados; `V2` aplicada em H2 e PostgreSQL 16
- **De:** frontend · **Ato:** ENTREGAR · **Itens:** aviso do lote, tipo de leitura, ajuda do campo
  - **Prova:** `npm run build` sem erro
- **De:** testes · **Ato:** ENTREGAR · **Itens:** C1 a C4
  - **Prova:** 10 defeitos reintroduzidos de propósito, 10 acusados pelos testes
- **Trava:** `mvn test` 50 de 50, `npm test` 8 de 8, `npm run build` sem erro
- **De:** revisor · **Ato:** CONFIRMAR · **Itens:** C1 a C4, V2, tela, documentos, testes
  - **Prova:** 30.006 cálculos de tarifa iguais aos do `AGUS020` compilado em GnuCOBOL
  - **Sugestões:** texto do aviso ao reenviar um lote; teste que distinga o motivo do aviso

## Volta 2

- **De:** maestro · **Ato:** ENTREGAR · **Itens:** as duas sugestões do revisor
- **Trava:** `npm test` 9 de 9, `npm run build` sem erro; o backend não mudou desde a volta 1
- **Lote completo, COBOL e Java:** as 18 faturas e as 12 ligações terminam iguais.
  O COBOL rodou em GnuCOBOL com SQLite no lugar do DB2. Ficou fora a ligação
  100012, de categoria X, que o banco novo não aceita.

**Resultado:** ciclo encerrado, sem item refutado.

## Volta 3, segunda entrega (E1 e E2)

- **De:** maestro · **Ato:** ENTREGAR · **Itens:** E1, E2, `V3`, tela
- **De:** revisor · **Ato:** REFUTAR · **Itens:** E1
  - **Prova:** `canalEnvio` com `1` ou `"1"` devolvia 200 e gravava `EMAIL`; o contrato pede 400
  - **CONFIRMAR:** E2, `V3`, tela e README. No PostgreSQL 16, falha ao gravar a ordem desfez os 40 cortes, e chamadas simultâneas não duplicaram

## Volta 4

- **De:** maestro · **Ato:** ENTREGAR · **Itens:** E1, só o nome do canal é aceito; teste com 7 valores inválidos; teste da tela de cortes
- **Trava:** `mvn test` 53 de 53, `npm test` 12 de 12, `npm run build` sem erro

## Fica para a pessoa

- Confirmar se o canal é escolhido por lote, como está, ou por cliente.
- Dizer se religar a ligação cancela a ordem de serviço pendente.
- `docs/reverso-cobol/`: atualizar o de-para e a paridade com as DEC-016 a DEC-018 e aprovar de novo.
