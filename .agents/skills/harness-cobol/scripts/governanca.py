"""Governança da rodada: quem pode o quê, registro encadeado, selo e amostra do auditor. Só biblioteca padrão.

O registro (auditoria/registro.jsonl) é encadeado: cada linha leva o hash da anterior. Isso
mostra alteração por engano ou por agente. Não protege de quem reescreve tudo de propósito.
"""
import hashlib
import json
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
POLITICA = json.loads((AQUI / "governanca.json").read_text(encoding="utf-8"))
LINGUAGEM = json.loads((AQUI.parent / "linguagem.json").read_text(encoding="utf-8")) if (AQUI.parent / "linguagem.json").is_file() else {}
RAIZ_PADRAO = LINGUAGEM.get("raiz", "docs/reverso")
REGISTRO, TOPO, SELO, PARECER = "auditoria/registro.jsonl", "auditoria/topo.json", "auditoria/selo.json", "auditoria/parecer.md"


def agora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resumo(dados):
    return hashlib.sha256(dados if isinstance(dados, bytes) else json.dumps(dados, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@contextmanager
def tranca(raiz):
    """Um escritor por vez: agentes em paralelo gravam no mesmo registro, nas decisões e nos descartes."""
    arq, limite = Path(raiz) / ".tranca", time.time() + 20
    while True:
        try:
            os.close(os.open(arq, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # PermissionError: o Windows ainda está apagando
            try:
                if time.time() - arq.stat().st_mtime > 15:  # dono caiu
                    arq.unlink()
                    continue
            except OSError:
                pass
            if time.time() > limite:
                raise SystemExit(f"{arq} está preso; se nenhum agente estiver rodando, apague o arquivo")
            time.sleep(0.02)
    try:
        yield
    finally:
        arq.unlink(missing_ok=True)


def trocar(arq, texto):
    arq.parent.mkdir(parents=True, exist_ok=True)
    novo = arq.with_name(arq.name + ".novo")
    novo.write_text(texto, encoding="utf-8")
    os.replace(novo, arq)


def registrar(raiz, agente, acao, **detalhe):
    raiz = Path(raiz)
    if not (raiz / "harness.json").is_file():
        return
    with tranca(raiz):
        topo = json.loads((raiz / TOPO).read_text(encoding="utf-8")) if (raiz / TOPO).is_file() else {"n": 0, "hash": ""}
        linha = {"n": topo["n"] + 1, "em": agora(), "agente": agente, "acao": acao, "detalhe": detalhe, "antes": topo["hash"]}
        linha["hash"] = resumo(linha)
        (raiz / REGISTRO).parent.mkdir(exist_ok=True)
        with (raiz / REGISTRO).open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
        trocar(raiz / TOPO, json.dumps({"n": linha["n"], "hash": linha["hash"]}))


def ler_registro(raiz):
    """(linhas, problemas da corrente)."""
    arq, linhas, antes = Path(raiz) / REGISTRO, [], ""
    if not arq.is_file():
        return [], ["rodada sem registro de auditoria: a pessoa precisa selar o estado atual com 'selar'"]
    for i, t in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
        try:
            l = json.loads(t)
            certo = l["antes"] == antes and l["hash"] == resumo({k: v for k, v in l.items() if k != "hash"}) and l["n"] == i
        except (json.JSONDecodeError, KeyError, TypeError):
            certo = False
        if not certo:
            return linhas, [f"{REGISTRO}:{i}: a corrente quebra aqui; o registro foi editado"]
        linhas.append(l)
        antes = l["hash"]
    topo = Path(raiz) / TOPO
    if not topo.is_file() or json.loads(topo.read_text(encoding="utf-8")).get("hash") != antes:
        return linhas, [f"{REGISTRO}: faltam as últimas linhas; o registro foi cortado"]
    return linhas, []


def hash_do_harness():
    h = hashlib.sha256()
    arqs = [*AQUI.rglob("*.py"), AQUI / "governanca.json", *(x for x in [AQUI.parent / "linguagem.json"] if x.is_file())]
    for a in sorted(arqs, key=lambda x: x.relative_to(AQUI.parent).as_posix()):
        # Git no Windows troca o fim de linha; isso não é alteração.
        h.update(a.relative_to(AQUI.parent).as_posix().encode() + b"\0" + a.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def fotografar(p, extrator, leitor_de):
    """{caminho: hash} dos fontes que este harness sabe ler, dentro e fora da rodada."""
    fotos = {}
    for pasta in p.lista("fonte"):
        for c, _ in extrator.percorrer(pasta, p.cfg["ignorar"]) if pasta.is_dir() else []:
            if leitor_de(c):
                fotos[Path(os.path.relpath(c, p.base)).as_posix()] = extrator.sha256(c)
    return fotos


def selar(p, extrator, leitor_de, agente="maestro", **quem):
    selo = {"em": agora(), "harness": hash_do_harness(), "legado": fotografar(p, extrator, leitor_de), **quem}
    trocar(p.raiz / SELO, json.dumps(selo, ensure_ascii=False, indent=1))
    registrar(p.raiz, agente, "selar", selo=resumo(selo), etapas={n: e["digest"] for n, e in p.estado["etapas"].items()},
              aprovacao=(p.estado.get("aprovacao") or {}).get("digest"), arquivos=len(selo["legado"]), **quem)


def problemas(p, extrator, leitor_de):
    """O que impede confiar no estado da rodada. Vale com ou sem ganchos na ferramenta."""
    linhas, e = ler_registro(p.raiz)
    if e:
        return e
    selo = json.loads((p.raiz / SELO).read_text(encoding="utf-8")) if (p.raiz / SELO).is_file() else None
    ultimo = next((l["detalhe"] for l in reversed(linhas) if l["acao"] == "selar"), {})
    if not selo or resumo(selo) != ultimo.get("selo"):
        return [f"{SELO}: ausente ou editado à mão"]
    saida = "; se foi a pessoa, ela confirma com 'selar'"
    if selo["harness"] != hash_do_harness():
        e.append("scripts ou governança do harness mudaram depois do início" + saida)
    hoje = fotografar(p, extrator, leitor_de)
    mudou = sorted(k for k in selo["legado"].keys() | hoje.keys() if selo["legado"].get(k) != hoje.get(k))
    if mudou:
        e.append(f"legado alterado: {', '.join(mudou[:5])}{f' e mais {len(mudou) - 5}' if len(mudou) > 5 else ''}" + saida)
    passou = {(str(l["detalhe"].get("etapa")), l["detalhe"].get("digest")) for l in linhas if l["acao"] == "trava" and l["detalhe"].get("passou")}
    passou |= set((ultimo.get("etapas") or {}).items())
    e += [f"estado.json: a etapa {n} consta como aprovada, mas nenhuma trava registrou isso" for n, x in p.estado["etapas"].items()
          if (str(n), x["digest"]) not in passou]
    ap = p.estado.get("aprovacao")
    if ap and ap["digest"] not in {l["detalhe"].get("digest") for l in linhas if l["acao"] == "aprovar"} | {ultimo.get("aprovacao")}:
        e.append("estado.json: a aprovação da pessoa não está no registro")
    autores = {}
    for l in linhas:
        if l["acao"] == "escrever" and l["detalhe"].get("instancia"):
            autores.setdefault(l["detalhe"]["arquivo"], set()).add(l["detalhe"]["instancia"])
    for prog in p.programas():
        if autores.get(f"regras/{prog}.md", set()) & autores.get(f"refutacao/{prog}.md", set()):
            e.append(f"{prog}: o mesmo agente escreveu e revisou as regras; peça a revisão a outro")
    ids = re.findall(r"^##\s+(DEC-\d{3})\b", re.sub(r"<!--.*?-->", "", (p.raiz / "decisoes.md").read_text(encoding="utf-8"), flags=re.S), re.M) if (p.raiz / "decisoes.md").is_file() else []
    e += [f"decisoes.md: {x} aparece mais de uma vez" for x in sorted({x for x in ids if ids.count(x) > 1})]
    return e


def amostra(p, confianca, campo):
    """(hash das regras, RNs que o auditor confere). O sorteio sai do conteúdo: nenhum agente escolhe."""
    regras = {rn: corpo for rns in p.regras().values() for rn, _, corpo in rns}
    marca = resumo(regras)
    baixas = {rn for rn, c in regras.items() if confianca(campo(c, "Confiança")) == "baixa"}
    outras = sorted(set(regras) - baixas, key=lambda rn: resumo(marca + rn))
    return marca, sorted(baixas | set(outras[:POLITICA["amostra"]]))


def problemas_do_parecer(p, h):
    arq = p.raiz / PARECER
    marca, rns = amostra(p, h.confianca, h.campo)
    if not rns:
        return []
    texto = h.sem_comentarios(h.ler(arq))
    if not texto:
        return [f"{PARECER} não existe: chame o auditor"]
    if h.campo(texto, "Regras sha256").strip("`") != marca:
        return [f"{PARECER}: conferiu outra versão das regras; o auditor precisa refazer"]
    linhas, e = {l.get("rn", ""): l for l in h.tabela(texto)}, []
    for rn in rns:
        l = linhas.get(rn, {})
        r = l.get("resultado", "").upper()
        if r == "DIVERGE":
            e.append(f"{rn}: o auditor diverge; devolva ao analista: {l.get('motivo', '')}")
        elif r != "CONFORME" or not re.search(r"\d", l.get("conferi", "")) or len(l.get("motivo", "")) < 15:
            e.append(f"{rn}: falta o parecer do auditor (CONFORME ou DIVERGE, linhas lidas e motivo)")
    return e
