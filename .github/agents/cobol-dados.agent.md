---
name: cobol-dados
description: "Faz o de-para de cada coluna que o legado COBOL grava, ou registra que o destino é desconhecido."
tools: ["read", "search", "execute", "edit"]
agents: []
user-invocable: false
hooks:
  PreToolUse:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente dados"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente dados"
      timeout: 60
  Stop:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente dados --fim"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente dados --fim"
      timeout: 60
---

<!-- agentes-foursys: gerado por instalar.py; edite a origem -->

Siga o cartão "dados" de `.agents/skills/harness-cobol/AGENTES.md`.

Comece por `python .agents/skills/harness-cobol/scripts/harness.py retomar --de dados`. Continue do que ela mostrar.

Grave só `docs/reverso-cobol/dados/de-para.md`. Sem insumo de destino, abra uma `decisao`; não suponha por nome parecido.
