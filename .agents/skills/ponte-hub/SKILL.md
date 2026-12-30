---
name: ponte-hub
description: Liga os harnesses COBOL e Java ao hub Foursys. Use para verificar a ligação, enviar histórias aprovadas ao hub ou receber de volta o resultado da construção.
---

# Ponte com o hub Foursys

```text
código legado -> harness-cobol ou harness-java -> ponte enviar -> hub (Plan, Tasks, Implement)
                        ^                                              |
                        +--------------- ponte receber ----------------+
```

| Lado | Repositório | Quem escreve |
| --- | --- | --- |
| Análise | o do sistema legado | os agentes, só em `docs/reverso-cobol/` ou `docs/reverso-java/` |
| Construção | o do serviço novo, em outra pasta | o hub, em `doc_projeto/` e no código |

Só `scripts/ponte.py` passa arquivos entre os dois. Rode na raiz do projeto analisado. No Windows, use `python`. `<ponte>` é a pasta deste arquivo.

## Usar

```bash
python3 <ponte>/scripts/ponte.py verificar --harness cobol --servico ../servico-novo
python3 <ponte>/scripts/ponte.py instalar  --harness cobol --servico ../servico-novo
python3 <ponte>/scripts/ponte.py enviar    --harness cobol --servico ../servico-novo --destino java --por "NOME" --citacao "palavras da pessoa"
python3 <ponte>/scripts/ponte.py receber   --harness cobol --servico ../servico-novo
```

1. **Feche a rodada** até a trava 7, com as histórias em `Status: Aprovada`.
2. **Envie.** `--destino` diz em que linguagem o hub constrói: `java`, `cobol`, `angular` ou `node`. A ponte escreve a linha `TECNOLOGIA`, que é por onde o hub escolhe a esteira.
3. **No hub**, abra outra janela do VS Code só com o serviço. Para cada história, na ordem, rode **Plan**, **Tasks** e **Implement**, e depois os testes.
4. **Receba** sempre que quiser ver como está. O resultado fica em `docs/reverso-…/construcao/US-NN.md`.
5. **Responda** `perguntas-do-hub.md`. Cada pergunta vira `DEC`, as travas 5 a 7 passam de novo e a história é reenviada.

As duas rodadas podem alimentar o mesmo serviço: COBOL usa as histórias 01 a 49 e Java, 50 a 99. Só uma delas leva a fundação `00`.

`enviar --ensaio` testa a ligação antes de a rodada fechar. Ensaio nunca conta como pronto.

## O que a ponte confere

- **Na ida:** governança da rodada, travas 0 a 7, status Aprovada, critérios de aceite, 200 linhas por arquivo (o hub corta o resto), CPF, CNPJ ou COBOL no texto, número repetido e arquivo alterado no serviço. Com um problema, nada é copiado.
- **Na volta:** história intacta, tarefas abertas, suposições do hub e um teste que passou para cada critério, lido do relatório de testes. O que o hub escreve no relatório dele não conta como prova.
- Ida e volta ficam no registro de auditoria da rodada.

Para destino COBOL, informe o relatório em XML do JUnit com `--relatorios`. Sem ele, todo critério fica `SEM TESTE`.

## Não faça

- Não rode **Specify** nem **Constitution** em história enviada: os dois reescrevem o arquivo.
- Não abra o hub na pasta do legado. Ele troca `.github/copilot-instructions.md` e apaga `.github/skills`.
- Não use `cobol-reversa-completa` nem os agentes do hub para escrever regra: eles não passam pelas travas.

## Limites

- Um teste com o nome certo pode conferir a coisa errada. Quem revisa o teste é a pessoa.
- O Plan, o Tasks e o Implement mandam a história e o código ao GitHub Copilot. O hub também envia telemetria com e-mail; "Foursys: Desativar Telemetria" desliga. Confirme se o cliente autoriza.
- Feita para o hub 1.2.9. Em outra versão, confira o limite de linhas e os nomes de arquivo.
