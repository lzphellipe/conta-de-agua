"""Leitor de COBOL: DB2, CICS, DL/I e arquivos; telas MFS e BMS; DCLGEN e JCL de apoio.

Não é um compilador: não expande COPY, não resolve REPLACING e lista em "problemas"
o que não conseguiu analisar, em vez de omitir.
"""
import re

from .comum import analisar_sql, espacos, ler_linhas, sem_literais, separar

NOME_LEITOR = "cobol"
EXTENSOES = (".cbl", ".cob", ".cobol", ".pco", ".cpy", ".mfs", ".bms")
SENSIVEL = False  # maiúscula e minúscula são iguais
PARAGRAFOS_TECNICOS = []
NOME = r"[A-Z0-9](?:[A-Z0-9-]*[A-Z0-9])?"
VERBOS = set("""ACCEPT ADD CALL CANCEL CLOSE COMPUTE CONTINUE COPY DELETE DISPLAY DIVIDE
EVALUATE EXEC EXIT GO GOBACK IF INITIALIZE INSPECT MERGE MOVE MULTIPLY NEXT OPEN PERFORM READ
RELEASE RETURN REWRITE SEARCH SET SORT START STOP STRING SUBTRACT UNSTRING WRITE THEN ELSE
END-IF WHEN""".split())
DIRETIVAS = {"EJECT", "SKIP1", "SKIP2", "SKIP3"}
CAMPO_MSG = r"MSG|MENS|MESSAGE|ERRO?R?-?TEXT"
LITERAL = r"(?:'([^']*)'|\"([^\"]*)\")"
# Condição que só olha o retorno de um comando ou o fim de um laço: controle, não negócio.
SO_CONTROLE = re.compile(r"DFHRESP\s*\(\s*NORMAL\s*\)|[\w-]*(?:SQLCODE|SQLSTATE|FILE-?STATUS|STATUS-CODE|RESP2?|RETURN-CODE|"
                         r"END-OF-FILE|EOF|EIBCALEN)(?![\w(])")
RESTO_CONTROLE = re.compile(r"(?:\b(?:NOT|AND|OR|EQUAL|TO|IS|ZERO(?:E?S)?|SPACES?)\b|[\s()=<>]|[-+]?\d+|'[^']{0,3}')*")
CICS_DADO = {"READ": "LER", "READNEXT": "LER", "READPREV": "LER", "STARTBR": "LER", "READQ": "LER", "WRITE": "GRAVAR",
             "REWRITE": "GRAVAR", "WRITEQ": "GRAVAR", "DELETE": "APAGAR", "DELETEQ": "APAGAR"}
DLI_DADO = {"GU": "LER", "GN": "LER", "GNP": "LER", "GHU": "LER", "GHN": "LER", "GHNP": "LER",
            "ISRT": "GRAVAR", "REPL": "GRAVAR", "DLET": "APAGAR"}


def teste_tecnico(texto):
    """Verdadeiro quando, tirando os campos de retorno, só sobram operadores e códigos."""
    return bool(SO_CONTROLE.search(texto)) and bool(RESTO_CONTROLE.fullmatch(SO_CONTROLE.sub(" ", texto)))


def formato_livre(linhas):
    """Só quando o fonte declara: adivinhar mudaria a leitura das colunas."""
    return any(re.search(r">>\s*SOURCE\s+(?:FORMAT\s+)?(?:IS\s+)?FREE|\$SET\s+SOURCEFORMAT\W+FREE", l, re.I) for l in linhas[:30])


def codigo_livre(linha):
    limpa = linha.strip()
    if limpa.startswith("*>") or limpa.startswith(">>") or limpa.startswith("$"):
        return None
    corte = sem_literais(linha).find("*>")
    # Uma coluna de margem faz a área A do formato livre cair onde a do fixo cai.
    return (" " + (linha if corte < 0 else linha[:corte])).rstrip()


def codigos(linhas):
    ler = codigo_livre if formato_livre(linhas) else codigo_cobol
    return [ler(l) for l in linhas]


def alta(cod):
    """Maiúsculas fora dos literais."""
    if cod is None or cod == cod.upper():
        return cod
    return "".join(a.upper() if a == m else a for a, m in zip(cod, sem_literais(cod)))


def formas(caminho, linhas):
    """Formas literais de copiar cada linha do fonte. Comentário vira vazio em todas."""
    if reconhecer_tipo(caminho, linhas) in ("cobol", "copybook"):
        cod = codigos(linhas)
        if formato_livre(linhas):
            return [[c or "" for c in cod]]
        return [[c or "" for c in cod],
                [l[6:] if c else "" for l, c in zip(linhas, cod)],
                [l if c else "" for l, c in zip(linhas, cod)]]
    return [linhas, [l[:71] if len(l) == 72 else l for l in linhas]]


def reconhecer_tipo(caminho, linhas):
    corpo = "\n".join(linhas).upper()
    ext = caminho.suffix.lower()
    if re.search(r"^\S*\s+(?:FMT|FMTEND|MSGEND)\b", corpo, re.M) and "PROCEDURE DIVISION" not in corpo:
        return "mfs"
    if ext == ".bms" or re.search(r"^\S*\s+DFHMSD\b", corpo, re.M):
        return "bms"
    ativo = "\n".join(c for c in codigos(linhas) if c).upper()
    if re.search(r"^\W*(?:IDENTIFICATION|ID|PROCEDURE)\s+DIVISION", ativo, re.M):
        return "cobol"
    if ext in EXTENSOES and re.search(r"^ {4,}(?:IF|PERFORM|EVALUATE|EXEC\s+CICS)\b", ativo, re.M):
        return "copybook"  # copybook com lógica: é programa como os outros
    return "dados" if ext == ".cpy" else "desconhecido"


def e_programa(caminho, linhas):
    return reconhecer_tipo(caminho, linhas) != "dados"


def codigo_cobol(linha):
    """Colunas 7-72 de uma linha de código, ou None se for comentário."""
    linha = linha.expandtabs(8)
    if linha[:1] == "*" or linha[6:7] in ("*", "/", "D", "d"):
        return None
    cod = linha[6:72]
    # Conversões de fonte deixam literais que passam da coluna 72; cortar ali
    # perderia o fim da mensagem. Estende só até a aspa que fecha o literal.
    if cod.count("'") % 2 and "'" in linha[72:]:
        cod += linha[72:linha.index("'", 72) + 1]
    return cod.rstrip()


def condicao(linhas_cod, i, inicio):
    """Texto da condição de um IF/WHEN/EVALUATE até o próximo verbo."""
    texto, fim = "", i
    for j in range(i, min(i + 30, len(linhas_cod))):
        cod = linhas_cod[j]
        if cod is None or cod.strip() in DIRETIVAS:
            continue
        trecho = cod[inicio:] if j == i else cod
        mascara = sem_literais(trecho)
        corte = None
        for m in re.finditer(r"(?<![\w-])[A-Z][A-Z-]*(?![\w-])", mascara):
            if m.group() in VERBOS and m.group() != "NEXT":
                corte = m.start()
                break
        ponto = re.search(r"\.(?:\s|$)", mascara)
        if ponto and (corte is None or ponto.start() < corte):
            corte = ponto.start()
        pedaco = trecho if corte is None else trecho[:corte]
        if pedaco.strip():
            texto, fim = texto + " " + pedaco, j
        if corte is not None:
            break
    return espacos(texto), fim


def opcoes_exec(texto):
    """{'FILE': 'WS-X', ...} de um EXEC CICS ou EXEC DLI."""
    saida, i = {}, 0
    while m := re.compile(r"([A-Z][A-Z0-9]*)\s*\(").search(texto, i):
        nivel, j = 1, m.end()
        while j < len(texto) and nivel:
            nivel += (texto[j] == "(") - (texto[j] == ")")
            j += 1
        saida.setdefault(m.group(1), espacos(texto[m.end():j - 1]))
        i = j
    return saida


def extrair_cobol(linhas, copybook=False):
    cod = [alta(c) for c in codigos(linhas)]
    fatos, problemas, paragrafos = [], [], []
    proc = next((i for i, c in enumerate(cod) if c and re.match(r"\s*PROCEDURE\s+DIVISION", c)), None)
    m = re.search(r"PROGRAM-ID\s*\.\s*'?([\w-]+)", "\n".join(c or "" for c in cod[:proc]))
    program_id = m.group(1).upper() if m else None
    if copybook:
        proc = -1
    elif proc is None:
        problemas.append({"linha": 1, "motivo": "PROCEDURE DIVISION não encontrada"})
        proc = len(cod)

    # Parágrafos e seções: nome na área A (colunas 8-11) seguido de ponto.
    secao = None
    for i in range(proc + 1, len(cod)):
        c = cod[i]
        if not c or not c[1:5].strip():
            continue
        m = re.match(rf"\s*({NOME})(\s+SECTION(?:\s+\d+)?)?\s*(?:\.|$)", c)
        if m and "." not in c:  # ponto na linha seguinte
            seg = next((x for x in cod[i + 1:i + 3] if x and x.strip()), "")
            m = m if seg.strip().startswith(".") else None
        if m and m.group(1) not in VERBOS | DIRETIVAS | {"END", "DECLARATIVES"}:
            if m.group(2):
                secao = m.group(1)
            paragrafos.append({"nome": m.group(1), "tipo": "secao" if m.group(2) else "paragrafo",
                               "secao": secao, "inicio": i + 1, "fim": len(cod)})
    for a, b in zip(paragrafos, paragrafos[1:]):
        a["fim"] = b["inicio"] - 1
    donos = {}
    for p in paragrafos:
        for n in range(p["inicio"], p["fim"] + 1):
            donos[n] = p["nome"]

    def fato(tipo, inicio, fim, **dados):
        dono = donos.get(inicio, "PROCEDURE-DIVISION" if inicio > proc else "DATA-DIVISION")
        fatos.append({"tipo": tipo, "inicio": inicio, "fim": fim, "paragrafo": dono, **dados})

    # EXEC: em qualquer divisão. O bloco vai inteiro, nunca resumido.
    ABRE = r"\bEXEC\s+(SQL|CICS|DLI)\b"
    em_exec, blocos, i = set(), [], 0
    while i < len(cod):
        c = cod[i]
        m = re.search(ABRE, sem_literais(c)) if c else None
        if not m:
            i += 1
            continue
        partes, j = [c[m.start():]], i
        while "END-EXEC" not in partes[-1]:
            j += 1
            if j >= len(cod) or (cod[j] and re.search(ABRE, cod[j])):
                problemas.append({"linha": i + 1, "motivo": f"EXEC {m.group(1)} sem END-EXEC"})
                j -= 1
                break
            partes.append(cod[j] or "")
        blocos.append((m.group(1), i + 1, j + 1, " ".join(partes)))
        em_exec.update(range(i, j + 1))
        i = j + 1
    for tipo, ini, fim, texto in blocos:
        if tipo != "SQL":
            continue
        dados = analisar_sql(texto)
        if dados["verbo"] == "NAO_IDENTIFICADO":
            problemas.append({"linha": ini, "motivo": "SQL não identificado: " + dados["texto"][:80]})
        fato("SQL", ini, fim, **dados)

    # Valores possíveis das variáveis (CALL dinâmico, nome de arquivo) e mensagens em nível 88.
    valores, var, niveis88, pendente, declaradas = {}, None, {}, None, set()
    for n, c in enumerate(cod):
        if not c or n in em_exec:
            continue
        m = re.match(rf"\s*(\d\d)\s+({NOME})\b", c)
        if m:
            declaradas.add(m.group(2))
            if m.group(1) == "88":
                pendente = m.group(2)
            else:
                var, pendente = m.group(2), None
        m = re.search(rf"\bVALUES?\s+(?:IS\s+|ARE\s+)?{LITERAL}", c) or (
            re.match(rf"\s*{LITERAL}", c) if pendente and n < proc and pendente not in niveis88 else None)
        if m and n < proc:
            v = (m.group(1) or m.group(2) or "").strip()
            if pendente:
                niveis88.setdefault(pendente, (var, v))
            elif var:
                valores.setdefault(var, []).append((n + 1, v))
        m = re.search(rf"\bMOVE\s+{LITERAL}\s+TO\s+({NOME})", c)
        if not m and re.search(rf"\bMOVE\s+{LITERAL}\s*(?:TO)?\s*$", c) and n + 1 < len(cod) and cod[n + 1]:
            m = re.search(rf"\bMOVE\s+{LITERAL}\s+(?:TO\s+)?({NOME})", c + " " + cod[n + 1])
        if m:
            valores.setdefault(m.group(3), []).append((n + 1, (m.group(1) or m.group(2) or "").strip()))

    def resolver(nome, n):
        """Literais que a variável pode ter na linha n: o último MOVE do parágrafo, ou todos."""
        no_dono = [v for v in valores.get(nome, []) if v[0] <= n and donos.get(v[0]) == donos.get(n)]
        return [no_dono[-1][1]] if no_dono else sorted({v for _, v in valores.get(nome, []) if v})

    def alvo_exec(texto, n):
        """(nome, candidatos): literal vira ele mesmo; variável, os valores conhecidos."""
        m = re.fullmatch(LITERAL, texto or "")
        if m:
            return (m.group(1) or m.group(2)).strip(), None
        nome = (re.match(NOME, texto or "") or [""])[0]
        return nome, resolver(nome, n)

    for tipo, ini, fim, texto in blocos:
        if tipo == "SQL":
            continue
        corpo = espacos(re.sub(r"^\s*EXEC\s+\w+|\bEND-EXEC\b.*$", " ", texto))
        verbo = (re.match(r"[A-Z]+", corpo) or [""])[0]
        op = opcoes_exec(corpo)
        if verbo in (CICS_DADO if tipo == "CICS" else DLI_DADO):
            alvo, cand = alvo_exec(op.get("FILE") or op.get("DATASET") or op.get("QUEUE") or op.get("QNAME") or
                                   op.get("SEGMENT"), ini)
            alvo = cand[0] if cand and len(cand) == 1 else alvo
            fato("DADO", ini, fim, verbo=(CICS_DADO if tipo == "CICS" else DLI_DADO)[verbo], alvo=alvo, meio=f"{tipo} {verbo}",
                 texto=corpo, **({"candidatos": cand} if cand and len(cand) > 1 else {}))
        elif tipo == "CICS" and verbo in ("LINK", "XCTL", "START"):
            alvo, cand = alvo_exec(op.get("PROGRAM") or op.get("TRANSID"), ini)
            fato("CALL", ini, fim, alvo=alvo, dinamico=cand is not None, meio=f"CICS {verbo}",
                 **({"candidatos": cand} if cand is not None else {}))
            if cand == []:
                problemas.append({"linha": ini, "aviso": True, "motivo": f"CICS {verbo} sem alvo resolvido"})
        elif tipo == "CICS" and verbo in ("SEND", "RECEIVE"):
            fato("TELA", ini, fim, op=verbo, rotulo=op.get("MAP", ""), texto=corpo)
        else:
            fato(tipo, ini, fim, verbo=verbo, texto=corpo)

    # Variáveis que um INSERT ou UPDATE leva para a tabela: valor fixo posto nelas é regra.
    gravadas = {x.split(".")[-1] for f in fatos if f["tipo"] == "SQL" and f["verbo"] in ("INSERT", "UPDATE", "MERGE")
                for x in re.findall(r":([\w.-]+)", f["texto"])}

    def msg(n, fim, texto, destino, **mais):
        fato("MSG", n, fim, texto=texto, destino=destino, **mais)

    for n, c in enumerate(cod):
        if not c or n in em_exec or c.strip() in DIRETIVAS:
            continue
        seguinte = next((x for x in cod[n + 1:n + 4] if x and x.strip()), "")
        limpo = sem_literais(c)
        for m in re.finditer(r"(?:^|\s)(?:COPY|\$COPY|-INC|\+\+INCLUDE)\s+['\"]?([\w#@$-]+)", c):
            if limpo[m.start(1):m.start(1) + 1].strip():
                fato("COPY", n + 1, n + 1, membro=m.group(1))
        if n <= proc:
            continue
        for m in re.finditer(rf"(?<![\w-])CALL\s+(?:{LITERAL}|([A-Z][\w-]*))", c):
            if m.group(3):
                cand = resolver(m.group(3), n + 1)
                fato("CALL", n + 1, n + 1, alvo=m.group(3), dinamico=True, candidatos=cand)
                if not cand:
                    problemas.append({"linha": n + 1, "aviso": True, "motivo": "CALL dinâmico sem alvo resolvido"})
                continue
            # Roteador: o módulo real vai no primeiro parâmetro (CALL 'X' USING WRK-MODULO).
            a = re.match(rf"\s*USING\s+({NOME})", c[m.end():] + " " + seguinte)
            via = [v for v in resolver(a.group(1), n + 1) if re.fullmatch(r"[A-Z][A-Z0-9]{5,6}\d", v)] if a else []
            fato("CALL", n + 1, n + 1, alvo=(m.group(1) or m.group(2)).strip(), dinamico=False,
                 **({"repassa": via} if via else {}))
        for m in re.finditer(r"(?<![\w-])(PERFORM|GO)(?![\w-])", limpo):
            resto = c[m.end():] + " " + seguinte
            a = re.match(rf"\s*(?:TO\s+)?({NOME})(?:\s+(?:THRU|THROUGH)\s+({NOME}))?", resto)
            if a and a.group(1) not in ("UNTIL", "VARYING", "WITH", "TEST") and not re.match(
                    rf"\s*{NOME}\s+TIMES", resto):
                fato(m.group(1).replace("GO", "GOTO"), n + 1, n + 1, alvo=a.group(1),
                     **({"ate": a.group(2)} if a.group(2) else {}))
        for m in re.finditer(r"(?<![\w-])(IF|EVALUATE|WHEN)(?![\w-])", limpo):
            texto, fim = condicao(cod, n, m.end())
            if texto:
                tecnico = ("seletor; contam os WHEN" if m.group(1) == "EVALUATE" else
                           "só testa retorno ou fim de leitura" if teste_tecnico(texto) else None)
                fato("COND", n + 1, fim + 1, verbo=m.group(1), texto=texto, **({"tecnico": tecnico} if tecnico else {}))
        for m in re.finditer(r"(?<![\w-])UNTIL(?![\w-])", limpo):
            texto, fim = condicao(cod, n, m.end())
            fato("COND", n + 1, fim + 1, verbo="UNTIL", texto=texto, tecnico="controle de laço")
        for m in re.finditer(r"(?<![\w-])(COMPUTE|ADD|SUBTRACT|MULTIPLY|DIVIDE)(?![\w-])", limpo):
            texto, fim = condicao(cod, n, m.end())
            texto = re.split(r"\s(?:NOT\s+)?(?:ON\s+)?SIZE\s+ERROR|\sEND-(?!OF)", " " + texto)[0].strip()
            conta = m.group(1) in ("ADD", "SUBTRACT") and re.match(r"\+?1\s+(?:TO|FROM)\s", texto)
            fato("CALC", n + 1, fim + 1, verbo=m.group(1), texto=texto, **({"tecnico": "contador"} if conta else {}))
        achou = False
        m = re.search(r"\bMOVE\s+(?:'([^']{4,})'|\"([^\"]{4,})\")", c)
        if not m and re.search(r"\bMOVE\s*$", limpo):
            c = c + " " + seguinte.strip()
            m = re.search(r"\bMOVE\s+(?:'([^']{4,})'|\"([^\"]{4,})\")", c)
            seguinte = next((x for x in cod[n + 2:n + 5] if x and x.strip()), "")
        if m:
            destino = re.search(rf"\bTO\s+({NOME})", c[m.end():] + " " + seguinte)
            if destino and re.search(CAMPO_MSG, destino.group(1)):
                achou = True
                msg(n + 1, n + 1, (m.group(1) or m.group(2)).strip(), destino.group(1))
        m = re.search(rf"\bMOVE\s+({NOME})\s+TO\s+({NOME})", limpo + " " + seguinte)
        if m and not achou and limpo.find("MOVE") >= 0 and re.search(CAMPO_MSG, m.group(1)) and \
                re.search(CAMPO_MSG, m.group(2)) and m.group(1) not in declaradas and not m.group(1).isdigit() and \
                m.start() < len(limpo):
            msg(n + 1, n + 1, f"valor de {m.group(1)}, definido em COPY", m.group(2), origem=m.group(1))
        for m in re.finditer(rf"\bSET\s+({NOME})\s+TO\s+TRUE", limpo + " " + (seguinte if "TRUE" not in limpo else "")):
            if m.start() >= len(limpo):
                continue  # começa na linha seguinte, que terá a sua vez
            pai, texto = niveis88.get(m.group(1), ("", ""))
            if len(texto) >= 4 and re.search(CAMPO_MSG, pai or ""):
                msg(n + 1, n + 1, texto, pai, origem=m.group(1))
        m = re.search(rf"\bMOVE\s+(?:{LITERAL}|([-+]?\d+))\s+TO\s+({NOME})", c if "TO" in limpo or "MOVE" not in limpo else c + " " + seguinte)
        if m and not re.search(CAMPO_MSG, m.group(4)):
            valor = m.group(3) or repr(m.group(1) if m.group(1) is not None else m.group(2))
            if valor.strip("' "):
                fato("FIXO", n + 1, n + 1, alvo=m.group(4), texto=f"{m.group(4)} = {valor}",
                     **({} if m.group(4) in gravadas else {"tecnico": "valor fixo em campo que não aparece num INSERT ou UPDATE; confira os que vão para arquivo"}))
        if re.search(r"(?<![\w-])STRING(?![\w-])", limpo):
            pedacos = []
            for j in range(n, min(n + 25, len(cod))):
                pedacos.append(cod[j] or "")
                if re.search(r"END-STRING|\.\s*$", sem_literais(pedacos[-1])):
                    break
            tudo = " ".join(pedacos)
            destino = re.search(rf"\bINTO\s+({NOME})", sem_literais(tudo))
            literais = [a or b for a, b in re.findall(LITERAL, tudo[:destino.start()])] if destino else []
            if destino and re.search(CAMPO_MSG, destino.group(1)) and len("".join(literais).strip()) >= 4:
                msg(n + 1, j + 1, espacos(" … ".join(x for x in literais if x.strip())), destino.group(1), montada=True)
        m = re.search(rf"(?<![\w-])DISPLAY\s+{LITERAL}", c)
        if m:
            fato("LOG", n + 1, n + 1, texto=(m.group(1) or m.group(2)).strip())
        m = re.search(rf"(?<![\w-])(READ|WRITE|REWRITE)\s+({NOME})", limpo) or \
            re.search(rf"(?<![\w-])(DELETE)\s+({NOME})", limpo)
        if m:
            fato("ARQ", n + 1, n + 1, verbo=m.group(1), alvo=m.group(2))

    nomes = {p["nome"] for p in paragrafos}
    for f in fatos:
        if f["tipo"] in ("PERFORM", "GOTO") and f["alvo"] not in nomes:
            problemas.append({"linha": f["inicio"], "aviso": True,
                              "motivo": f"{f['tipo']} para {f['alvo']}, que não está no fonte (COPY ausente?)"})
    bruto = sum(1 for c in cod if c and re.search(r"\bEXEC\s+SQL\b", sem_literais(c)))
    obtido = sum(1 for f in fatos if f["tipo"] == "SQL")
    if bruto != obtido:
        problemas.append({"linha": 1, "motivo": f"{bruto} EXEC SQL no fonte, {obtido} extraídos"})
    return {"program_id": program_id, "paragrafos": paragrafos, "fatos": fatos, "problemas": problemas}


def extrair(caminho, linhas):
    tipo = reconhecer_tipo(caminho, linhas)
    if tipo in ("cobol", "copybook"):
        return {"tipo": tipo, **extrair_cobol(linhas, tipo == "copybook")}
    if tipo in ("mfs", "bms"):
        return {"tipo": tipo, **extrair_tela(linhas, tipo)}
    return {"tipo": tipo, "program_id": None, "paragrafos": [], "fatos": [], "problemas": [
        {"linha": 1, "aviso": True, "motivo": f"fonte {tipo}: sem extração automática, exige leitura manual"}]}


# ------------------------------------------------------- MFS, DCLGEN e JCL

def extrair_tela(linhas, tipo="mfs"):
    ops = "FMT|MSG|DFLD|MFLD|DO" if tipo == "mfs" else "DFHMSD|DFHMDI|DFHMDF"
    fatos, i = [], 0
    while i < len(linhas):
        inicio, linha = i, linhas[i][:71]
        while len(linhas[i]) > 71 and linhas[i][71] not in " \t" and i + 1 < len(linhas) and \
                not linhas[i].startswith("-"):
            i += 1
            linha = linha.rstrip() + linhas[i][15:71]
        i += 1
        if linha[:1] in "*-":
            continue
        m = re.match(rf"(\S*)\s+({ops})\b\s*(.*)", linha)
        if not m:
            continue
        rotulo, op, resto = m.groups()
        dados = {"op": op, "rotulo": rotulo, "texto": espacos(resto)}
        pos = re.search(r"POS=\((\d+),(\d+)\)", resto)
        if pos:
            dados["pos"] = [int(pos.group(1)), int(pos.group(2))]
        tam = re.search(r"(?:LTH|LENGTH)=(\d+)", resto)
        if tam:
            dados["tamanho"] = int(tam.group(1))
        lit = re.match(r"'([^']*)'", resto) or re.search(r"INITIAL='([^']*)'", resto)
        if lit:
            dados["literal"] = lit.group(1)
        fatos.append({"tipo": "TELA", "inicio": inicio + 1, "fim": i, "paragrafo": tipo.upper(), **dados})
    return {"program_id": None, "paragrafos": [], "fatos": fatos,
            "problemas": [] if fatos else [{"linha": 1, "motivo": "tela sem campos reconhecidos"}]}


def extrair_dclgen(caminho):
    texto = " ".join((codigo_cobol(l) or "") for l in ler_linhas(caminho))
    m = re.search(r"DECLARE\s+([\w.]+)\s+TABLE\s*\((.*?)\)\s*END-EXEC", texto, re.S)
    if not m:
        return None
    colunas = []
    for parte in separar(espacos(m.group(2))):
        c = re.match(r"(\w+)\s+(\w+(?:\s*\([^)]*\))?)(.*)", parte)
        if c:
            colunas.append({"coluna": c.group(1), "tipo": espacos(c.group(2)), "nulo": "NOT NULL" not in c.group(3)})
    return {"membro": caminho.stem.upper(), "tabela": m.group(1).split(".")[-1], "colunas": colunas}


def extrair_jcl(caminho):
    passos = []
    for n, l in enumerate(ler_linhas(caminho), 1):
        m = re.match(r"//(\S*)\s+EXEC\s+(?:PGM=)?([\w$#@]+)", l)
        if m and not l.startswith("//*"):
            passos.append({"passo": m.group(1), "programa": m.group(2), "linha": n})
    return {"arquivo": caminho.name, "passos": passos}


