"""Leitura mínima para linguagem sem leitor próprio.

Acha condições, lançamentos de erro e SQL em texto por padrão, sem entender a estrutura.
Serve para não ignorar o arquivo; não garante que todas as regras apareçam, e diz isso.
"""
import re

from .comum import espacos
from .java import Leitura, SQL_INICIO

NOME_LEITOR = "generico"
PARAGRAFOS_TECNICOS = []
LINGUAGENS = {".cs": "C#", ".vb": "Visual Basic", ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
              ".jsx": "JavaScript", ".php": "PHP", ".rb": "Ruby", ".go": "Go", ".kt": "Kotlin", ".scala": "Scala", ".groovy": "Groovy",
              ".pks": "PL/SQL", ".pkb": "PL/SQL", ".pck": "PL/SQL", ".prc": "PL/SQL", ".trg": "PL/SQL", ".plsql": "PL/SQL",
              ".tsql": "T-SQL", ".c": "C", ".cpp": "C++", ".cc": "C++", ".pas": "Delphi", ".prg": "Clipper/FoxPro", ".rpg": "RPG",
              ".rpgle": "RPG", ".nsp": "Natural", ".nsn": "Natural", ".pli": "PL/I", ".asm": "Assembler", ".jsp": "JSP",
              ".bas": "Visual Basic", ".frm": "Visual Basic", ".rs": "Rust", ".swift": "Swift", ".abap": "ABAP"}
EXTENSOES = tuple(LINGUAGENS)
MOTIVO = "sem leitor próprio para {}: leitura por padrão, cobertura não garantida; leia o arquivo inteiro"


def e_programa(caminho, linhas):
    return True


def formas(caminho, linhas):
    return [linhas]


def extrair(caminho, linhas):
    ling = LINGUAGENS.get(caminho.suffix.lower(), caminho.suffix or "arquivo sem extensão")
    fatos = []

    def fato(tipo, n, **d):
        fatos.append({"tipo": tipo, "inicio": n, "fim": n, "paragrafo": "ARQUIVO", **d})
    for n, l in enumerate(linhas, 1):
        s = l.strip()
        if not s or re.match(r"(?://|#(?!\w)|--|\*|/\*|')", s):
            continue
        m = re.match(r"(?:\}\s*)?(?:else\s*)?\b(if|elif|elsif|elseif|when|case|while|unless|switch)\b(.*)", s, re.I)
        if m and m.group(2).strip():
            fato("COND", n, verbo=m.group(1).upper(), texto=espacos(m.group(2))[:300])
        m = re.search(r"\b(?:throw|raise|raise_application_error|RAISERROR)\b(.*)", s, re.I)
        if m:
            fato("ERRO", n, verbo="THROW", texto=espacos(m.group(1))[:300] or "relança")
        for t in re.findall(r"\"([^\"]{8,})\"|'([^']{8,})'", l):
            if SQL_INICIO.match(t[0] or t[1]):
                fato("SQL", n, meio="texto", **Leitura.analisar(espacos(t[0] or t[1])))
        so_sql = ling in ("PL/SQL", "T-SQL")
        if re.match(r"(?:select\b.*\bfrom\b|insert\s+into\b|update\s+\S+" + (r"(?:\s+set\b|$)" if so_sql else r"\s+set\b") + r"|delete\s+from\b|merge\s+into\b)", s, re.I):
            fato("SQL", n, meio="comando", parcial=True, **Leitura.analisar(espacos(s)))
    return {"tipo": "sem-leitor", "linguagem": ling, "program_id": None, "paragrafos": [], "fatos": fatos,
            "problemas": [{"linha": 1, "aviso": True, "motivo": MOTIVO.format(ling)}]}
