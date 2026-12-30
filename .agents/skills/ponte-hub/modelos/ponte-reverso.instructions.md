---
name: Ponte com a engenharia reversa
description: Regras para implementar histórias que vieram da engenharia reversa
applyTo: "**"
---

As histórias em `doc_projeto/NN-nome/` vieram da engenharia reversa e já foram aprovadas por uma pessoa.

- Não edite `user_story.md`, `technical_spec.md`, `criterios.md` nem `constitution.md`. Eles vêm da rodada de engenharia reversa, e a volta recusa a história alterada.
- Se `user_story.md` começar com **ENSAIO**, avise a pessoa de que a história não foi aprovada.
- Antes de escrever código, leia os quatro arquivos e as `diretrizes-*.md` de `doc_projeto/`. Implemente só o que eles dizem.
- Para cada linha de `criterios.md`, escreva ao menos um teste cujo nome de método comece pelo id: `us04_c01_estornaParcelasSeguintes`. O teste confere o resultado do critério, não só a ausência de erro.
- Em COBOL ou outra linguagem sem método de teste, use o id no nome do caso de teste do relatório em XML do JUnit (`us04-c01`). Sem relatório, deixe a tarefa aberta: o critério volta como SEM TESTE.
- Se a história não responde a uma dúvida de negócio, não escolha. Escreva `[SUPOSIÇÃO S1] pergunta` em `implementation_plan.md`, deixe a tarefa aberta e avise a pessoa.
- Rode os testes ao terminar. Marque a tarefa como feita só depois de ver o resultado.
