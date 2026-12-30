"""O que todos os leitores usam: linhas físicas, hash e análise de SQL. Só biblioteca padrão."""
import hashlib
import re
from pathlib import Path

VERBOS_SQL = set("""SELECT INSERT UPDATE DELETE MERGE DECLARE OPEN FETCH CLOSE INCLUDE COMMIT
ROLLBACK SET CALL WHENEVER LOCK VALUES WITH PREPARE EXECUTE SAVEPOINT RELEASE CONNECT
GET BEGIN END""".split())
SQL_LEITURA = {"SELECT", "CURSOR", "FRAGMENTO"}
SQL_ESCRITA = {"INSERT", "UPDATE", "DELETE", "MERGE"}


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def ler_linhas(caminho):
    """Linhas físicas. UTF-8 quando for válido; senão latin-1, que nunca falha."""
    dados = Path(caminho).read_bytes()
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("latin-1")
    # splitlines() quebraria também em \x85 e \x0c, deslocando a numeração.
    linhas = texto.replace("\r\n", "\n").split("\n")
    if linhas and linhas[-1] == "":
        linhas.pop()
    return linhas


def espacos(texto):
    return re.sub(r"\s+", " ", texto).strip()


def sem_literais(texto):
    """Apaga o conteúdo dos literais, mantendo o comprimento."""
    return re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: "'" + " " * (len(m.group()) - 2) + "'", texto)


# --------------------------------------------------------------------- SQL

def tabelas_sql(texto, verbo):
    t = sem_literais(texto)
    achadas = []
    if verbo == "UPDATE":
        achadas += re.findall(r"\bUPDATE\s+([\w.]+)", t)
    if verbo in ("INSERT", "MERGE"):
        achadas += re.findall(r"\bINTO\s+([\w.]+)", t)
    for trecho in re.findall(
            r"\bFROM\s+(.+?)(?=\bWHERE\b|\bGROUP\b|\bORDER\b|\bHAVING\b|\bUNION\b|\bFOR\b|\bWITH\b"
            r"|\bFETCH\b|\bOPTIMIZE\b|\bSELECT\b|\bON\b|\bINTO\b|\)|$)", t):
        for parte in re.split(r",|\bJOIN\b", trecho):
            m = re.match(r"\s*([A-Z_][\w.]*)", parte)
            if m:
                achadas.append(m.group(1))
    achadas += re.findall(r"\bJOIN\s+([A-Z_][\w.]*)", t)
    return sorted({a.split(".")[-1] for a in achadas})


def separar(lista):
    """Divide por vírgula fora de parênteses e chaves."""
    partes, nivel, atual = [], 0, ""
    for c in lista:
        nivel += (c in "({") - (c in ")}")
        if c == "," and nivel == 0:
            partes.append(atual)
            atual = ""
        else:
            atual += c
    return [p.strip() for p in partes + [atual] if p.strip()]


def colunas_gravadas(texto, verbo):
    t = sem_literais(texto)
    if verbo == "UPDATE":
        m = re.search(r"\bSET\s+(.+?)(?=\bWHERE\b|$)", t)
        if m:
            return [p.split("=")[0].strip().split(".")[-1] for p in separar(m.group(1)) if "=" in p]
    if verbo == "INSERT":
        m = re.search(r"\bINTO\s+[\w.]+\s*\(([^)]*)\)", t)
        if m:
            return [c.strip() for c in m.group(1).split(",") if c.strip()]
    return []


def analisar_sql(texto):
    corpo = re.sub(r"^\s*EXEC\s+SQL\b|\bEND-EXEC\b.*$", " ", texto)
    corpo = espacos(re.sub(r"(?<!\S)--.*", " ", corpo))
    alto = corpo.upper()
    verbo = (re.match(r"[A-Z]+", alto) or [""])[0]
    fato = {"verbo": verbo, "texto": corpo, "tabelas": []}
    if verbo not in VERBOS_SQL:
        fato["verbo"] = "NAO_IDENTIFICADO"
        return fato
    if verbo == "DECLARE":
        m = re.match(r"DECLARE\s+([\w.-]+)\s+(?:\w+\s+)*?(TABLE|CURSOR)\b", alto)
        if m and m.group(2) == "TABLE":
            fato.update(verbo="TABELA", tabelas=[m.group(1).split(".")[-1]])
        elif m:
            fato.update(verbo="CURSOR", cursor=m.group(1), tabelas=tabelas_sql(alto, "SELECT"))
    elif verbo in ("OPEN", "CLOSE"):
        fato["cursor"] = (alto.split() + [""])[1]
    elif verbo == "FETCH":
        m = re.match(r"FETCH\s+(?:NEXT\s+)?(?:FROM\s+)?([\w-]+)", alto)
        fato["cursor"] = m.group(1) if m else ""
    elif verbo == "INCLUDE":
        fato["membro"] = (alto.split() + [""])[1]
    else:
        fato["tabelas"] = tabelas_sql(alto, verbo)
        gravadas = colunas_gravadas(alto, verbo)
        if gravadas:
            fato["colunas_gravadas"] = gravadas
        if verbo in SQL_ESCRITA and not fato["tabelas"]:
            fato["verbo"] = "NAO_IDENTIFICADO"
    m = re.search(r"\bWHERE\b(.*)$", corpo, re.I)
    if m:
        fato["condicao"] = m.group(1).strip()
    return fato


def tabela_gravada(fato):
    """A tabela que um INSERT, UPDATE, DELETE ou MERGE altera; as outras são só lidas."""
    m = re.match(r"\s*(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM|DELETE|MERGE\s+INTO)\s+([\w.$#@\"\[\]`]+)", fato["texto"], re.I)
    nome = re.sub(r'["\[\]`]', "", m.group(1)).split(".")[-1].upper() if m else ""
    return nome if nome in fato["tabelas"] else (fato["tabelas"] or [nome or "?"])[0]
