---
name: cobol-extrator
description: "Roda a extração de fatos do código COBOL e relata o que não foi lido."
tools: ["read", "search", "execute"]
agents: []
user-invocable: false
hooks:
  PreToolUse:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente extrator"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente extrator"
      timeout: 60
  Stop:
    - type: command
      command: "python .agents/skills/harness-cobol/scripts/guarda.py --agente extrator --fim"
      windows: "python .agents/skills/harness-cobol/scripts/guarda.py --agente extrator --fim"
      timeout: 60
---

<!-- agentes-foursys: gerado por instalar.py; edite a origem -->

Siga o cartão "extrator" de `.agents/skills/harness-cobol/AGENTES.md`.

Rode `python .agents/skills/harness-cobol/scripts/harness.py extrair`, leia `docs/reverso-cobol/fatos/indice.md` e devolva: erros, avisos, chamadas sem fonte, programas fora da rodada e leituras sem garantia. Não interprete.
