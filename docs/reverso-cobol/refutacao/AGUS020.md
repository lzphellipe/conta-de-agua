# Refutação — AGUS020

- **Regras sha256:** `7a111a00a8d79182e06b0f61c8e8a966610c8585da03758fd2a50653a6c32f33`
- **Contexto limpo:** sim; revisei as regras atuais, fatos, fonte, copybooks, decisões e o chamador AGUB010 sem consultar a conversa do analista.
- **Descartes:** não há fato descartado em `fatos/AGUS020.md`; não há descarte a sustentar ou reclassificar.
- **Regras que faltam:** nenhuma, conferi integralmente os parágrafos `0000-PRINCIPAL`, `1000-RESIDENCIAL`, `2000-COMERCIAL` e `3000-TOTALIZAR` e a chamada em `cbl/AGUB010.cbl:153-160`.

| RN | Veredito | Tentativa | Motivo |
| --- | --- | --- | --- |
| RN-AGUS020-001 | CONFIRMADA | Segui a inicialização, a ordem dos `WHEN`, os dois caminhos por categoria e a condição que chama a totalização. | `cbl/AGUS020.cbl:15-27` zera água, esgoto, total e retorno; `R` e `S` usam o residencial, `C` usa o comercial e só `RETORNO = 0` chega à totalização. |
| RN-AGUS020-002 | CONFIRMADA | Testei todas as categorias fora de `R`, `S` e `C` e confirmei o bloqueio da totalização. | `WHEN OTHER` atribui 8 em `cbl/AGUS020.cbl:23-24`, e `IF CAL-RETORNO = 0` é falso em `cbl/AGUS020.cbl:26-27`, deixando os valores zerados. |
| RN-AGUS020-003 | CONFIRMADA | Comparei os operadores `> 20` e `> 10`, as tarifas dos copybooks, consumo negativo, as fórmulas e os limites dos campos. | A faixa alta usa `75,50 + (consumo - 20) * 7,85` em `cbl/AGUS020.cbl:33-38`, a média usa excedente sobre 10 em `cbl/AGUS020.cbl:40-43`, e a baixa mantém 30,00 em `cbl/AGUS020.cbl:32,40-43`. A regra atual limita corretamente a fórmula à capacidade e remete o overflow ao `DEC-008`; não há afirmação indevida do valor armazenado. |
| RN-AGUS020-004 | CONFIRMADA | Comparei consumo igual a 20, consumo 21 e procurei outro uso do desconto social. | O único `IF` do desconto exige categoria social e `consumo NOT > 20` em `cbl/AGUS020.cbl:46-47`; consumo acima de 20 não entra nele. A dúvida de negócio permanece separada em `DEC-003`. |
| RN-AGUS020-005 | CONFIRMADA | Comparei consumo até 10, acima de 10, negativo e o limite positivo de `CAL-VL-AGUA`. | Até 10, inclusive, a rotina mantém 55,00; acima de 10, soma `(consumo - 10) * 9,20` em `cbl/AGUS020.cbl:49-55`. A regra atual limita o cálculo à capacidade e remete a atribuição sem `ON SIZE ERROR` ao `DEC-008`. |
| RN-AGUS020-006 | CONFIRMADA | Testei `CAL-TEM-ESGOTO = 'S'`, outros indicadores e o caminho que habilita a totalização. | Só `S` entra em `cbl/AGUS020.cbl:59-61` e calcula 80% com `ROUNDED`; outro indicador preserva o esgoto zero inicializado em `cbl/AGUS020.cbl:15-16`. |
| RN-AGUS020-007 | CONFIRMADA | Verifiquei a soma, o retorno que habilita a totalização, os limites dos três campos e o exemplo de domínio representável. | `cbl/AGUS020.cbl:63` soma água e esgoto somente após `CAL-RETORNO = 0`; a regra limita corretamente a fórmula à capacidade e não afirma o resultado efetivo do overflow, remetido ao `DEC-008`. |

## Omissão conferida

Nenhum efeito de negócio adicional ficou fora das regras. Permanecem apenas as ressalvas explicitadas pelas decisões `DEC-003` e `DEC-008`: interpretação desejada do limite do desconto e resultado efetivo de overflow sem ambiente de compilação.
