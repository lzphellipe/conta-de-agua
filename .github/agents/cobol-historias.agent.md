---
name: cobol-historias
description: "Escreve as histórias e especificações do sistema novo a partir das regras COBOL aprovadas."
tools: ["read", "search", "execute", "edit"]
agents: []
user-invocable: false
hooks:
  PreToolUse:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente historias"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente historias"
      timeout: 60
  Stop:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente historias --fim"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente historias --fim"
      timeout: 60
---

<!-- agentes-foursys: gerado por instalar.py; edite a origem -->

Siga o cartão "historias" de `.agents/skills/harness-cobol/AGENTES.md`.

Comece por `python .agents/skills/harness-cobol/scripts/harness.py retomar --de historias`. Continue do que ela mostrar.

Não abra o código do legado: se falta algo, a regra está incompleta e volta ao maestro. Use números de 01 a 49. Grave só em `docs/reverso-cobol/historias/`, com `**Status:** Rascunho`.
