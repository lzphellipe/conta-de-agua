# Parecer do auditor

- **Regras sha256:** `333c6f01cc723735ae953f1385e8e3a28b26c20d8e7b1920b1cc52476060e1c8`
- **Resultado geral:** BLOQUEAR

## Governança

- A saída de `auditar` relata 0 problemas de governança e registro íntegro.
- Porém, a saída não atesta explicitamente contexto limpo. Sem essa confirmação, não aprovo o processo nesta rodada.

| RN | Resultado | Conferi | Motivo |
| --- | --- | --- | --- |
| RN-AGUB010-005 | CONFORME | `cbl/AGUB010.cbl:117-130`; `cpy/AGULEIT.cpy:18-21` | A ocorrência `'I'` leva à estimativa, `'T'` usa a leitura atual; leitura menor que a anterior é rejeitada, e os demais casos calculam a diferença. Os valores `'I'` e `'T'` estão definidos no copybook. |
| RN-AGUB010-009 | CONFORME | `cbl/AGUB010.cbl:195-208` | Se a leitura não é impedida, atualiza a última leitura e a data para a ligação indicada; SQLCODE diferente de zero leva ao aborto. |
| RN-AGUB010-014 | CONFORME | `cbl/AGUB010.cbl:70-72`; `cbl/AGUB010.cbl:48-50` | O `READ` marca EOF em `AT END`; o laço termina por EOF ou trailer e não mostra verificação de status de leitura. |
| RN-AGUB040-005 | CONFORME | `cbl/AGUB040.cbl:104-128`; `cbl/AGUB040.cbl:138-142` | Conta faturas vencidas da ligação. Só com contagem zero tenta mudar situação de `'C'` para `'A'`; tolera SQLCODE 0 e 100 nesse `UPDATE`, abortando nos demais casos. |
| RN-AGUS020-005 | CONFORME | `cbl/AGUS020.cbl:49-55`; `cpy/AGUTARI.cpy:5`, `:10-11`; `cpy/AGUCALC.cpy:11-13` | A tarifa comercial começa no mínimo e o acréscimo é condicionado a consumo acima da faixa mínima. Os copybooks fornecem faixa 10, mínimo 55,00, excedente 9,20 e os campos de consumo/valor. |
