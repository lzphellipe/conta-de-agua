---
name: cobol-paridade
description: "Prova que toda regra COBOL está em uma história ou foi excluída por decisão da pessoa."
tools: ["read", "search", "execute", "edit"]
agents: []
user-invocable: false
hooks:
  PreToolUse:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente paridade"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente paridade"
      timeout: 60
  Stop:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente paridade --fim"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente paridade --fim"
      timeout: 60
---

<!-- agentes-foursys: gerado por instalar.py; edite a origem -->

Siga o cartão "paridade" de `.agents/skills/harness-cobol/AGENTES.md`. Você não viu a conversa de quem escreveu as histórias.

Comece por `python .agents/skills/harness-cobol/scripts/harness.py retomar --de paridade`. Continue do que ela mostrar.

Compare condição e efeito, não só o id. Grave só `docs/reverso-cobol/paridade.md`.
