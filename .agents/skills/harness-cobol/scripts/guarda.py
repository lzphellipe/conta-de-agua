#!/usr/bin/env python3
"""Gancho que aplica governanca.json antes de cada ferramenta. Chamado pelo Copilot ou pelo Claude Code.

  guarda.py --agente analista            antes da ferramenta: permite, pergunta à pessoa ou nega
  guarda.py --agente analista --fim      ao terminar: segura uma vez quem não gravou checkpoint

Lê o JSON do evento na entrada padrão. Na dúvida, nega: erro sai com código 2.
"""
import argparse
import fnmatch
import json
import os
import re
import shlex
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import governanca as g  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
PROJETO = Path(os.environ.get("HARNESS_PROJETO") or (SKILL.parents[2] if len(SKILL.parents) > 2 else SKILL)).resolve()
RAIZ = PROJETO / g.RAIZ_PADRAO
SCRIPTS = {"harness.py", "ponte.py"}
CONSULTA = {"cat", "head", "tail", "ls", "dir", "wc", "grep", "rg", "find", "sed", "cd", "pwd", "nl", "type", "echo"}
GIT = {"status", "diff", "log", "show", "blame", "ls-files"}
TERMINAL = re.compile(r"bash|shell|terminal|exec|run_?command|runin", re.I)
ESCRITA = re.compile(r"write|edit|create|replace|insert|patch|delete|remove|rename|move", re.I)
LIVRE = re.compile(r"read|view|grep|glob|search|list|todo|agent|task|skill|problems|errors|usages|ask|question|think|get_", re.I)


def caminhos(x, chave=""):
    """Todo caminho citado nos argumentos, em qualquer nível."""
    if isinstance(x, dict):
        return [c for k, v in x.items() for c in caminhos(v, k)]
    if isinstance(x, list):
        return [c for v in x for c in caminhos(v, chave)]
    if not isinstance(x, str):
        return []
    if re.fullmatch(r"(?:old_|new_)?(?:file_?path|path|notebook_?path|dir_?path|uri|file|files|filename)", chave, re.I):
        return [x]
    return re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", x, re.M) and \
        [a or b for a, b in re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", x, re.M)]


def escrita(agente, bruto, cwd):
    bruto = re.sub(r"^file://(?:/(?=[A-Za-z]:))?", "", bruto.strip())
    alvo = Path(os.path.normcase(os.path.realpath(os.path.join(cwd, bruto))))
    raiz, projeto = (Path(os.path.normcase(os.path.realpath(x))) for x in (RAIZ, PROJETO))
    regra = g.POLITICA["agentes"][agente]
    if raiz not in alvo.parents:
        perfil = raiz.with_name(raiz.name + "-perfil")
        if agente == "maestro" and perfil in alvo.parents:
            return "ask", "o perfil define o escopo da rodada; a pessoa confirma"
        onde = alvo.relative_to(projeto).as_posix() if projeto in alvo.parents else str(alvo)
        return "deny", f"{onde}: fora de {g.RAIZ_PADRAO}/. O legado, os scripts e a governança são somente leitura"
    rel = alvo.relative_to(raiz).as_posix()
    casa = lambda padroes: any(fnmatch.fnmatch(rel, os.path.normcase(x).replace("\\", "/")) and rel.count("/") == x.count("/") for x in padroes)
    if casa(regra["escreve"]):
        return "allow", rel
    if casa(regra.get("pergunta", [])):
        return "ask", f"{rel} guarda palavras da pessoa; ela confirma a edição"
    dica = {"decisoes.md": "use o comando 'decisao'", "descartes.md": "use o comando 'descartar'"}.get(rel, "este arquivo é de outro agente ou só do script")
    return "deny", f"{agente} não escreve {rel}: {dica}"


def separar(comando):
    """Comandos de uma linha de terminal, respeitando aspas. None quando não dá para garantir o que roda."""
    comando = re.sub(r"\\\r?\n\s*", " ", comando)
    if re.search(r"`|\$\(|\$\{|<\(|\n\s*\S", comando.strip()):
        return None
    try:
        lex = shlex.shlex(re.sub(r"\\(?=[\w.])", "/", comando), posix=True, punctuation_chars="|&;<>()")
        lex.whitespace_split = True
        partes = list(lex)
    except ValueError:
        return None
    grupos = [[]]
    for x in partes:
        if x in ("|", "&&", "||", ";"):
            grupos.append([])
        elif re.fullmatch(r"[|&;<>()]+", x):
            return None
        else:
            grupos[-1].append(x)
    return [y for y in grupos if y]


def um_comando(agente, c):
    nome = c[0].rsplit("/", 1)[-1].lower()
    nome = nome[:-4] if nome.endswith(".exe") else nome
    if nome in ("python", "python3", "py"):
        script = Path(c[1]).name if len(c) > 1 else ""
        # Só os scripts instalados neste projeto: um harness.py de outra pasta poderia fazer qualquer coisa.
        real = Path(os.path.realpath(PROJETO / c[1])) if len(c) > 1 else None
        if script not in SCRIPTS or not real or (SKILL if script == "harness.py" else SKILL.parent) not in real.parents:
            return "deny", "só harness.py e ponte.py instalados no projeto podem ser executados"
        if len(c) < 3:
            return "deny", "falta o comando do script"
        sub, regra = c[2], g.POLITICA["agentes"][agente]
        ops = {}
        for i, x in enumerate(c[3:], 3):
            if x.startswith("--"):
                k, _, v = x.partition("=")
                ops[k] = v or (c[i + 1] if i + 1 < len(c) else "")
        de = ops.get("--de", "").split("/")[0].lower()
        if de and de != agente and not (agente == "maestro" and sub == "mensagem"):  # o maestro registra o retorno dos outros
            return "deny", f"{agente} não pode agir como {de}"
        if "--skill" in ops:
            return "deny", "--skill aponta para outro harness; use o instalado"
        if sub in g.POLITICA["so_a_pessoa"]:
            if agente in g.POLITICA["so_a_pessoa"][sub]:
                return "ask", f"'{sub}' só vale com a decisão da pessoa. Confirme se as palavras citadas são suas"
            return "deny", f"'{sub}' depende da pessoa; peça ao maestro"
        if sub in regra["comandos"] or sub in g.POLITICA["de_todos"]:
            return "allow", sub
        return "deny", f"{agente} não roda '{sub}'"
    if nome == "git":
        ok = len(c) > 1 and c[1] in GIT and not any(x.startswith(("--output", "--ext-diff", "-O")) for x in c)
        return ("", "") if ok else ("deny", "git só para consulta: " + ", ".join(sorted(GIT)))
    if nome in CONSULTA:
        if nome == "find" and any(x in ("-delete", "-exec", "-execdir", "-ok", "-okdir") or x.startswith("-fprint") or x == "-fls" for x in c):
            return "deny", "find só para procurar"
        if nome == "sed" and not (len(c) >= 3 and c[1] == "-n" and re.fullmatch(r"[\d,$; p]+", c[2]) and not any(x.startswith("-") for x in c[3:])):
            return "deny", "sed só para ler: sed -n 'INI,FIMp' arquivo"
        if nome == "rg" and any(x.startswith("--pre") for x in c):
            return "deny", "rg só para procurar"
        return "", ""
    return "deny", f"'{nome}' não está na lista de comandos dos agentes"


def terminal(agente, comando):
    grupos = separar(comando)
    if grupos is None:
        return "deny", "comando com redirecionamento, substituição ou várias linhas; use um comando simples, sem crase"
    achados = [um_comando(agente, c) for c in grupos] or [("deny", "comando vazio")]
    for d in ("deny", "ask"):
        for x in achados:
            if x[0] == d:
                return x
    return ("allow", "comando do harness") if all(x[0] == "allow" for x in achados) else ("", "")


def decidir(agente, nome, args, cwd):
    if TERMINAL.search(nome):
        c = args.get("command") if isinstance(args, dict) else args
        return terminal(agente, c) if isinstance(c, str) else ("deny", "terminal sem comando legível")
    if ESCRITA.search(nome) and not re.search(r"todo", nome, re.I):
        alvos = caminhos(args)
        if not alvos:
            return "deny", f"{nome}: não foi possível saber qual arquivo seria alterado"
        achados = [escrita(agente, x, cwd) for x in alvos]
        return next((x for d in ("deny", "ask") for x in achados if x[0] == d), ("allow", ", ".join(x[1] for x in achados)))
    if re.search(r"web|fetch|http|browser|^mcp", nome, re.I):
        return "deny", f"{nome}: o código analisado não sai desta máquina"
    return ("", "") if LIVRE.search(nome) else ("ask", f"ferramenta fora da política: {nome}")


def fim(agente, ev):
    if ev.get("stop_hook_active") or ev.get("stopHookActive") or not (RAIZ / "harness.json").is_file():
        return 0
    os.chdir(PROJETO)
    import harness
    if agente not in harness.AGENTES or agente in ("maestro", "extrator"):
        return 0
    p = harness.Projeto(RAIZ)
    progs = p.programas() if agente in harness.COM_PROGRAMA else [""]
    faltam = [x for x in progs if harness.marcas(p, agente, x).get("entrega") and not harness.tem_checkpoint_atual(p, agente, x)]
    if faltam:
        n = harness.DONOS.index(agente)
        # Com vários em paralelo, o que falta pode ser de outro: o aviso segura só uma vez.
        print(json.dumps({"decision": "block", "reason": f"Há entrega sem conferência: {', '.join(faltam) or agente}. Se for sua, rode "
                          f"'conferir {n}{' --programa PROG' if faltam[0] else ''}' e 'checkpoint --de {agente}{'/PROG' if faltam[0] else ''}'. "
                          "Se não for, termine com o bloco de retorno."}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agente", required=True, choices=sorted(g.POLITICA["agentes"]))
    ap.add_argument("--fim", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ev = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    if a.fim:
        return fim(a.agente, ev)
    nome = ev.get("tool_name") or ev.get("toolName") or ""
    args = ev.get("tool_input", ev.get("toolArgs", {}))
    if isinstance(args, str) and args.lstrip().startswith("{"):
        args = json.loads(args)
    decisao, motivo = decidir(a.agente, nome, args, ev.get("cwd") or str(PROJETO))
    if decisao == "allow" and ESCRITA.search(nome):
        for x in motivo.split(", "):
            g.registrar(RAIZ, a.agente, "escrever", arquivo=x, instancia=ev.get("agent_id"))
    elif decisao == "deny":
        g.registrar(RAIZ, a.agente, "negado", ferramenta=nome, motivo=motivo, instancia=ev.get("agent_id"))
    if not decisao:
        return 0
    corpo = {"permissionDecision": decisao, "permissionDecisionReason": motivo}
    # O Copilot nativo usa toolName e resposta direta; VS Code e Claude Code, o envelope.
    print(json.dumps(corpo if "toolName" in ev else {"hookSpecificOutput": {"hookEventName": "PreToolUse", **corpo}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Exception, SystemExit) as x:  # falha do guarda não libera a ferramenta
        if isinstance(x, SystemExit) and x.code in (0, None):
            raise
        print(f"guarda: {x}", file=sys.stderr)
        sys.exit(2)
