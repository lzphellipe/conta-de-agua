#!/usr/bin/env python3
"""Extrator de fatos: escolhe o leitor de cada arquivo, numera os fatos e monta o índice.

Só biblioteca padrão. Lê os fontes, nunca os altera. Cada fato carrega o número da
linha FÍSICA do arquivo original, para que a prova possa ser conferida.

  python3 extrator.py --fonte PASTA [--fonte OUTRA] --saida docs/reverso/fatos \
      [--so PROG1,PROG2] [--dclgen PASTA] [--jcl PASTA] [--esquema ARQ.sql]

Saída: <PROG>.json e <PROG>.md por fonte, indice.json e indice.md.
Código de saída: 0 sem problemas, 1 com problemas de extração, 2 uso incorreto.
"""
import argparse
import fnmatch
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leitores import PRECISA_ABRIR, leitor_de  # noqa: E402
from leitores.cobol import codigo_cobol, extrair_dclgen, extrair_jcl  # noqa: E402,F401
from leitores.comum import SQL_ESCRITA, SQL_LEITURA, ler_linhas, separar, sha256, tabela_gravada  # noqa: E402,F401

# Vocabulário comum a todas as linguagens. Um leitor novo usa estes tipos.
NUCLEO = {
    "SQL": "Comandos SQL", "DADO": "Acesso a dados sem SQL no texto", "ARQ": "Arquivos", "INTEG": "Integrações externas",
    "ROTA": "Entradas do programa", "MSG": "Mensagens", "ERRO": "Erros lançados", "VALID": "Validações declaradas e autorização",
    "COND": "Condições", "CALC": "Contas", "FIXO": "Valores fixos gravados pelo código", "CALL": "Chamadas", "ENTIDADE": "Entidades", "TELA": "Campos de tela",
    "ENUM": "Valores enumerados", "CONST": "Constantes", "COPY": "Copybooks", "LOG": "Registro em log",
    "CICS": "Comandos CICS de controle", "DLI": "Comandos DL/I de controle", "PERFORM": "Chamadas internas", "GOTO": "Desvios"}
COM_REGRA = {"SQL", "DADO", "ARQ", "INTEG", "ROTA", "MSG", "ERRO", "VALID", "COND", "CALC", "FIXO", "CALL"}
IGNORAR = [".git", ".svn", ".hg", ".idea", ".vscode", ".settings", ".gradle", ".mvn", "target", "build", "node_modules", "dist", "out", "bin", "obj",
           "venv", ".venv", "__pycache__", ".claude", ".agents", ".github", "src/test", "test", "tests", "src/integrationTest", "docs/reverso", "docs/reverso-perfil",
           "docs/reverso-cobol", "docs/reverso-cobol-perfil", "docs/reverso-java", "docs/reverso-java-perfil"]


def nome_programa(texto):
    limpo = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9_$#@]", "_", limpo) or "_"


def ignorado(rel, padroes):
    """rel é o caminho com barras. Padrão sem curinga vale para uma pasta em qualquer nível."""
    alvo = "/" + rel
    return any(fnmatch.fnmatch(rel, p) if any(c in p for c in "*?") else f"/{p.strip('/')}/" in alvo for p in padroes)


def percorrer(pasta, ignorar):
    """Arquivos da pasta em ordem estável, sem entrar nas pastas ignoradas."""
    for atual, dirs, nomes in os.walk(pasta):
        rel = Path(atual).relative_to(pasta).as_posix()
        rel = "" if rel == "." else rel + "/"
        dirs[:] = sorted(d for d in dirs if not ignorado(f"{rel}{d}/x", ignorar))
        for n in sorted(nomes):
            if not n.startswith(".") and not ignorado(rel + n, ignorar):
                yield Path(atual) / n, rel + n


def catalogar(pastas, ignorar=()):
    """{programa: (caminho, caminho relativo)} de tudo o que tem leitor nas pastas."""
    itens = []
    for pasta in pastas:
        for caminho, rel in percorrer(pasta, ignorar):
            leitor = leitor_de(caminho)
            if leitor and (caminho.suffix.lower() not in PRECISA_ABRIR and caminho.stem not in ("package-info", "module-info")
                           or caminho.suffix.lower() in PRECISA_ABRIR and leitor.e_programa(caminho, ler_linhas(caminho))):
                itens.append((caminho, rel))
    grupos = {}
    for c, rel in itens:
        grupos.setdefault(nome_programa(c.stem), []).append((c, rel))
    saida = {}
    for nome, grupo in grupos.items():
        exts = [c.suffix.lower() for c, _ in grupo]
        if len(grupo) == 1:
            saida[nome] = grupo[0]
        elif len(set(exts)) == len(exts):  # OrderMapper.java e OrderMapper.xml
            principal = min(range(len(grupo)), key=lambda k: (exts[k] in PRECISA_ABRIR, exts[k]))
            for k, item in enumerate(grupo):
                saida[nome if k == principal else nome_programa(nome + "_" + exts[k][1:])] = item
        else:  # mesmo nome em pastas diferentes: a menor parte do caminho que distingue
            for n in range(1, 40):
                nomes = [nome_programa("_".join([*Path(r).parts[:-1][-n:], c.stem]) + ("_" + c.suffix[1:] if exts.count(c.suffix.lower()) < len(exts)
                         and c.suffix.lower() in PRECISA_ABRIR else "")) for c, r in grupo]
                if len(set(nomes)) == len(nomes) and not set(nomes) & set(saida):
                    break
            else:
                nomes = [f"{nome}_{k + 1}" for k in range(len(grupo))]
            saida.update(zip(nomes, grupo))
    return dict(sorted(saida.items()))


def extrair(caminho, prog=None, arquivo=None):
    linhas = ler_linhas(caminho)
    d = leitor_de(caminho).extrair(caminho, linhas)
    prog = prog or nome_programa(caminho.stem)
    usados = {}
    for f in d["fatos"]:
        base = f"{f['tipo']}-{prog}-{f['inicio']}"
        usados[base] = usados.get(base, 0) + 1
        f["id"] = base if usados[base] == 1 else f"{base}.{usados[base]}"
    if d.get("program_id") and nome_programa(d["program_id"]) != prog:
        d["problemas"].append({"linha": 1, "aviso": True, "motivo": f"PROGRAM-ID {d['program_id']} difere do arquivo"})
    return {"programa": prog, "arquivo": arquivo or caminho.name, "linhas": len(linhas), "sha256": sha256(caminho), **d}


def extrair_ddl(caminho):
    """Tabelas e colunas de CREATE TABLE em um .sql ou .ddl."""
    texto = re.sub(r"--[^\n]*|/\*.*?\*/", " ", "\n".join(ler_linhas(caminho)), flags=re.S)
    saida = []
    for m in re.finditer(r"CREATE\s+(?:GLOBAL\s+TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"\[\]`$#]+)\s*\(", texto, re.I):
        nivel, j = 1, m.end()
        while j < len(texto) and nivel:
            nivel += (texto[j] == "(") - (texto[j] == ")")
            j += 1
        colunas = []
        for parte in separar(re.sub(r"\s+", " ", texto[m.end():j - 1])):
            c = re.match(r'["\[`]?(\w+)["\]`]?\s+(\w+(?:\s*\([^)]*\))?)(.*)', parte)
            if c and c.group(1).upper() not in ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "KEY", "INDEX"):
                colunas.append({"coluna": c.group(1).upper(), "tipo": c.group(2), "nulo": "NOT NULL" not in c.group(3).upper()})
        saida.append({"membro": caminho.name, "tabela": re.sub(r'["\[\]`]', "", m.group(1)).split(".")[-1].upper(), "colunas": colunas})
    return saida


# ------------------------------------------------------------------- índice

class Resolvedor:
    """Liga chamada a arquivo, repositório a entidade e entidade a tabela, abrindo o que for preciso."""

    def __init__(self, catalogo, fichas):
        self.catalogo, self.fichas = catalogo, {d["programa"]: d for d in fichas}
        self.por_nome = {}
        for prog, (c, _) in catalogo.items():
            self.por_nome.setdefault(c.stem if c.suffix.lower() in (".java", ".xml") else c.stem.upper(), []).append(prog)

    def progs(self, nome):
        """Programas com o nome da classe ou do módulo chamado."""
        return self.por_nome.get(nome) or self.por_nome.get(nome.upper(), [])

    def ficha(self, prog):
        if prog not in self.fichas:
            c, rel = self.catalogo[prog]
            self.fichas[prog] = extrair(c, prog, rel)
        return self.fichas[prog]

    def entidade(self, nome, visto=()):
        """(tabela, colunas) da entidade, com as colunas herdadas; None se não achou."""
        for prog in self.progs(nome):
            for f in self.ficha(prog)["fatos"]:
                if f["tipo"] == "ENTIDADE" and f["alvo"] == nome:
                    cols = []
                    for c in f["colunas"]:
                        dentro = self.entidade(c["embutido"], (*visto, nome)) if c.get("embutido") and c["embutido"] not in visto else None
                        cols += dentro[1] if dentro else [c["coluna"]]
                    for pai in f["estende"]:
                        acima = self.entidade(pai, (*visto, nome)) if pai not in visto else None
                        if acima:
                            cols += acima[1]
                    return f["tabela"], list(dict.fromkeys(cols))
        return None

    def escrita(self, f):
        """Onde o fato grava: {tabela, colunas} ou {via: programa}. None se não grava. '*' = colunas não listadas no fonte."""
        if f["tipo"] == "SQL" and f["verbo"] in SQL_ESCRITA:
            tab, cols = tabela_gravada(f), f.get("colunas_gravadas", [])
            if f["verbo"] == "DELETE":
                return None
            if f.get("jpql"):
                nome = (re.match(r"\s*\w+\s+(?:FROM\s+|INTO\s+)?(\w+)", f["texto"], re.I) or ["", ""])[1]
                ent = self.entidade(nome)
                if ent:
                    campos = {}
                    for prog in self.progs(nome):
                        for x in self.ficha(prog)["fatos"]:
                            if x["tipo"] == "ENTIDADE":
                                campos.update({c["campo"].upper(): c["coluna"] for c in x["colunas"]})
                    return {"tabela": ent[0], "colunas": [campos.get(c, c) for c in cols] or ["*"]}
            return {"tabela": tab, "colunas": [c for c in cols if re.fullmatch(r"[\w$#@]+", c)] or ["*"]}
        if f["tipo"] == "ARQ" and f["verbo"] in ("WRITE", "REWRITE"):
            return {"tabela": f["alvo"], "colunas": ["*"]}
        if f["tipo"] != "DADO" or f["verbo"] != "GRAVAR" or f.get("tecnico"):
            return None
        if f.get("meio", "").split(" ")[0] in ("CICS", "DLI"):
            return {"tabela": f["alvo"], "colunas": ["*"]}
        tipo = f["alvo"]
        for prog in self.progs(tipo):
            d = self.ficha(prog)
            if any(x["tipo"] in ("SQL", "DADO") and x["paragrafo"].endswith(f".{f['meio']}") for x in d["fatos"]):
                return {"via": prog}
        ent = None
        for prog in self.progs(tipo):
            ent = ent or self.ficha(prog).get("repositorios", {}).get(tipo)
        ent = ent or f.get("objeto")
        achou = self.entidade(ent) if ent else None
        return {"tabela": achou[0], "colunas": achou[1] or ["*"]} if achou else {"tabela": (ent or tipo).upper(), "colunas": ["*"]}


def alvos_chamados(f):
    if f["tipo"] == "CALL":
        nomes = f["candidatos"] if f.get("dinamico") else [f["alvo"], *f.get("repassa", [])]
    elif f["tipo"] == "DADO" and f.get("meio", "").split(" ")[0] not in ("CICS", "DLI"):
        nomes = [f["alvo"]]
    else:
        return []
    return [n.split(".")[0] for n in nomes if n]


def montar_indice(fichas, catalogo, dclgen=None, jcl=None, esquemas=()):
    r = Resolvedor(catalogo, fichas)
    dentro = {d["programa"] for d in fichas}
    indice = {"programas": [], "tabelas": [], "jcl": [], "externos": {}, "fora_da_rodada": {}, "copys_sem_fonte": {}, "escritas": {}}
    copys = set()
    for d in fichas:
        chama = set()
        for f in d["fatos"]:
            for nome in alvos_chamados(f):
                progs = [p for p in r.progs(nome) if p != d["programa"]]
                progs += [p for p in r.progs(nome + "Impl")]
                chama.update(progs or [nome] if not r.progs(nome) else progs)
                if not r.progs(nome) and not f.get("tecnico"):
                    indice["externos"].setdefault(nome, set()).add(d["programa"])
                for p in progs:
                    if p not in dentro and any(x["tipo"] in COM_REGRA and not x.get("tecnico") for x in r.ficha(p)["fatos"]):
                        indice["fora_da_rodada"].setdefault(p, set()).add(d["programa"])
            e = r.escrita(f)
            if e:
                indice["escritas"][f["id"]] = e
            if f["tipo"] == "COPY":
                copys.add((f["membro"], d["programa"]))
        sql = [f for f in d["fatos"] if f["tipo"] == "SQL"]
        dados = [f for f in d["fatos"] if f["tipo"] == "DADO" and not f.get("tecnico")]
        grava = {t for f in sql if f["verbo"] in SQL_ESCRITA for t in [tabela_gravada(f)]}
        grava |= {e["tabela"] for f in d["fatos"] if (e := indice["escritas"].get(f["id"])) and "tabela" in e}
        indice["programas"].append({
            "programa": d["programa"], "arquivo": d["arquivo"], "tipo": d["tipo"], "linhas": d["linhas"],
            "sha256": d["sha256"], "chama": sorted(chama),
            "le": sorted({t for f in sql if f["verbo"] in SQL_LEITURA for t in f["tabelas"]} | {f["alvo"] for f in dados if f["verbo"] == "LER"}),
            "grava": sorted(grava), "sql": len(sql), "erros": sum(1 for p in d["problemas"] if not p.get("aviso")),
            "avisos": sum(1 for p in d["problemas"] if p.get("aviso"))})
    existentes = {c.stem.upper() for c, _ in catalogo.values()}
    if copys:
        pastas = {c.parents[len(Path(rel).parts) - 1] for c, rel in catalogo.values()}
        for pasta in sorted(pastas):
            existentes |= {c.stem.upper() for c, _ in percorrer(pasta, [".git"])}
        for membro, prog in copys:
            if membro.upper() not in existentes:
                indice["copys_sem_fonte"].setdefault(membro, set()).add(prog)
    for k in ("externos", "fora_da_rodada", "copys_sem_fonte"):
        indice[k] = {n: sorted(v) for n, v in sorted(indice[k].items())}
    if dclgen:
        indice["tabelas"] += [t for p in sorted(Path(dclgen).iterdir()) if p.is_file() and (t := extrair_dclgen(p))]
    for esq in esquemas:
        arqs = sorted(p for p in Path(esq).rglob("*") if p.suffix.lower() in (".sql", ".ddl")) if Path(esq).is_dir() else [Path(esq)]
        for p in arqs:
            vistas = {t["tabela"] for t in indice["tabelas"]}
            indice["tabelas"] += [t for t in extrair_ddl(p) if t["tabela"] not in vistas]
    if jcl:
        indice["jcl"] = [extrair_jcl(p) for p in sorted(Path(jcl).rglob("*")) if p.is_file() and not p.name.startswith(".")]
    return indice


# ------------------------------------------------------------------- saída

def ficha_md(d):
    s = [f"# Fatos — {d['programa']}", "",
         f"- **Arquivo:** `{d['arquivo']}` ({d['linhas']} linhas, {d['tipo']})",
         f"- **sha256:** `{d['sha256']}`", ""]
    if d["problemas"]:
        s += ["## Problemas da extração", ""]
        s += [f"- linha {p['linha']}: {p['motivo']}{' (aviso)' if p.get('aviso') else ''}" for p in d["problemas"]]
        s.append("")
    por_tipo = {}
    for f in d["fatos"]:
        por_tipo.setdefault(f["tipo"], []).append(f)
    for tipo, titulo in NUCLEO.items():
        lista = [f for f in por_tipo.get(tipo, []) if f.get("verbo") not in ("INCLUDE", "TABELA")]
        if not lista or tipo in ("PERFORM", "GOTO", "LOG"):
            continue
        s += [f"## {titulo}", ""]
        if tipo == "SQL":
            for f in lista:
                s += [f"### {f['id']} — {f['verbo']} {', '.join(f['tabelas']) or f.get('cursor', '')}",
                      f"`{d['arquivo']}:{f['inicio']}-{f['fim']}` em `{f['paragrafo']}`", "",
                      "```sql", f["texto"], "```", ""]
            continue
        s += ["| id | linhas | onde | conteúdo |", "| --- | --- | --- | --- |"]
        for f in lista:
            partes = [f.get("verbo", ""), f.get("alvo") or f.get("membro") or f.get("rotulo") or "", f.get("texto") or ""]
            if f["tipo"] == "ENTIDADE":
                partes.append(f"tabela {f['tabela']}: " + ", ".join(c["coluna"] for c in f["colunas"]))
            texto = " ".join(x for x in partes if x)
            if f.get("dinamico"):
                texto += " → " + (", ".join(f["candidatos"]) or "alvo não resolvido")
            if f.get("repassa"):
                texto += " repassa para " + ", ".join(f["repassa"])
            for k in ("observacao", "tecnico"):
                if f.get(k):
                    texto += f" _({'técnico: ' if k == 'tecnico' else ''}{f[k]})_"
            s.append(f"| {f['id']} | {f['inicio']}-{f['fim']} | {f['paragrafo']} | {texto.replace('|', chr(92) + '|')} |")
        s.append("")
    return "\n".join(s) + "\n"


def indice_md(indice):
    md = ["# Índice de fatos", "", "| programa | tipo | linhas | SQL | lê | grava | chama | erros | avisos |",
          "| --- | --- | ---: | ---: | --- | --- | --- | ---: | ---: |"]
    for p in indice["programas"]:
        md.append(f"| [{p['programa']}]({p['programa']}.md) | {p['tipo']} | {p['linhas']} | {p['sql']} | "
                  f"{', '.join(p['le'])} | {', '.join(p['grava'])} | {', '.join(p['chama'])} | {p['erros']} | {p['avisos']} |")
    for chave, titulo in (("externos", "Chamados sem fonte no pacote"), ("fora_da_rodada", "Chamados com fonte, mas fora desta rodada"),
                          ("copys_sem_fonte", "Copybooks sem fonte")):
        if indice[chave]:
            md += ["", f"## {titulo}", "", *[f"- `{k}`: {', '.join(v)}" for k, v in indice[chave].items()]]
    if indice["jcl"]:
        md += ["", "## JCL", ""]
        md += [f"- `{j['arquivo']}`: " + ", ".join(f"{p['passo']}={p['programa']}" for p in j["passos"]) for j in indice["jcl"]]
    return "\n".join(md) + "\n"


def executar(catalogo, programas, saida, dclgen=None, jcl=None, esquemas=()):
    saida.mkdir(parents=True, exist_ok=True)
    fichas = [extrair(catalogo[p][0], p, catalogo[p][1]) for p in programas]
    indice = montar_indice(list(fichas), catalogo, dclgen, jcl, esquemas)
    for d in fichas:
        (saida / f"{d['programa']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        (saida / f"{d['programa']}.md").write_text(ficha_md(d), encoding="utf-8")
    (saida / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    (saida / "indice.md").write_text(indice_md(indice), encoding="utf-8")
    erros = sum(p["erros"] for p in indice["programas"])
    print(f"{len(fichas)} fontes, {sum(p['sql'] for p in indice['programas'])} blocos SQL, "
          f"{erros} erros, {sum(p['avisos'] for p in indice['programas'])} avisos -> {saida}")
    return 1 if erros else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonte", required=True, action="append")
    ap.add_argument("--dclgen")
    ap.add_argument("--jcl")
    ap.add_argument("--esquema", action="append", default=[])
    ap.add_argument("--saida", required=True)
    ap.add_argument("--so", help="programas separados por vírgula")
    a = ap.parse_args(argv)
    fontes, saida = [Path(x) for x in a.fonte], Path(a.saida)
    for fonte in fontes:
        if not fonte.is_dir():
            print(f"pasta de fontes não existe: {fonte}", file=sys.stderr)
            return 2
        if saida.resolve() == fonte.resolve():
            print("a saída não pode ser a pasta de fontes", file=sys.stderr)
            return 2
    catalogo = catalogar(fontes, IGNORAR)
    programas = [p.strip().upper() for p in a.so.split(",")] if a.so else list(catalogo)
    if set(programas) - set(catalogo):
        print("sem fonte: " + ", ".join(sorted(set(programas) - set(catalogo))), file=sys.stderr)
        return 2
    return executar(catalogo, programas, saida, a.dclgen, a.jcl, a.esquema)


if __name__ == "__main__":
    sys.exit(main())
