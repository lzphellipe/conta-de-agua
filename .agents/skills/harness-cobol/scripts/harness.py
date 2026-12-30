#!/usr/bin/env python3
"""Harness da engenharia reversa multiagente: estado, mensagens e travas.

Só biblioteca padrão. Os agentes escrevem Markdown; este script decide se a
etapa passou. Uma etapa só passa se a anterior passou e se os fontes e as
entregas anteriores não mudaram desde então.

  harness.py reconhecer --base . [--saida docs/reverso-perfil]   examina o repositório e propõe o perfil
  harness.py iniciar  --raiz docs/reverso [--perfil P.json | --fonte DIR] [--programas A,B]
                      [--por NOME --citacao "palavras da pessoa"]   exigidos quando o perfil é uma proposta
  harness.py status   --raiz docs/reverso
  harness.py extrair  --raiz docs/reverso
  harness.py trava N  --raiz docs/reverso
  harness.py conferir N --raiz docs/reverso [--programa P] [--ajustar-linhas]   ensaio da trava, não conta tentativa
  harness.py reabrir N --raiz docs/reverso --por NOME --citacao "palavras da pessoa"
  harness.py perfil   --raiz docs/reverso --perfil P.json [--manter-programas]   atualiza uma rodada em andamento
  harness.py mensagem --raiz docs/reverso --de A --para B --ato ENTREGAR --etapa 2 --assunto ... [--anexo ...]
  harness.py retomar  --raiz docs/reverso [--de analista/PROG]   de onde continuar, lido dos arquivos
  harness.py checkpoint --raiz docs/reverso --de analista/PROG --feito ... --proximo ... [--lido ARQ:INI-FIM] [--duvida ...]
  harness.py aprovar  --raiz docs/reverso --por NOME --citacao "palavras da pessoa"
  harness.py cobertura --raiz docs/reverso [--programa P]   o que já virou regra, o que foi descartado e o que falta
  harness.py conformidade --raiz docs/reverso      confere os requisitos do perfil, um a um
  harness.py decisao  --raiz docs/reverso --de analista/PROG --titulo T --pergunta P --opcao "A) …" --opcao "B) …" --recomendacao R
  harness.py descartar --raiz docs/reverso --de analista/PROG --fato ID[,ID] --motivo M   (ou --retirar)
  harness.py decidir  DEC-001 --raiz docs/reverso --resposta R --por NOME --citacao "palavras da pessoa"
  harness.py auditar  --raiz docs/reverso          governança: registro, selo, papéis e amostra do auditor
  harness.py selar    --raiz docs/reverso --por NOME --citacao "palavras da pessoa"   aceita mudança no legado ou nos scripts
  harness.py hash     ARQUIVO

Código de saída: 0 passou, 1 trava reprovou, 2 uso incorreto.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extrator  # noqa: E402
import governanca  # noqa: E402
from leitores import DE_OUTRO, LEITORES, generico, leitor_de  # noqa: E402

ETAPAS = ["Escopo", "Extração", "Regras", "Refutação", "Dados", "Aprovação humana", "Histórias", "Paridade"]
DONOS = ["maestro", "extrator", "analista", "refutador", "dados", "humano", "historias", "paridade"]
AGENTES = set(DONOS)
ATOS = {"PEDIR", "ENTREGAR", "PERGUNTAR", "RESPONDER", "REFUTAR", "CONFIRMAR", "BLOQUEAR", "ESCALAR"}
TIPOS_RN = {"validação", "elegibilidade", "cálculo", "persistência", "consulta", "navegação", "mensagem", "integração", "tela",
            "segurança", "agendamento"}
CONFIANCA = {"alta", "média", "baixa"}
VEREDITOS = {"CONFIRMADA", "CORRIGIR", "REFUTADA", "INDECIDÍVEL"}
PADRAO = {"perfil": None, "titulo": "", "fonte": None, "dclgen": None, "jcl": None, "programas": [],
          "tabelas_tecnicas": [], "paragrafos_tecnicos": [], "insumos_dados": [], "insumos_escopo": [],
          "somente_leitura": [], "limite_linhas_historia": 200, "fora_do_escopo": [], "escopo_padrao": {},
          "termos_proibidos": {}, "ddl_destino": None, "secoes_user_story": [], "secoes_technical_spec": [],
          "exige_fundacao": False, "roteiro": None, "requisitos": [],
          "ignorar": extrator.IGNORAR, "esquemas": [], "situacao": "aprovado", "aprovacao_perfil": None, "sem_regra": [],
          "observacoes": [],
          "fatos_criticos": sorted(extrator.COM_REGRA)}
RN = r"RN-[A-Z0-9_$#@]+-\d{3}"
FATO = rf"(?:{'|'.join(extrator.NUCLEO)})-[A-Z0-9_$#@]+-\d+(?:\.\d+)?"
DEC = r"DEC-\d{3}"


def agora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ler(caminho):
    return caminho.read_text(encoding="utf-8") if caminho.is_file() else ""


def gravar_json(caminho, dados):
    """Troca o arquivo de uma vez: interrupção no meio não deixa JSON pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    novo = caminho.with_name(caminho.name + ".novo")
    novo.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(novo, caminho)


def sem_comentarios(texto):
    return re.sub(r"<!--.*?-->", "", texto, flags=re.S)


def compacto(texto):
    return re.sub(r"\s+", " ", texto).strip()


def digerir(arquivos, raiz):
    h = hashlib.sha256()
    for a in sorted(arquivos):
        h.update(str(a.relative_to(raiz)).encode() + b"\0" + a.read_bytes() + b"\0")
    return h.hexdigest()


def blocos(texto, padrao):
    """[(id, título, corpo)] para cada '## ID — título'."""
    partes = re.split(rf"^##\s+({padrao})\s*(?:[—–-]\s*(.*))?$", sem_comentarios(texto), flags=re.M)
    return [(partes[i], (partes[i + 1] or "").strip(), re.split(r"^## ", partes[i + 2], flags=re.M)[0])
            for i in range(1, len(partes), 3)]


def campo(corpo, nome):
    m = re.search(rf"^- \*\*{nome}(?::\*\*|\*\*:)[ \t]*(.*)$", corpo, re.M)
    return m.group(1).strip() if m else ""


def tabela(texto):
    """Linhas da primeira tabela Markdown como dicionários."""
    linhas = [l.strip() for l in sem_comentarios(texto).splitlines() if l.strip().startswith("|")]
    if len(linhas) < 2:
        return []
    celulas = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l.strip("|"))] for l in linhas]
    return [dict(zip([c.lower() for c in celulas[0]], c)) for c in celulas[1:]
            if not all(re.fullmatch(r":?-+:?", x) for x in c) and c != celulas[0]]


class Projeto:
    def __init__(self, raiz):
        self.raiz = Path(raiz)
        cfg = self.raiz / "harness.json"
        if not cfg.is_file():
            raise SystemExit(f"{cfg} não existe: rode 'iniciar' primeiro")
        self.cfg = {**PADRAO, **json.loads(cfg.read_text(encoding="utf-8"))}
        self.base = Path(self.cfg["base"])
        self._catalogo = None
        self.estado = json.loads(ler(self.raiz / "estado.json") or '{"etapas": {}}')

    def caminho(self, nome):
        return self.base / self.cfg[nome] if self.cfg.get(nome) else None

    def lista(self, nome):
        v = self.cfg.get(nome) or []
        return [self.base / x for x in ([v] if isinstance(v, str) else v)]

    @property
    def catalogo(self):
        if self._catalogo is None:
            self._catalogo = extrator.catalogar([x for x in self.lista("fonte") if x.is_dir()], self.cfg["ignorar"])
        return self._catalogo

    @property
    def indice(self):
        return json.loads(ler(self.raiz / "fatos" / "indice.json") or "{}")

    def programas(self):
        return self.cfg["programas"]

    def achar_fonte(self, nome):
        """Arquivos que o nome ou o fim de caminho pode indicar: 'Pedido.java' ou 'venda/Pedido.java'."""
        alvo = nome.replace("\\", "/").strip("/").lower()
        todos = [(rel, c) for c, rel in self.catalogo.values()]
        for x in (self.caminho("dclgen"), self.caminho("jcl")):
            if x and x.is_dir():
                todos += [(c.name, c) for c in x.iterdir() if c.is_file()]
        for x in self.lista("esquemas"):
            todos += [(c.name, c) for c in ([x] if x.is_file() else x.rglob("*")) if c.is_file()]
        # Copybook só com dados não é programa, mas o valor do nível 88 e o PIC são prova.
        vistos = {c for _, c in todos}
        for pasta in self.lista("fonte"):
            todos += [(rel, c) for c, rel in extrator.percorrer(pasta, self.cfg["ignorar"]) if c not in vistos and leitor_de(c)] if pasta.is_dir() else []
        exato = [c for rel, c in todos if rel.lower() == alvo]
        return exato[:1] or [c for rel, c in todos if ("/" + rel.lower()).endswith("/" + alvo)]

    def arquivo_fonte(self, nome):
        achados = self.achar_fonte(nome)
        return achados[0] if len(achados) == 1 else None

    def fonte_de(self, prog):
        return self.catalogo[prog][0] if prog in self.catalogo else None

    def fatos(self, prog):
        t = ler(self.raiz / "fatos" / f"{prog}.json")
        return json.loads(t) if t else None

    def regras(self):
        return {p: blocos(ler(self.raiz / "regras" / f"{p}.md"), RN) for p in self.programas()}

    def decisoes(self):
        return {i: c for i, _, c in blocos(ler(self.raiz / "decisoes.md"), DEC)}

    def decisao_fechada(self, texto):
        dec = self.decisoes()
        return any(campo(dec.get(d, ""), "Estado").lower() == "fechada" for d in re.findall(DEC, texto))

    def historias(self):
        pasta = self.raiz / "historias"
        return sorted(p for p in pasta.iterdir() if p.is_dir()) if pasta.is_dir() else []

    def entregas(self, n):
        """Arquivos cujo conteúdo a etapa N atesta."""
        r = self.raiz
        fixos = {0: ["escopo.md", "harness.json"], 4: ["dados/de-para.md"], 5: ["decisoes.md", governanca.PARECER], 7: ["paridade.md"]}
        if n in fixos:
            return [r / f for f in fixos[n] if (r / f).is_file()]
        if n == 1:
            achados = [r / "fatos" / f"{p}.json" for p in self.programas()]
            achados += [r / "fatos" / "indice.json"]
        elif n == 2:
            achados = [r / "regras" / f"{p}.md" for p in self.programas()] + [r / "descartes.md"]
        elif n == 3:
            achados = [r / "refutacao" / f"{p}.md" for p in self.programas()]
        else:
            achados = [a for h in self.historias() for a in h.iterdir() if a.suffix == ".md"]
        return [a for a in achados if a.is_file()]

    def fontes(self):
        achados = []
        for p in self.programas():
            f = self.fatos(p)
            a = self.fonte_de(p)
            if f and a:
                achados.append((p, a, f["sha256"]))
        return achados

    def situacao(self, n):
        """'passou', 'pendente' ou 'vencida' (algo que ela atesta mudou)."""
        reg = self.estado["etapas"].get(str(n))
        if not reg:
            return "pendente"
        if n > 0 and self.situacao(n - 1) != "passou":
            return "vencida"
        if n == 1 and any(extrator.sha256(a) != h for _, a, h in self.fontes()):
            return "vencida"
        return "passou" if reg["digest"] == digerir(self.entregas(n), self.raiz) else "vencida"

    def salvar(self):
        gravar_json(self.raiz / "estado.json", self.estado)


# ------------------------------------------------------------------ travas

def trava_escopo(p):
    e, t = [], sem_comentarios(ler(p.raiz / "escopo.md"))
    if not t:
        return ["escopo.md não existe"]
    for nome in ("Objetivo", "Autorização", "Processo de negócio", "Fora do escopo"):
        if not campo(t, nome):
            e.append(f"escopo.md: campo '{nome}' vazio")
    if not p.programas():
        e.append("harness.json: nenhum programa em 'programas'")
    e += [f"{x}: está em 'fora_do_escopo' do perfil" for x in p.programas() if x in p.cfg["fora_do_escopo"]]
    pastas = ", ".join(str(x) for x in p.lista("fonte"))
    if not p.catalogo:
        e.append(f"pasta de fontes vazia ou ausente: {pastas}")
    e += [f"{x}: sem fonte em {pastas}; peça à pessoa, não reconstrua" for x in p.programas() if x not in p.catalogo]
    return e


def nomenclatura(p, arquivos):
    """Termos que o projeto proíbe. Nome literal de arquivo ou objeto vai entre crases."""
    e = []
    for a in arquivos:
        if a.suffix != ".md":
            continue
        texto = re.sub(r"```.*?```|`[^`\n]*`", lambda m: "\n" * m.group().count("\n"), ler(a), flags=re.S)
        for i, l in enumerate(texto.splitlines(), 1):
            for termo, certo in p.cfg["termos_proibidos"].items():
                if re.search(rf"(?<![\w-]){re.escape(termo)}(?![\w-])", l, re.I):
                    e.append(f"{a.relative_to(p.raiz)}:{i}: use '{certo}' no lugar de '{termo}'")
    return e


def ler_ddl(caminho):
    """{tabela: {colunas}} de um DDL com CREATE TABLE, com ou sem colchetes."""
    texto = re.sub(r"--[^\n]*", "", caminho.read_bytes().decode("latin-1")).replace("[", "").replace("]", "")
    mapa = {}
    for nome, corpo in re.findall(r"CREATE\s+TABLE\s+([\w.]+)\s*\((.*?)\n\s*\)", texto, re.S | re.I):
        mapa[nome.split(".")[-1].lower()] = {
            m.group(1).lower() for m in (re.match(r"\s*(\w+)\s+\w", l) for l in extrator.separar(corpo)) if m}
    return mapa


def trava_extracao(p):
    e = []
    for prog in p.programas():
        f = p.fatos(prog)
        if not f:
            e.append(f"{prog}: sem fatos; rode 'extrair'")
            continue
        fonte = p.fonte_de(prog)
        if not fonte or extrator.sha256(fonte) != f["sha256"]:
            e.append(f"{prog}: o fonte mudou depois da extração; rode 'extrair'")
        elif json.dumps(extrator.extrair(fonte, prog, p.catalogo[prog][1]), sort_keys=True) != json.dumps(f, sort_keys=True):
            e.append(f"{prog}: fatos diferentes do que o extrator produz; não edite fatos/ à mão")
        e += [f"{prog}:{x['linha']}: {x['motivo']}" for x in f["problemas"] if not x.get("aviso")]
    if not p.indice:
        e.append("fatos/indice.json não existe")
    elif not e:
        novo = extrator.montar_indice([p.fatos(x) for x in p.programas()], p.catalogo, p.caminho("dclgen"), p.caminho("jcl"), p.lista("esquemas"))
        if json.dumps(novo, sort_keys=True) != json.dumps(p.indice, sort_keys=True):
            e.append("fatos/indice.json: diferente do que o extrator produz, ou outro fonte mudou; rode 'extrair'")
    return e


def criticos(p, prog):
    """Fatos que precisam virar regra ou ter descarte justificado."""
    return [f for f, motivo in classificar(p, prog) if motivo is None]


def classificar(p, prog):
    """[(fato, motivo)] dos tipos críticos; motivo None quando o fato precisa de destino."""
    paragrafo = [re.compile(x) for x in p.cfg["paragrafos_tecnicos"]]
    tabelas, saida = set(p.cfg["tabelas_tecnicas"]), []
    for f in (p.fatos(prog) or {"fatos": []})["fatos"]:
        if f["tipo"] not in p.cfg["fatos_criticos"]:
            continue
        if f["tipo"] == "SQL" and f["verbo"] not in extrator.SQL_LEITURA | extrator.SQL_ESCRITA | {"CALL", "WITH"}:
            continue
        motivo = f.get("tecnico")
        if any(t.search(f["paragrafo"]) for t in paragrafo):
            motivo = "parágrafo técnico do perfil"
        elif f["tipo"] == "SQL" and f["tabelas"] and set(f["tabelas"]) <= tabelas or f["tipo"] == "DADO" and f["alvo"] in tabelas:
            motivo = "tabela técnica do perfil"
        saida.append((f, motivo))
    return saida


def grupo(f):
    """Repetições que uma citação só resolve: a mesma chamada ou leitura, no mesmo programa."""
    if f["tipo"] == "CALL":
        return f"CALL {f['alvo']}"
    if f["tipo"] in ("DADO", "ARQ") and f["verbo"] in ("LER", "READ"):
        return f"{f['tipo']} {f['verbo']} {f['alvo']} {f.get('meio', '')}"
    return f["id"]


def ler_descartes(p):
    """{fato: motivo}. Uma linha aceita vários fatos separados por vírgula."""
    saida = {}
    for l in tabela(ler(p.raiz / "descartes.md")):
        for x in re.split(r"[,\s]+", l.get("fato", "").replace("`", "")):
            if x:
                saida[x] = l.get("motivo", "")
    return saida


def fatos_citados(corpo):
    return set(re.findall(FATO, campo(corpo, "Fatos")))


def sem_destino(p, prog, com_destino):
    crit = criticos(p, prog)
    resolvidos = {grupo(f) for f in crit if f["id"] in com_destino}
    return [f for f in crit if grupo(f) not in resolvidos]


def ancoras(texto):
    """[arquivo, início, fim, trecho, nº da linha no Markdown] de cada par Fonte/Trecho, na ordem."""
    pares, linhas = [], texto.splitlines()
    for n, l in enumerate(linhas):
        if re.match(r"##\s", l):
            pares.append(None)  # um trecho nunca completa a Fonte da regra anterior
        m = re.match(r"\s*- \*\*(Fonte|Trecho)(?::\*\*|\*\*:)\s*(.*)$", l)
        if not m:
            continue
        if m.group(1) == "Fonte":
            for arq, ini, fim in re.findall(r"([^\s`:,;]+):(\d+)(?:\s*[-–]\s*(\d+))?", m.group(2)):
                pares.append([arq, int(ini), int(fim or ini), None, n])
            continue
        trecho = m.group(2).replace("`", "").strip()
        if not trecho and n + 1 < len(linhas) and linhas[n + 1].strip().startswith("```"):
            bloco = []
            for x in linhas[n + 2:]:
                if x.strip().startswith("```"):
                    break
                bloco.append(x)
            trecho = " ".join(bloco)
        ultimo = max((k for k, x in enumerate(pares) if x is None), default=-1)
        vago = next((x for x in pares[ultimo + 1:] if x[3] is None), None)
        if vago and trecho:
            vago[3] = trecho
    return [x for x in pares if x]


def leituras(fonte):
    """Formas literais de copiar cada linha do fonte, dadas pelo leitor da linguagem. Comentário vira vazio."""
    linhas = extrator.ler_linhas(fonte)
    leitor = leitor_de(fonte)
    return leitor.formas(fonte, linhas) if leitor else [linhas]


def grudar(texto):
    return re.sub(r"\s+", "", texto)


def partes_do_trecho(trecho):
    return [grudar(x) for x in re.split(r"…|\.\.\.", trecho) if grudar(x)]


def conferir_ancora(p, arq, ini, fim, trecho, *_):
    fonte = p.arquivo_fonte(arq)
    if not fonte:
        varios = p.achar_fonte(arq)
        return (f"{arq} existe em {len(varios)} pastas; escreva mais do caminho, como na ficha" if varios
                else f"arquivo {arq} não existe nos fontes")
    formas = leituras(fonte)
    total = len(formas[0])
    if not 1 <= ini <= fim <= total:
        return f"{arq}:{ini}-{fim} fora do arquivo ({total} linhas)"
    if fim - ini > 80:
        return f"{arq}:{ini}-{fim} cobre mais de 80 linhas; aponte o trecho exato"
    if not trecho:
        return f"{arq}:{ini}-{fim} sem Trecho literal"
    partes = partes_do_trecho(trecho)
    if sum(len(x) for x in partes) < 8:
        return f"{arq}:{ini}-{fim} trecho curto demais para provar algo"
    falta = None
    for forma in formas:
        texto, pos = grudar("".join(forma[ini - 1:fim])), 0
        for parte in partes:
            achou = texto.find(parte, pos)
            if achou < 0:
                falta = falta or parte
                break
            pos = achou + len(parte)
        else:
            return None
    onde = localizar(formas, partes)
    dica = f"; o trecho está em {onde[0][0]}-{onde[0][1]}" if len(onde) == 1 else (
        f"; o trecho aparece em {len(onde)} lugares: {', '.join(f'{a}-{b}' for a, b in onde[:5])}" if onde
        else "; o trecho não existe no arquivo, copie de novo do fonte" + (
            " e sem o comentário" if re.search(r"//|/\*|<!--", trecho) else ""))
    return f"{arq}:{ini}-{fim} não contém `{falta[:60]}` (espaços ignorados){dica}"


def localizar(formas, partes):
    """Faixas do arquivo que contêm todas as partes, em ordem, em até 80 linhas."""
    for forma in formas:
        texto, dono = [], []
        for n, l in enumerate(forma, 1):
            g = grudar(l)
            texto.append(g)
            dono += [n] * len(g)
        texto, faixas, pos = "".join(texto), [], 0
        while (a := texto.find(partes[0], pos)) >= 0:
            pos, b = a + 1, a + len(partes[0])
            for parte in partes[1:]:
                k = texto.find(parte, b)
                if k < 0:
                    b = -1
                    break
                b = k + len(parte)
            if b > 0 and dono[b - 1] - dono[a] <= 80:
                faixas.append((dono[a], dono[b - 1]))
        if faixas:
            return faixas
    return []


def ajustar_linhas(p):
    """Corrige o número das linhas quando o trecho é literal e só existe em um lugar do arquivo."""
    feitos = []
    for prog in p.programas():
        arq = p.raiz / "regras" / f"{prog}.md"
        texto = ler(arq)
        linhas = texto.split("\n")
        for nome, ini, fim, trecho, n in ancoras(texto):
            fonte = p.arquivo_fonte(nome)
            if not fonte or not trecho or not conferir_ancora(p, nome, ini, fim, trecho):
                continue
            partes = partes_do_trecho(trecho)
            onde = localizar(leituras(fonte), partes) if sum(map(len, partes)) >= 20 else []
            if len(onde) != 1:
                continue
            velha = rf"({re.escape(nome)}):{ini}(?:\s*[-–]\s*{fim})?(?!\d)"
            linhas[n], trocas = re.subn(velha, rf"\g<1>:{onde[0][0]}-{onde[0][1]}", linhas[n], count=1)
            if trocas:
                feitos.append(f"regras/{prog}.md:{n + 1}: {nome}:{ini}-{fim} -> {onde[0][0]}-{onde[0][1]}")
        novo = "\n".join(linhas)
        if novo != texto:
            arq.write_text(novo, encoding="utf-8")
    return feitos


def confianca(texto):
    """'média (depende do COPY)' vale 'média'; 'média/alta' não vale nada."""
    m = re.match(r"\W*(alta|m[ée]dia|baixa)\b(?!\s*(?:[/–-]|a|e|ou)\s*(?:alta|m[ée]dia|baixa))", texto.lower())
    return m.group(1).replace("media", "média") if m else ""


def trava_regras(p):
    e, regras = [], p.regras()
    descartes = ler_descartes(p)
    e += [f"descartes.md: {k} sem motivo" for k, v in descartes.items() if len(v) < 10]
    todos = {f["id"] for prog in p.programas() for f in (p.fatos(prog) or {"fatos": []})["fatos"]}
    e += [f"descartes.md: fato inexistente {k}" for k in descartes if k not in todos]
    vistos, citados = set(), set()
    for prog, rns in regras.items():
        crit = criticos(p, prog)
        if not rns and crit:
            e.append(f"regras/{prog}.md: nenhuma regra, mas há {len(crit)} fatos críticos")
        cabecalhos = re.findall(r"^#+\s+RN-.*$", sem_comentarios(ler(p.raiz / "regras" / f"{prog}.md")), re.M)
        if len(cabecalhos) != len(rns):
            e.append(f"regras/{prog}.md: {len(cabecalhos) - len(rns)} título(s) fora do formato '## RN-{prog}-001 — título'")
        for rn, titulo, corpo in rns:
            if rn in vistos:
                e.append(f"{rn}: id repetido")
            vistos.add(rn)
            if not rn.startswith(f"RN-{prog}-"):
                e.append(f"{rn}: está no arquivo de {prog}")
            if not titulo:
                e.append(f"{rn}: sem título")
            if campo(corpo, "Tipo").lower() not in TIPOS_RN:
                e.append(f"{rn}: Tipo '{campo(corpo, 'Tipo')}' inválido; use {', '.join(sorted(TIPOS_RN))}")
            if confianca(campo(corpo, "Confiança")) not in CONFIANCA:
                e.append(f"{rn}: Confiança '{campo(corpo, 'Confiança')[:40]}' inválida; comece por alta, média ou baixa")
            if len(campo(corpo, "Regra")) < 20:
                e.append(f"{rn}: campo Regra vazio ou curto")
            pares = ancoras(corpo)
            if not pares:
                e.append(f"{rn}: sem Fonte no formato `arquivo:início-fim`")
            for a in pares:
                erro = conferir_ancora(p, *a)
                if erro:
                    e.append(f"{rn}: {erro}")
            ids = fatos_citados(corpo)
            e += [f"{rn}: fato inexistente {i}" for i in sorted(ids - todos)]
            citados |= ids
    for prog in p.programas():
        for f in sem_destino(p, prog, citados | set(descartes)):
            e.append(f"{f['id']}: sem regra nem descarte ({' '.join(x for x in resumo(f) if x)})")
    return e


def resumo(f):
    return f.get("verbo", ""), ", ".join(f.get("tabelas", [])) or f.get("alvo", ""), f.get("texto", "")[:60] if f["tipo"] != "SQL" else ""


def trava_refutacao(p):
    e, descartados = [], set(ler_descartes(p))
    for prog, rns in p.regras().items():
        if not rns:
            continue
        arq = p.raiz / "refutacao" / f"{prog}.md"
        texto = sem_comentarios(ler(arq))
        if not texto:
            e.append(f"refutacao/{prog}.md não existe")
            continue
        atual = extrator.sha256(p.raiz / "regras" / f"{prog}.md")
        if campo(texto, "Regras sha256").strip("`") != atual:
            e.append(f"refutacao/{prog}.md: revisou outra versão das regras (hash atual {atual[:12]}…); refaça a revisão")
        linhas = {l.get("rn", ""): l for l in tabela(texto)}
        for rn, _, _ in rns:
            l = linhas.get(rn)
            veredito = (l or {}).get("veredito", "").upper()
            if veredito not in VEREDITOS:
                e.append(f"{rn}: sem veredito válido")
            elif veredito in ("CORRIGIR", "REFUTADA"):
                e.append(f"{rn}: {veredito}; devolva ao analista: {l.get('motivo', '')}")
            elif len(l.get("tentativa", "")) < 15:
                e.append(f"{rn}: diga o que tentou para derrubar a regra")
            elif veredito == "INDECIDÍVEL" and not re.search(DEC, l.get("motivo", "")):
                e.append(f"{rn}: INDECIDÍVEL precisa apontar uma DEC-nnn")
        e += [f"refutacao/{prog}.md: {x} não existe nas regras" for x in linhas if x and x not in {r[0] for r in rns}]
        if not campo(texto, "Regras que faltam"):
            e.append(f"refutacao/{prog}.md: preencha 'Regras que faltam' (ou 'nenhuma, conferi …')")
        tem = [f["id"] for f in (p.fatos(prog) or {"fatos": []})["fatos"] if f["id"] in descartados]
        if tem and len(campo(texto, "Descartes")) < 15:
            e.append(f"refutacao/{prog}.md: preencha 'Descartes': este programa tem {len(tem)} fatos descartados, diga o que conferiu")
    return e


def trava_dados(p):
    e, dec = [], p.decisoes()
    linhas = tabela(ler(p.raiz / "dados" / "de-para.md"))
    mapa = {(l.get("tabela legado", "").upper(), l.get("coluna legado", "").upper()): l for l in linhas}
    tabelas, escritas, fora = {t for t, _ in mapa}, p.indice.get("escritas", {}), ler_descartes(p)
    for prog in p.programas():
        for f in criticos(p, prog):
            w = escritas.get(f["id"])
            if not w or f["id"] in fora:
                continue
            if "via" in w:
                if w["via"] not in p.programas():
                    e.append(f"{w['via']}: faz a gravação chamada em {f['id']} e está fora da rodada; inclua o programa ou descarte o fato")
                continue
            tab = w["tabela"]
            # "TABELA | *" serve para a tabela inteira, mas só como pendência: coluna mapeada é uma por linha.
            curinga = mapa.get((tab, "*"), {}).get("estado", "").lower()
            for col in w["colunas"]:
                if col == "*" and tab in tabelas or (tab, col) in mapa or curinga in ("sem-destino", "decidir"):
                    continue
                e.append(f"{tab}.{col}: gravada em {f['id']} e ausente do de-para")
                mapa[(tab, col)] = {"estado": "sem-destino", "origem do destino": "DEC"}
    insumos = [Path(x).name for x in p.cfg["insumos_dados"]]
    e += [f"insumo ausente: {x}; peça à pessoa" for x in p.cfg["insumos_dados"] if not (p.base / x).exists()]
    arq_ddl = p.caminho("ddl_destino")
    ddl = ler_ddl(arq_ddl) if arq_ddl and arq_ddl.is_file() else None
    for (t, c), l in mapa.items():
        estado = l.get("estado", "").lower()
        if estado == "mapeado" and c == "*" and any("*" not in w.get("colunas", "*") for w in escritas.values() if w.get("tabela") == t):
            e.append(f"{t}.*: o fonte lista as colunas; mapeie uma por linha")
        elif estado == "mapeado":
            if not l.get("destino") or not l.get("origem do destino"):
                e.append(f"{t}.{c}: mapeado sem destino ou sem origem do destino")
                continue
            if insumos and not any(x in l["origem do destino"] for x in insumos):
                e.append(f"{t}.{c}: a origem do destino precisa citar um arquivo de 'insumos_dados'")
            if ddl is not None:
                partes = l["destino"].strip("`").lower().split(".")
                if len(partes) < 2 or partes[-1] not in ddl.get(partes[-2], ()):
                    e.append(f"{t}.{c}: destino {l['destino']} não existe em {arq_ddl.name}")
        elif estado in ("sem-destino", "decidir"):
            origem = l.get("origem do destino", "")
            if origem != "DEC" and not any(d in dec for d in re.findall(DEC, origem)):
                e.append(f"{t}.{c}: {estado} precisa apontar uma DEC-nnn existente")
        else:
            e.append(f"{t}.{c}: Estado deve ser mapeado, sem-destino ou decidir")
    return e if linhas or not e else ["dados/de-para.md não existe ou não tem tabela"] + e


def trava_aprovacao(p):
    e = []
    for i, c in p.decisoes().items():
        if campo(c, "Estado").lower() != "fechada":
            e.append(f"{i}: aberta — {campo(c, 'Pergunta')}")
        elif not campo(c, "Resposta") or not campo(c, "Decidido por"):
            e.append(f"{i}: fechada sem Resposta ou sem Decidido por")
        elif campo(c, "Decidido por").split("/")[0].strip().lower() in AGENTES - {"humano"}:
            e.append(f"{i}: decidida por um agente; só a pessoa decide")
    e += governanca.problemas_do_parecer(p, sys.modules[__name__])
    a = p.estado.get("aprovacao")
    if not a:
        e.append("falta a aprovação da pessoa: registre com 'aprovar'")
    elif a["digest"] != digerir([x for n in range(2, 6) for x in p.entregas(n)], p.raiz):
        e.append("regras, dados ou decisões mudaram depois da aprovação; peça de novo")
    return e


def trava_historias(p):
    e, hs, limite = [], p.historias(), p.cfg["limite_linhas_historia"]
    validas = {rn for rns in p.regras().values() for rn, _, _ in rns}
    if not any(h.name[:2] != "00" for h in hs):
        return ["historias/: nenhuma história de negócio"]
    if p.cfg["exige_fundacao"] and not any(h.name[:2] == "00" for h in hs):
        e.append("historias/: falta a fundação técnica (00-…), exigida pelo perfil")
    for h in hs:
        if not re.fullmatch(r"\d{2}-[a-z0-9-]+", h.name):
            e.append(f"historias/{h.name}: use NN-nome-curto")
        faixa = governanca.LINGUAGEM.get("historias")
        if faixa and h.name[:2].isdigit() and int(h.name[:2]) and not faixa[0] <= int(h.name[:2]) <= faixa[1]:
            e.append(f"historias/{h.name}: este harness usa os números {faixa[0]:02d} a {faixa[1]:02d}, para não colidir com o outro no hub")
        for nome in ("user_story.md", "technical_spec.md"):
            t = sem_comentarios(ler(h / nome))
            if not t:
                e.append(f"{h.name}/{nome} não existe")
                continue
            if limite and len(ler(h / nome).splitlines()) > limite:
                e.append(f"{h.name}/{nome}: {len(ler(h / nome).splitlines())} linhas, limite {limite}; divida a história")
            chave = "secoes_" + nome[:-3]
            titulos = [x.lower() for x in re.findall(r"^#+\s+(.*)$", t, re.M)]
            e += [f"{h.name}/{nome}: falta a seção '{x}'" for x in p.cfg[chave]
                  if h.name[:2] != "00" and not any(x.lower() in y for y in titulos)]
            if h.name[:2] == "00":  # fundação técnica: não tem regra de negócio
                continue
            citadas = set(re.findall(RN, t))
            if not citadas:
                e.append(f"{h.name}/{nome}: não cita nenhuma RN")
            e += [f"{h.name}/{nome}: {x} não existe" for x in sorted(citadas - validas)]
        if h.name[:2] == "00":
            continue
        us = sem_comentarios(ler(h / "user_story.md"))
        cenarios = re.split(r"^\s*(?:Cenário|Esquema do Cenário):", us, flags=re.M)
        if len(cenarios) < 2:  # formato do projeto: "### nome" dentro de "## Critérios de aceite"
            secao = re.search(r"^##\s+[^\n]*Critérios de aceite[^\n]*\n(.*?)(?=^##\s|\Z)", us, re.M | re.S)
            cenarios = re.split(r"^###\s+", secao.group(1), flags=re.M) if secao else []
        if len(cenarios) < 2:
            e.append(f"{h.name}: sem critério de aceite em Gherkin")
        for c in cenarios[1:]:
            if not all(re.search(rf"^\s*(?:\*\*)?{x}\b", c, re.M) for x in ("Dado", "Quando", "Então")):
                e.append(f"{h.name}: cenário '{c.splitlines()[0].strip()}' sem Dado, Quando e Então")
    return e


def trava_paridade(p):
    e = []
    linhas = {l.get("rn", ""): l for l in tabela(ler(p.raiz / "paridade.md"))}
    onde = {h.name[:2]: set(re.findall(RN, sem_comentarios(ler(h / "user_story.md")))) for h in p.historias()}
    if not any(h.name[:2] != "00" for h in p.historias()):
        e.append("paridade sem histórias não aprova")
    total = 0
    for rns in p.regras().values():
        for rn, _, _ in rns:
            total += 1
            l = linhas.get(rn)
            if not l:
                e.append(f"{rn}: ausente de paridade.md")
                continue
            r = l.get("resultado", "").upper()
            if r == "COBERTA":
                alvo = re.findall(r"US-(\d{2})", l.get("história", ""))
                if not alvo or not all(rn in onde.get(a, set()) for a in alvo):
                    e.append(f"{rn}: COBERTA, mas a história indicada não cita a regra")
                if len(l.get("prova", "")) < 10:
                    e.append(f"{rn}: COBERTA sem prova (cite o cenário ou item)")
            elif r in ("FORA", "MUDOU"):
                if not p.decisao_fechada(l.get("prova", "")):
                    e.append(f"{rn}: {r} exige DEC-nnn fechada na coluna prova")
            else:
                e.append(f"{rn}: resultado '{r or 'vazio'}' não aprova (use COBERTA, FORA ou MUDOU)")
    if not total:
        e.append("não há regras para comparar")
    return e


TRAVAS = [trava_escopo, trava_extracao, trava_regras, trava_refutacao, trava_dados, trava_aprovacao,
          trava_historias, trava_paridade]

# -------------------------------------------------------------- checkpoints
#
# A conversa pode ser resumida ou cortada a qualquer hora. O checkpoint guarda a
# intenção do agente (feito, próximo, dúvidas); o que já existe e o que falta é
# sempre medido de novo nos arquivos, nunca lido da nota.

COM_PROGRAMA = {"analista", "refutador"}
HISTORICO = 20


def dividir_agente(p, texto):
    """'analista/pgma0001' -> ('analista', 'PGMA0001', erro)."""
    agente, _, prog = texto.strip().partition("/")
    agente, prog = agente.lower(), prog.upper()
    if agente not in AGENTES - {"humano"}:
        return agente, prog, f"agente desconhecido: {agente}"
    if agente in COM_PROGRAMA and prog not in p.programas():
        return agente, prog, f"use {agente}/PROGRAMA, com um programa desta rodada"
    if agente not in COM_PROGRAMA and prog:
        return agente, prog, f"{agente} não trabalha por programa"
    return agente, prog, None


def arquivo_checkpoint(p, agente, prog):
    return p.raiz / "checkpoints" / f"{agente}{'-' + prog if prog else ''}.json"


def ler_checkpoint(p, agente, prog):
    try:
        c = json.loads(ler(arquivo_checkpoint(p, agente, prog)) or "{}")
    except json.JSONDecodeError:
        c = {}
    return c if isinstance(c, dict) else {}


def marcas(p, agente, prog):
    """Hash do que o agente lê e do que escreve, para saber o que mudou desde o checkpoint."""
    def h(arquivos):
        arquivos = [a for a in arquivos if a.is_file()]
        return digerir(arquivos, p.raiz) if arquivos else None
    if agente == "maestro":
        return {}
    n = DONOS.index(agente)
    if agente not in COM_PROGRAMA:
        return {"entrega": h(p.entregas(n)), "entrada": h(p.entregas(n - 1)) if n else None}
    pasta = {"analista": "regras", "refutador": "refutacao"}[agente]
    fatos = p.fatos(prog)
    fonte = p.fonte_de(prog) if fatos else None
    return {"entrega": h([p.raiz / pasta / f"{prog}.md"]),
            "entrada": h([p.raiz / "regras" / f"{prog}.md"]) if agente == "refutador" else None,
            "fonte": extrator.sha256(fonte) if fonte else None}


def do_programa(erros, prog):
    alvo = re.compile(rf"(?<![A-Z0-9_$#@]){re.escape(prog)}(?![A-Z0-9_$#@])")
    return [x for x in erros if alvo.search(x.split(": ")[0])]


def problemas(p, n, prog=""):
    erros = TRAVAS[n](p) + nomenclatura(p, p.entregas(n))
    return do_programa(erros, prog) if prog else erros


def medir(p, agente, prog, pendentes):
    """Registra a medida feita pelo script. Não mexe na nota do agente."""
    c = ler_checkpoint(p, agente, prog)
    c["medido"] = {"em": agora(), "problemas": pendentes, "marcas": marcas(p, agente, prog)}
    gravar_json(arquivo_checkpoint(p, agente, prog), c)


def tem_checkpoint_atual(p, agente, prog):
    c, atual = ler_checkpoint(p, agente, prog), marcas(p, agente, prog)
    return any((c.get(k) or {}).get("marcas") == atual for k in ("nota", "medido"))


def cmd_checkpoint(a):
    p = Projeto(a.raiz)
    agente, prog, erro = dividir_agente(p, a.de)
    erros = [erro] if erro else []
    for nome in ("feito", "proximo"):
        if len(compacto(getattr(a, nome))) < 10:
            erros.append(f"--{nome} vazio ou curto: quem retoma só vai ter esta nota")
    for faixa in a.lido:
        m = re.fullmatch(r"([^:]+):(\d+)-(\d+)", faixa.strip())
        fonte = p.arquivo_fonte(m.group(1)) if m else None
        if not fonte:
            erros.append(f"--lido {faixa}: use ARQUIVO:INI-FIM, com um arquivo dos fontes")
        elif not 1 <= int(m.group(2)) <= int(m.group(3)) <= len(extrator.ler_linhas(fonte)):
            erros.append(f"--lido {faixa}: faixa fora do arquivo ({len(extrator.ler_linhas(fonte))} linhas)")
    texto = " ".join([a.feito, *a.duvida])
    existem = {rn for rns in p.regras().values() for rn, _, _ in rns} | set(p.decisoes())
    erros += [f"{i} não existe nos arquivos; grave a entrega antes do checkpoint"
              for i in sorted(set(re.findall(rf"{RN}|{DEC}", texto)) - existem)]
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    c = ler_checkpoint(p, agente, prog)
    if c.get("nota"):
        c["historico"] = [*c.get("historico", []), {k: v for k, v in c["nota"].items() if k != "marcas"}][-HISTORICO:]
    c["nota"] = {"em": agora(), "feito": compacto(a.feito), "proximo": compacto(a.proximo), "lido": a.lido,
                 "duvidas": [compacto(x) for x in a.duvida], "marcas": marcas(p, agente, prog)}
    gravar_json(arquivo_checkpoint(p, agente, prog), c)
    print(f"checkpoint de {a.de} gravado; para continuar daqui: retomar --de {a.de}")
    return 0


def listar(itens, maximo):
    s = [f"- {x}" for x in itens[:maximo]]
    return s + ([f"- … e mais {len(itens) - maximo}"] if len(itens) > maximo else [])


def itens_de(p, nome):
    return [l.strip()[2:] for l in sem_comentarios(ler(p.raiz / nome)).splitlines() if re.match(r"\s*[-*] \S", l)]


def nota_em_texto(c):
    nota = c.get("nota")
    if not nota:
        return ["Nenhuma nota gravada. Use só o que está medido abaixo."]
    s = [f"- Gravada em: {nota['em']}", f"- Feito: {nota['feito']}", f"- Próximo: {nota['proximo']}"]
    lidos = [x for h in [*c.get("historico", []), nota] for x in h.get("lido", [])]
    if lidos:
        s.append(f"- Faixas já lidas: {', '.join(dict.fromkeys(lidos))}")
    return s + [f"- Dúvida: {x}" for x in nota["duvidas"]]


def retomar_agente(p, agente, prog, maximo):
    c, atual = ler_checkpoint(p, agente, prog), marcas(p, agente, prog)
    s = [f"# Retomada: {agente}{'/' + prog if prog else ''}", "", "## Sua última nota", *nota_em_texto(c)]
    antes = (c.get("nota") or {}).get("marcas", {})
    mudou = [nome for k, nome in (("fonte", "o fonte"), ("entrada", "o que você recebe"), ("entrega", "a sua entrega"))
             if c.get("nota") and antes.get(k) != atual.get(k)]
    if mudou:
        s += ["", f"**Atenção:** mudou depois da nota: {', '.join(mudou)}. A nota está velha; vale o que está medido abaixo."]
    n = DONOS.index(agente)
    s += ["", "## O que já está gravado (medido agora)"]
    if agente in COM_PROGRAMA:
        rns = p.regras()[prog]
        s += listar([f"{rn}: {titulo}" for rn, titulo, _ in rns], 60) or ["- nenhuma regra ainda"]
    else:
        s += listar([str(x.relative_to(p.raiz)) for x in p.entregas(n)], 30) or ["- nada ainda"]
    if n and p.situacao(n - 1) != "passou":
        s += ["", f"A etapa {n - 1} ({ETAPAS[n - 1]}) está {p.situacao(n - 1)}: esta etapa não pode fechar ainda."]
    if agente in COM_PROGRAMA and not p.fatos(prog):
        falta = [f"{prog}: sem fatos; rode 'extrair'"]
    elif agente == "refutador" and not p.regras()[prog]:
        falta = [f"{prog}: ainda não há regras para refutar"]
    else:
        falta = problemas(p, n, prog)
    s += ["", f"## O que falta: {len(falta)}", *(listar(falta, maximo) or ["- nada; entregue ao maestro"])]
    correcoes = itens_de(p, "correcoes.md")
    if correcoes:
        s += ["", "## Correções da pessoa", *listar(correcoes, 30)]
    return s


def retomar_maestro(p, maximo):
    n = next((i for i in range(len(ETAPAS)) if p.situacao(i) != "passou"), None)
    s = ["# Retomada: maestro", "", "## Sua última nota", *nota_em_texto(ler_checkpoint(p, "maestro", "")), "",
         "## Onde a rodada está (medido agora)"]
    if n is None:
        s.append("- concluída: as travas 0 a 7 passaram")
    else:
        s.append(f"- etapa {n} ({ETAPAS[n]}), agente {DONOS[n]}: {p.situacao(n)}")
        reprovou = p.estado.get("tentativas", {}).get(str(n), 0)
        if reprovou:
            s.append(f"- {reprovou} reprovações seguidas nesta etapa")
    if n is not None and DONOS[n] in COM_PROGRAMA:
        erros, regras, linhas = problemas(p, n), p.regras(), []
        for prog in p.programas():
            c = ler_checkpoint(p, DONOS[n], prog)
            falta = len(do_programa(erros, prog))
            nota = c.get("nota")
            linhas.append(f"{DONOS[n]}/{prog}: {len(regras[prog])} regras, {falta} problema(s)"
                          + (f"; próximo: {nota['proximo']}" if nota and falta else ""))
        s += ["", "## Agentes desta etapa", *listar(linhas, 60)]
    elif n is not None:
        falta = problemas(p, n)
        s += ["", f"## O que falta: {len(falta)}", *listar(falta, maximo)]
    abertas = [f"{i}: {campo(c, 'Pergunta')}" for i, c in p.decisoes().items() if campo(c, "Estado").lower() != "fechada"]
    for titulo, itens in (("Decisões abertas", abertas), ("Correções da pessoa", itens_de(p, "correcoes.md")),
                          ("Memória", itens_de(p, "memoria.md"))):
        if itens:
            s += ["", f"## {titulo}", *listar(itens, 40)]
    trocas = re.findall(r"^## (MSG-\d+ — .*)$", ler(p.raiz / "mensagens.md"), re.M)
    if trocas:
        s += ["", "## Últimas mensagens", *listar(trocas[-5:], 5)]
    return s


def cmd_retomar(a):
    """Só leitura. Reconstrói o contexto a partir dos arquivos; funciona sem nenhum checkpoint."""
    if a.de.strip().lower() == "auditor":  # não tem nota: a amostra e a governança são medidas na hora
        return cmd_auditar(a)
    p = Projeto(a.raiz)
    agente, prog, erro = dividir_agente(p, a.de)
    if erro:
        print(erro, file=sys.stderr)
        return 2
    s = retomar_maestro(p, a.max) if agente == "maestro" else retomar_agente(p, agente, prog, a.max)
    s += ["", "## Regra", "O que não está aqui, nos arquivos da rodada ou no fonte, você não sabe. Não complete de memória: "
          "abra a linha e confira antes de escrever."]
    print("\n".join(s))
    return 0


# ---------------------------------------------------------------- comandos

MODELOS = {
    "escopo.md": """# Escopo

- **Objetivo:**
- **Autorização:**
- **Processo de negócio:**
- **Fora do escopo:**
- **Insumos ausentes:**
""",
    "decisoes.md": """# Decisões

<!-- Uma por bloco. Só a pessoa fecha.
## DEC-nnn — título
- **Pergunta:**
- **Opções:** A) … B) …
- **Recomendação:**
- **Regras afetadas:** RN-…
- **Estado:** aberta
- **Resposta:**
- **Decidido por:**
-->
""",
    "descartes.md": """# Fatos descartados

Fato crítico que não é regra de negócio, com o motivo.

| Fato | Motivo |
| --- | --- |
""",
    "memoria.md": """# Memória

Fatos confirmados que valem para a próxima sessão. No máximo 40 itens.

""",
    "correcoes.md": """# Correções da pessoa

Regras de trabalho ditas pela pessoa. Valem para todos os agentes e vencem a skill.

""",
    "mensagens.md": "# Mensagens entre agentes\n\nSó acréscimo, pelo comando `mensagem`.\n",
}


MARCAS = [("Spring", r"org\.springframework"), ("Jakarta EE / Java EE", r"\b(?:javax|jakarta)\.(?:ejb|ws\.rs|servlet)"),
          ("JPA / Hibernate", r"\b(?:javax|jakarta)\.persistence|org\.hibernate"), ("MyBatis", r"org\.(?:apache\.ibatis|mybatis)|<mapper\s"),
          ("JDBC direto", r"\bjava\.sql\.|JdbcTemplate"), ("Mensageria", r"KafkaTemplate|KafkaListener|JmsTemplate|JmsListener|RabbitTemplate"),
          ("DB2 (SQL embutido)", r"EXEC\s+SQL"), ("CICS", r"EXEC\s+CICS"), ("IMS / DL/I", r"EXEC\s+DLI|CBLTDLI|\bIO-?PCB"), ("Swing", r"javax\.swing")]


def cmd_reconhecer(a):
    """Lê o repositório e propõe um perfil. Não começa a rodada: quem aprova é a pessoa."""
    base = Path(a.base).resolve()
    alvo = base / a.so if a.so else base
    if not alvo.is_dir():
        print(f"pasta não existe: {alvo}", file=sys.stderr)
        return 2
    saida = Path(a.saida) if Path(a.saida).is_absolute() else base / a.saida
    ignorar = list(extrator.IGNORAR)
    catalogo = extrator.catalogar([alvo], ignorar)
    ling, marcas, itens, pastas_ddl, jcls, dcls = {}, {}, [], {}, {}, {}
    outros = {}
    for c, rel in extrator.percorrer(alvo, ignorar):
        ext = c.suffix.lower()
        if ext in DE_OUTRO and ext != ".xml":
            outros[DE_OUTRO[ext]] = outros.get(DE_OUTRO[ext], 0) + 1
        if ext in (".sql", ".ddl") and re.search(rb"CREATE\s+(?:GLOBAL\s+TEMPORARY\s+)?TABLE", c.read_bytes(), re.I):
            pastas_ddl.setdefault(c.parent, []).append(c)
        elif ext in (".jcl", ".prc", ".proc"):
            jcls.setdefault(c.parent, []).append(c)
        elif ext in (".dcl", ".data", ".dclgen", ".cpy", ".copy") and re.search(rb"DECLARE\s+[\w.]+\s+TABLE", c.read_bytes(), re.I):
            dcls.setdefault(c.parent, []).append(c)
    for prog, (c, rel) in catalogo.items():
        d = extrator.extrair(c, prog, rel)
        nome = d.get("linguagem") or {"mybatis": "MyBatis XML", "mfs": "Tela MFS", "bms": "Tela BMS", "copybook": "COBOL"}.get(d["tipo"], leitor_de(c).NOME_LEITOR.upper() if d["tipo"] == "cobol" else d["tipo"].capitalize())
        x = ling.setdefault(nome, [0, 0, 0])
        x[0], x[1], x[2] = x[0] + 1, x[1] + d["linhas"], x[2] + sum(1 for q in d["problemas"] if not q.get("aviso"))
        texto = "\n".join(extrator.ler_linhas(c))
        for m, rx in MARCAS:
            if re.search(rx, texto):
                marcas[m] = marcas.get(m, 0) + 1
        uteis = [f for f in d["fatos"] if f["tipo"] in PADRAO["fatos_criticos"] and not f.get("tecnico")]
        grava = sum(1 for f in uteis if f.get("verbo") in ("INSERT", "UPDATE", "DELETE", "MERGE", "GRAVAR", "APAGAR", "WRITE", "REWRITE"))
        itens.append({"prog": prog, "rel": rel, "tipo": d["tipo"], "linhas": d["linhas"], "uteis": len(uteis), "grava": grava,
                      "cond": sum(1 for f in uteis if f["tipo"] == "COND"), "rota": sum(1 for f in uteis if f["tipo"] == "ROTA")})
    if not itens:
        print("nenhum fonte reconhecido; confira a pasta e a lista 'ignorar'", file=sys.stderr)
        return 1
    rel_base = lambda x: x.relative_to(base).as_posix()
    telas = ("mfs", "bms")
    com = [i for i in itens if i["uteis"] and i["tipo"] not in (*telas, "sem-leitor")]
    sem = [i for i in itens if i not in com]
    grande = len(com) > 40
    tecnicos = [x for l in LEITORES if any(leitor_de(c) is l for c, _ in catalogo.values()) for x in l.PARAGRAFOS_TECNICOS]
    sem_leitor = sorted(n for n in ling if n in generico.LINGUAGENS.values())
    obs = []
    if sem_leitor:
        obs.append(f"Sem leitor próprio: {', '.join(sem_leitor)}. Entram só por padrão, sem garantia de cobertura.")
    obs += [f"{n} arquivos {x.upper()} não foram lidos aqui: use o harness-{x} para eles." for x, n in outros.items()]
    if grande:
        obs.append(f"{len(com)} programas com regra provável: escolha um processo por vez, em --programas.")
    if not pastas_ddl and not dcls:
        obs.append("Nenhum CREATE TABLE nem DCLGEN encontrado: peça o modelo de dados à pessoa.")
    perfil = {"perfil": extrator.nome_programa(base.name).lower().replace("_", "-"), "titulo": base.name, "situacao": "proposto",
              "fonte": rel_base(alvo) or ".", "ignorar": ignorar, "programas": [] if grande else [i["prog"] for i in com],
              "sem_regra": [] if grande else [f"{i['prog']}: " + ("tela; entra se mostrar algo que nenhum programa explica" if i["tipo"] in telas else
                            "sem leitor próprio" if i["tipo"] == "sem-leitor" else "nenhuma condição, gravação, mensagem ou conta") for i in sem],
              "dclgen": rel_base(min(dcls)) if dcls else None, "jcl": rel_base(min(jcls)) if jcls else None,
              "esquemas": sorted(rel_base(c) for v in pastas_ddl.values() for c in v)[:50],
              "paragrafos_tecnicos": tecnicos, "tabelas_tecnicas": [], "observacoes": obs}
    for nome, d in (("DCLGEN", dcls), ("JCL", jcls)):
        if len(d) > 1:
            obs.append(f"{nome} em {len(d)} pastas ({', '.join(rel_base(x) for x in sorted(d))}); o perfil usa a primeira.")
    gravar_json(saida / "perfil-proposto.json", perfil)
    s = [f"# Reconhecimento de {base.name}", "", "Proposta feita por script. Nada começa antes de a pessoa aprovar o perfil.", "", "## O que há no repositório", "",
         "| linguagem | arquivos | linhas | erros de leitura | leitor |", "| --- | ---: | ---: | ---: | --- |"]
    s += [f"| {n} | {q} | {l} | {e} | {'sem garantia' if n in sem_leitor else 'próprio'} |" for n, (q, l, e) in sorted(ling.items(), key=lambda i: -i[1][1])]
    s += ["", "**Tecnologias:** " + (", ".join(f"{m} ({n})" for m, n in sorted(marcas.items(), key=lambda i: -i[1])) or "nenhuma reconhecida")]
    if obs:
        s += ["", "## Decida antes de começar", "", *[f"- {x}" for x in obs]]
    s += ["", "## Onde está o negócio", "", "| pasta | programas | condições | gravações | entradas |", "| --- | ---: | ---: | ---: | ---: |"]
    pastas = {}
    for i in com:
        x = pastas.setdefault(Path(i["rel"]).parent.as_posix(), [0, 0, 0, 0])
        for k, v in enumerate((1, i["cond"], i["grava"], i["rota"])):
            x[k] += v
    ordem = sorted(pastas.items(), key=lambda i: -(i[1][1] + 5 * i[1][2]))
    s += [f"| `{n}` | {q} | {c} | {g} | {r} |" for n, (q, c, g, r) in ordem[:25]]
    if len(ordem) > 25:
        s.append(f"\nMais {len(ordem) - 25} pastas com menos regras.")
    s += ["", "## Programas com mais decisões", "", "| programa | arquivo | condições | gravações | fatos que exigem destino |", "| --- | --- | ---: | ---: | ---: |"]
    s += [f"| {i['prog']} | `{i['rel']}` | {i['cond']} | {i['grava']} | {i['uteis']} |" for i in sorted(com, key=lambda i: -(i["cond"] + 5 * i["grava"]))[:25]]
    if perfil["sem_regra"]:
        s += ["", "## Ficaram de fora da lista", "", *listar(perfil["sem_regra"], 80)]
    (saida / "reconhecimento.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    print(f"{len(itens)} fontes, {len(com)} com regra provável -> {saida}")
    print("mostre reconhecimento.md à pessoa; com o aceite: iniciar --perfil … --por NOME --citacao \"palavras dela\"")
    return 0


def cmd_iniciar(a):
    raiz = Path(a.raiz)
    if (raiz / "harness.json").exists():
        print(f"{raiz} já existe; use 'status' para retomar", file=sys.stderr)
        return 2
    cfg = dict(PADRAO)
    if a.perfil:
        cfg.update(json.loads(Path(a.perfil).read_text(encoding="utf-8")))
    for nome in ("fonte", "dclgen", "jcl"):
        if getattr(a, nome):
            cfg[nome] = getattr(a, nome)
    if cfg["situacao"] == "proposto":
        if len((a.citacao or "").strip()) < 3 or not a.por or a.por.strip().lower() in AGENTES - {"humano"}:
            print("este perfil é uma proposta: mostre-o à pessoa e repita com --por NOME --citacao \"palavras dela\"", file=sys.stderr)
            return 1
        cfg.update(situacao="aprovado", aprovacao_perfil={"por": a.por, "citacao": a.citacao, "em": agora()})
    base = Path(a.base).resolve()
    fontes = [cfg["fonte"]] if isinstance(cfg["fonte"], str) else cfg["fonte"] or []
    if not fontes or not all((base / x).is_dir() for x in fontes):
        print(f"pasta de fontes não encontrada: {cfg['fonte']}", file=sys.stderr)
        return 2
    # Fonte na raiz do repositório é normal em Java; aí a própria saída fica fora da leitura.
    proibidas = [base / x for x in [*[f for f in fontes if (base / f).resolve() != base], *cfg["somente_leitura"]]]
    if any(x == raiz.resolve() or x in raiz.resolve().parents for x in proibidas):
        print("a raiz de saída fica dentro de uma pasta somente leitura", file=sys.stderr)
        return 2
    if base in raiz.resolve().parents:
        cfg["ignorar"] = [*cfg["ignorar"], raiz.resolve().relative_to(base).as_posix()]
    cfg["base"] = "." if base == Path.cwd() else str(base)
    if a.programas:
        cfg["programas"] = [x.strip() for x in a.programas.split(",") if x.strip()]
    if any(re.search(r"[*?/]", x) for x in cfg["programas"]):
        catalogo = extrator.catalogar([base / x for x in fontes], cfg["ignorar"])
        lista = []
        for x in cfg["programas"]:
            achados = [n for n, (_, rel) in catalogo.items() if fnmatch.fnmatch(rel, x) or fnmatch.fnmatch(n, x.upper())]
            if not achados:
                print(f"nenhum fonte combina com {x}", file=sys.stderr)
                return 2
            lista += achados
        cfg["programas"] = list(dict.fromkeys(lista))
    cfg["programas"] = [x.upper() for x in cfg["programas"]]
    if not cfg["programas"]:
        print("informe --programas ou use um perfil que os liste", file=sys.stderr)
        return 2
    for sub in ("fatos", "regras", "refutacao", "dados", "historias"):
        (raiz / sub).mkdir(parents=True, exist_ok=True)
    (raiz / "harness.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    for nome, texto in MODELOS.items():
        if not (raiz / nome).exists():
            if nome == "escopo.md":
                for k, v in cfg["escopo_padrao"].items():
                    texto = texto.replace(f"- **{k}:**", f"- **{k}:** {v}")
            (raiz / nome).write_text(texto, encoding="utf-8")
    if cfg["requisitos"]:
        (raiz / "conformidade.md").write_text(modelo_conformidade(cfg["requisitos"]), encoding="utf-8")
    for x in cfg["insumos_dados"] + cfg["insumos_escopo"]:
        if not (base / x).exists():
            print(f"insumo ausente: {x}; peça à pessoa")
    governanca.selar(Projeto(raiz), extrator, leitor_de, por=a.por or "início")
    print(f"pronto: {raiz}. Preencha escopo.md e rode 'trava 0'")
    return 0


def modelo_conformidade(requisitos):
    linhas = [f"| {q['id']} | {q['texto']} | PENDENTE | |" for q in requisitos]
    return "\n".join(["# Conformidade com o escopo", "", "| REQ | Exigência | Situação | Prova |",
                      "| --- | --- | --- | --- |", *linhas, ""])


def problemas_do_requisito(p, q, linha):
    """O que impede dar o requisito por atendido. Confere a existência da prova, não o conteúdo."""
    situacao, prova = linha.get("situação", "").upper(), linha.get("prova", "")
    if situacao == "NAO SE APLICA" or situacao == "NÃO SE APLICA":
        return [] if p.decisao_fechada(prova) else ["NÃO SE APLICA exige DEC-nnn fechada na prova"]
    if situacao != "ATENDIDO":
        return [f"situação '{situacao or 'ausente'}'"]
    e = []
    etapa = q.get("etapa", 7)
    if p.situacao(etapa) != "passou":
        e.append(f"a etapa {etapa} ({ETAPAS[etapa]}) está {p.situacao(etapa)}")
    faltam = [x for x in q.get("programas", []) if x not in p.programas()]
    if faltam:
        e.append(f"programas fora desta rodada: {', '.join(faltam)}")
    caminhos = re.findall(r"`([^`]+)`", prova)
    if not caminhos:
        e.append("prova sem caminho de arquivo entre crases")
    for c in caminhos:
        achados = [x for x in (p.raiz / c, p.base / c) if x.exists()]
        if not achados or not (any(achados[0].iterdir()) if achados[0].is_dir() else achados[0].stat().st_size):
            e.append(f"prova não existe ou está vazia: {c}")
    if q.get("historias_aprovadas"):
        for a in p.entregas(6):
            if a.name in ("user_story.md", "technical_spec.md") and not re.search(
                    r"^\W*Status:?\W*Aprovada\b", ler(a), re.M | re.I):
                e.append(f"{a.relative_to(p.raiz)}: Status não é Aprovada")
    return e


def cmd_conformidade(a):
    p = Projeto(a.raiz)
    requisitos = p.cfg.get("requisitos") or []
    if not requisitos:
        print("o perfil não lista 'requisitos'", file=sys.stderr)
        return 2
    arq = p.raiz / "conformidade.md"
    if not arq.exists():
        arq.write_text(modelo_conformidade(requisitos), encoding="utf-8")
    linhas = {l.get("req", ""): l for l in tabela(ler(arq))}
    pendentes = 0
    for q in requisitos:
        e = problemas_do_requisito(p, q, linhas.get(q["id"], {}))
        pendentes += bool(e)
        print(f"{'falta' if e else 'ok   '} {q['id']} {q['texto']}" + "".join(f"\n      - {x}" for x in e))
    termos = nomenclatura(p, [x for x in (arq, p.raiz / "baseline.md") if x.exists()])
    for x in termos:
        print(f"- {x}")
    print(f"{len(requisitos) - pendentes} de {len(requisitos)} requisitos atendidos")
    return 1 if pendentes or termos else 0


def cmd_status(a):
    p = Projeto(a.raiz)
    proxima = None
    for n, nome in enumerate(ETAPAS):
        s = p.situacao(n)
        if s != "passou" and proxima is None:
            proxima = n
        t = p.estado.get("tentativas", {}).get(str(n), 0)
        print(f"{n} {nome:<17} {DONOS[n]:<10} {s}{f' ({t} reprovações seguidas)' if t else ''}")
    abertas = [i for i, c in p.decisoes().items() if campo(c, "Estado").lower() != "fechada"]
    print(f"decisões abertas: {', '.join(abertas) or 'nenhuma'}")
    print("para continuar: retomar (maestro) ou retomar --de AGENTE/PROGRAMA")
    print("concluído" if proxima is None else f"próxima: etapa {proxima} ({ETAPAS[proxima]}), agente {DONOS[proxima]}")
    return 0


def cmd_extrair(a):
    p = Projeto(a.raiz)
    if p.situacao(0) != "passou":
        print("a etapa 0 (Escopo) ainda não passou", file=sys.stderr)
        return 1
    return extrator.executar(p.catalogo, p.programas(), p.raiz / "fatos", p.caminho("dclgen"), p.caminho("jcl"), p.lista("esquemas"))


def cmd_cobertura(a):
    """O que já tem destino e o que falta, por programa. Também mostra o que as travas deixam passar."""
    p = Projeto(a.raiz)
    prog = a.programa.upper() if a.programa else ""
    if prog and prog not in p.programas():
        print(f"{prog} não está nesta rodada", file=sys.stderr)
        return 2
    descartes, regras = ler_descartes(p), p.regras()
    citados = {i for rns in regras.values() for _, _, c in rns for i in fatos_citados(c)}
    s = ["# Cobertura", "", "Gerado por `harness.py cobertura`. Conta fatos do código, não mede se a interpretação está certa.", "",
         "| programa | precisam de destino | em regra | descartados | faltam | técnicos |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    faltas, tecnicos, garantia, total = {}, {}, [], 0
    for x in [prog] if prog else p.programas():
        classe = classificar(p, x)
        crit = [f for f, m in classe if m is None]
        falta = sem_destino(p, x, citados | set(descartes))
        em_regra = {grupo(f) for f in crit if f["id"] in citados}
        fora = {grupo(f) for f in crit if f["id"] in descartes} - em_regra
        n_falta = len({grupo(f) for f in falta})
        total += n_falta
        s.append(f"| {x} | {len({grupo(f) for f in crit})} | {len(em_regra)} | {len(fora)} | {n_falta} | {len(classe) - len(crit)} |")
        for f in falta:
            faltas.setdefault((x, f["paragrafo"]), []).append(f)
        for f, m in classe:
            if m:
                tecnicos[m] = tecnicos.get(m, 0) + 1
        d = p.fatos(x)
        if not d:
            garantia.append(f"{x}: ainda sem extração")
        elif d["tipo"] in ("sem-leitor", "desconhecido"):
            garantia.append(f"{x} (`{d['arquivo']}`): {d['problemas'][0]['motivo']}")
        else:
            garantia += [f"{x}:{q['linha']}: {q['motivo']}" for q in d["problemas"] if q.get("aviso")]
    if faltas:
        s += ["", "## Onde faltam regras", ""]
        for (x, onde), fs in sorted(faltas.items(), key=lambda i: -len(i[1]))[:a.max]:
            s.append(f"- {x}, `{onde}`: {len(fs)} — " + ", ".join(f["id"] for f in fs[:8]) + (" …" if len(fs) > 8 else ""))
    largas = [f"{rn} cita {len(fatos_citados(c))} fatos: confira se não esconde mais de uma decisão"
              for x, rns in regras.items() if not prog or x == prog for rn, _, c in rns if len(fatos_citados(c)) > 12]
    motivos = {}
    for i, m in descartes.items():
        motivos.setdefault(m, []).append(i)
    largas += [f"{len(ids)} fatos descartados com o mesmo motivo: “{m[:80]}”" for m, ids in motivos.items() if len(ids) > 10]
    ind = p.indice
    soltos = [f"{k}: chamado por {', '.join(v)}" for k, v in ind.get("fora_da_rodada", {}).items()]
    for titulo, itens in (("Confira", largas), ("Fora desta rodada, mas com fonte", soltos), ("Onde a leitura não garante tudo", garantia),
                          ("Programas que o reconhecimento deixou de fora", p.cfg["sem_regra"]),
                          ("Separados como técnicos", [f"{m}: {n}" for m, n in sorted(tecnicos.items(), key=lambda i: -i[1])])):
        if itens and not (prog and titulo.startswith(("Fora", "Programas"))):
            s += ["", f"## {titulo}", "", *listar(itens, 60)]
    texto = "\n".join(s) + "\n"
    if not prog:
        (p.raiz / "cobertura.md").write_text(texto, encoding="utf-8")
    print(texto)
    return 1 if total else 0


def cmd_trava(a):
    p, n = Projeto(a.raiz), a.etapa
    if not 0 <= n < len(ETAPAS):
        print("etapa de 0 a 7", file=sys.stderr)
        return 2
    if n and p.situacao(n - 1) != "passou":
        print(f"REPROVADA: a etapa {n - 1} ({ETAPAS[n - 1]}) está {p.situacao(n - 1)}")
        return 1
    desvios = governanca.problemas(p, extrator, leitor_de)
    if desvios:
        print(f"REPROVADA pela governança: {len(desvios)} problema(s). Não conta tentativa.")
        print("\n".join(f"- {x}" for x in desvios))
        return 1
    erros = TRAVAS[n](p) + nomenclatura(p, p.entregas(n))
    tent = p.estado.setdefault("tentativas", {})
    if erros:
        melhor = p.estado.setdefault("melhor", {})
        if len(erros) < melhor.get(str(n), len(erros) + 1):
            avancou = str(n) in melhor
            melhor[str(n)] = len(erros)
            if avancou:
                tent.pop(str(n), None)
        if n != 5:  # esperar a pessoa não é erro de agente
            tent[str(n)] = tent.get(str(n), 0) + 1
        p.estado["etapas"].pop(str(n), None)
        p.salvar()
        print(f"REPROVADA: etapa {n} ({ETAPAS[n]}), {len(erros)} problema(s)")
        for x in erros[:a.max]:
            print(f"- {x}")
        if len(erros) > a.max:
            print(f"- … e mais {len(erros) - a.max}; use --max para ver todos")
        if tent.get(str(n), 0) >= 3:
            print("PARE: 3 reprovações seguidas sem reduzir os problemas. Envie ESCALAR à pessoa.")
        return 1
    tent.pop(str(n), None)
    p.estado.get("melhor", {}).pop(str(n), None)
    p.estado["etapas"][str(n)] = {"passou_em": agora(), "digest": digerir(p.entregas(n), p.raiz)}
    p.salvar()
    print(f"PASSOU: etapa {n} ({ETAPAS[n]})")
    return 0


def cmd_conferir(a):
    """Mostra o que a trava N veria, sem registrar tentativa nem aprovar a etapa."""
    p, n = Projeto(a.raiz), a.etapa
    if not 0 <= n < len(ETAPAS):
        print("etapa de 0 a 7", file=sys.stderr)
        return 2
    if a.ajustar_linhas:
        if n != 2:
            print("--ajustar-linhas só vale para a etapa 2", file=sys.stderr)
            return 2
        feitos = ajustar_linhas(p)
        print("\n".join([*feitos, f"{len(feitos)} âncora(s) com a linha corrigida; releia cada uma no fonte"]))
    prog = a.programa.upper() if a.programa else ""
    if prog and prog not in p.programas():
        print(f"{prog} não está nesta rodada", file=sys.stderr)
        return 2
    erros = problemas(p, n, prog)
    if n not in (0, 5) and (prog or DONOS[n] not in COM_PROGRAMA):
        medir(p, DONOS[n], prog if DONOS[n] in COM_PROGRAMA else "", len(erros))
    for x in erros:
        print(f"- {x}")
    print(f"{len(erros)} problema(s) na etapa {n} ({ETAPAS[n]}). Só conferência: a etapa fecha com 'trava {n}'.")
    return 1 if erros else 0


def cmd_reabrir(a):
    """Zera a contagem de reprovações por ordem da pessoa. Não aprova nada."""
    p, n = Projeto(a.raiz), str(a.etapa)
    if len(a.citacao.strip()) < 3 or a.por.strip().lower() in AGENTES - {"humano"}:
        print("reabrir precisa do nome e das palavras da pessoa", file=sys.stderr)
        return 1
    antes = p.estado.get("tentativas", {}).pop(n, 0)
    p.estado.get("melhor", {}).pop(n, None)
    p.estado.setdefault("reaberturas", []).append(
        {"etapa": a.etapa, "por": a.por, "citacao": a.citacao, "em": agora(), "reprovacoes": antes})
    p.salvar()
    print(f"etapa {n} reaberta por {a.por} depois de {antes} reprovação(ões); as travas continuam as mesmas")
    return 0


def cmd_perfil(a):
    """Atualiza a configuração de uma rodada em andamento. Regras e decisões ficam como estão."""
    p = Projeto(a.raiz)
    desvios = governanca.problemas(p, extrator, leitor_de)
    if desvios:
        print("\n".join(desvios), file=sys.stderr)
        return 1
    novo = {**PADRAO, **json.loads(Path(a.perfil).read_text(encoding="utf-8")), "base": p.cfg["base"]}
    for nome in ("fonte", "dclgen", "jcl"):
        if p.cfg.get(nome) and not all((p.base / x).is_dir() for x in ([novo[nome]] if isinstance(novo.get(nome), str) else novo.get(nome) or ["\0"])):
            novo[nome] = p.cfg[nome]
    novo.update({k: p.cfg[k] for k in ("situacao", "aprovacao_perfil")})
    novo["ignorar"] = list(dict.fromkeys([*novo["ignorar"], *p.cfg["ignorar"]]))
    if a.manter_programas:
        novo["programas"] = p.programas()
    entram = [x for x in novo["programas"] if x not in p.programas()]
    saem = [x for x in p.programas() if x not in novo["programas"]]
    (p.raiz / "harness.json").write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding="utf-8")
    if novo["requisitos"] and not (p.raiz / "conformidade.md").exists():
        (p.raiz / "conformidade.md").write_text(modelo_conformidade(novo["requisitos"]), encoding="utf-8")
    governanca.selar(Projeto(a.raiz), extrator, leitor_de, por="troca de perfil")
    print(f"{len(novo['programas'])} programas; entram: {', '.join(entram) or 'nenhum'}; saem: {', '.join(saem) or 'nenhum'}")
    print("refaça: trava 0, extrair e trava 1. As regras já escritas continuam valendo.")
    return 0


def cmd_mensagem(a):
    p = Projeto(a.raiz)
    de, para = a.de.split("/")[0], a.para.split("/")[0]
    erros = [f"agente desconhecido: {x}" for x in (de, para) if x not in AGENTES]
    if a.ato not in ATOS:
        erros.append(f"ato inválido: use {', '.join(sorted(ATOS))}")
    if a.ato == "ENTREGAR" and not a.anexo:
        erros.append("ENTREGAR exige --anexo")
    if a.ato in ("REFUTAR", "CONFIRMAR", "RESPONDER") and not a.ref:
        erros.append(f"{a.ato} exige --ref (MSG, RN ou DEC)")
    if a.ato in ("BLOQUEAR", "ESCALAR", "PERGUNTAR") and not a.precisa:
        erros.append(f"{a.ato} exige --precisa (o que destrava)")
    if a.ato == "ENTREGAR" and de in AGENTES - {"maestro", "humano", "extrator"}:
        agente, prog, erro = dividir_agente(p, a.de)
        if erro:
            erros.append(erro)
        elif not tem_checkpoint_atual(p, agente, prog):
            erros.append(f"ENTREGAR sem checkpoint do que está gravado: rode 'conferir {DONOS.index(agente)}"
                         f"{' --programa ' + prog if prog else ''}' antes")
    if "maestro" not in (de, para):
        erros.append("agentes falam com o maestro, não entre si")
    erros += [f"anexo não existe: {x}" for x in a.anexo if not (p.raiz / x).exists()]
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    with governanca.tranca(p.raiz):
        n = gravar_mensagem(p, a)
    print(f"MSG-{n:03d}")
    return 0


def gravar_mensagem(p, a):
    arq = p.raiz / "mensagens.md"
    texto = ler(arq) or MODELOS["mensagens.md"]
    n = len(re.findall(r"^## MSG-\d+", texto, re.M)) + 1
    b = [f"\n## MSG-{n:03d} — {compacto(a.assunto)}", f"- **De:** {a.de}", f"- **Para:** {a.para}", f"- **Ato:** {a.ato}",
         f"- **Etapa:** {a.etapa}", f"- **Quando:** {agora()}"]
    for nome, v in (("Ref", a.ref), ("Anexos", ", ".join(f"`{x}`" for x in a.anexo)), ("Precisa", a.precisa)):
        if v:
            b.append(f"- **{nome}:** {compacto(v)}")
    arq.write_text(texto.rstrip("\n") + "\n" + "\n".join(b) + "\n", encoding="utf-8")
    return n


def pessoa_falou(a):
    if len(a.citacao.strip()) < 3 or a.por.strip().lower() in AGENTES - {"humano"} | {"auditor", "hub", "agente", "copilot", "claude"}:
        print(f"{a.cmd} precisa do nome e das palavras da pessoa", file=sys.stderr)
        return False
    return True


def cmd_decisao(a):
    """Abre uma DEC com número próprio: agentes em paralelo não repetem id nem apagam a decisão do outro."""
    p, faltam = Projeto(a.raiz), []
    if len(compacto(a.pergunta)) < 10:
        faltam.append("--pergunta curta: a pessoa precisa responder com A ou B")
    if len(a.opcao) < 2:
        faltam.append("informe ao menos duas --opcao, com a consequência de cada uma")
    if faltam:
        print("\n".join(faltam), file=sys.stderr)
        return 1
    with governanca.tranca(p.raiz):
        texto = ler(p.raiz / "decisoes.md") or MODELOS["decisoes.md"]
        n = max([int(x) for x in re.findall(r"^##\s+DEC-(\d{3})", sem_comentarios(texto), re.M)] or [0]) + 1
        bloco = [f"## DEC-{n:03d} — {compacto(a.titulo)}", f"- **Pergunta:** {compacto(a.pergunta)}", f"- **Opções:** {' '.join(compacto(x) for x in a.opcao)}",
                 f"- **Recomendação:** {compacto(a.recomendacao)}", f"- **Regras afetadas:** {a.regras or ''}", "- **Estado:** aberta", "- **Resposta:**", "- **Decidido por:**",
                 f"- **Aberta por:** {a.de}"]
        governanca.trocar(p.raiz / "decisoes.md", texto.rstrip() + "\n\n" + "\n".join(bloco) + "\n")
    print(f"DEC-{n:03d}")
    return 0


def cmd_decidir(a):
    """Transcreve a resposta da pessoa em uma DEC."""
    p = Projeto(a.raiz)
    if not pessoa_falou(a):
        return 1
    with governanca.tranca(p.raiz):
        texto = ler(p.raiz / "decisoes.md")
        visivel = re.sub(r"<!--.*?-->", lambda c: re.sub(r"[^\n]", " ", c.group()), texto, flags=re.S)  # o modelo comentado também tem DEC-001
        m = re.search(rf"^##\s+{re.escape(a.decisao)}\b.*?(?=^## |\Z)", visivel, re.M | re.S)
        if not m or a.decisao not in p.decisoes():
            print(f"{a.decisao} não existe", file=sys.stderr)
            return 1
        bloco = texto[m.start():m.end()]
        for nome, v in (("Estado", "fechada"), ("Resposta", compacto(a.resposta)), ("Decidido por", f"{compacto(a.por)}, {agora()[:10]}: “{compacto(a.citacao)}”")):
            linha = f"- **{nome}:** {v}"
            bloco, n = re.subn(rf"^- \*\*{nome}(?::\*\*|\*\*:).*$", lambda _: linha, bloco, count=1, flags=re.M)
            bloco = bloco if n else bloco.rstrip() + f"\n{linha}\n\n"
        governanca.trocar(p.raiz / "decisoes.md", texto[:m.start()] + bloco + texto[m.end():])
    print(f"{a.decisao} fechada por {a.por}")
    return 0


def cmd_descartar(a):
    p = Projeto(a.raiz)
    agente, prog, erro = dividir_agente(p, a.de)
    ids = [x for x in re.split(r"[,\s]+", a.fato) if x]
    meus = {f["id"] for f in (p.fatos(prog) or {"fatos": []})["fatos"]} if not erro else set()
    erros = [erro] if erro else [f"{x} não é um fato de {prog}" for x in ids if x not in meus]
    if not a.retirar and len(compacto(a.motivo)) < 10:
        erros.append("--motivo vazio ou curto")
    if not a.retirar:
        erros += [f"{x} já está descartado" for x in ids if x in ler_descartes(p)]
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    with governanca.tranca(p.raiz):
        texto = ler(p.raiz / "descartes.md") or MODELOS["descartes.md"]
        if a.retirar:
            novas = []
            for l in texto.splitlines():
                if l.startswith("|") and any(x in l.split("|")[1] for x in ids):
                    fica = [x for x in re.split(r"[,\s]+", l.split("|")[1].replace("`", "")) if x and x not in ids]
                    if not fica:
                        continue
                    l = "|".join(["", f" {', '.join(fica)} ", *l.split("|")[2:]])
                novas.append(l)
            texto = "\n".join(novas) + "\n"
        else:
            motivo = compacto(a.motivo).replace("|", "\\|")
            texto = texto.rstrip("\n") + f"\n| {', '.join(ids)} | {motivo} |\n"
        governanca.trocar(p.raiz / "descartes.md", texto)
    print(f"{len(ids)} fato(s) {'retirados dos descartes' if a.retirar else 'descartados'}")
    return 0


def cmd_selar(a):
    p = Projeto(a.raiz)
    if not pessoa_falou(a):
        return 1
    if ler_registro_quebrado(p):
        velho = p.raiz / governanca.REGISTRO
        velho.rename(velho.with_name(f"registro-quebrado-{agora().replace(':', '')}.jsonl"))
        (p.raiz / governanca.TOPO).unlink(missing_ok=True)
        print("registro quebrado foi guardado ao lado; começa um novo")
    governanca.selar(p, extrator, leitor_de, por=a.por, citacao=a.citacao)
    print("selado: legado, scripts e etapas atuais aceitos pela pessoa. As travas continuam as mesmas")
    return 0


def ler_registro_quebrado(p):
    return (p.raiz / governanca.REGISTRO).is_file() and bool(governanca.ler_registro(p.raiz)[1])


def cmd_auditar(a):
    """O que o auditor e a pessoa precisam ver para confiar no processo."""
    p = Projeto(a.raiz)
    desvios, (linhas, _) = governanca.problemas(p, extrator, leitor_de), governanca.ler_registro(p.raiz)
    print(f"# Auditoria\n\n## Governança: {len(desvios)} problema(s)")
    print("\n".join(f"- {x}" for x in desvios) or "- registro íntegro, legado e scripts iguais aos do início, etapas aprovadas pela trava")
    escritas = [l for l in linhas if l["acao"] == "escrever"]
    negados = [l for l in linhas if l["acao"] == "negado"]
    print("\n## Ganchos\n" + (f"- {len(escritas)} gravações registradas por agente e {len(negados)} ações negadas" if escritas or negados else
          "- sem registro de ganchos: papéis e contexto limpo são só declarados. Confira se a ferramenta está com os ganchos ligados"))
    print("\n".join(f"- negado a {l['agente']}: {l['detalhe'].get('motivo', '')}" for l in negados[-10:]))
    impuros = [x for x in p.programas() if campo(sem_comentarios(ler(p.raiz / "refutacao" / f"{x}.md")), "Contexto limpo").lower().startswith("n")]
    if impuros:
        print(f"- RESSALVA para a pessoa: revisão sem contexto limpo, declarada pelo refutador: {', '.join(impuros)}")
    pessoas = [l for l in linhas if l["acao"] in governanca.POLITICA["so_a_pessoa"] and l["detalhe"].get("citacao")]
    print("\n## O que a pessoa decidiu\n" + ("\n".join(f"- {l['em'][:10]} {l['acao']}: {l['detalhe'].get('por')} — “{l['detalhe']['citacao']}”" for l in pessoas) or "- nada ainda"))
    marca, rns = governanca.amostra(p, confianca, campo)
    if rns:
        onde = {rn: ", ".join(f"`{x}`" for x in dict.fromkeys(re.findall(r"^- \*\*Fonte(?::\*\*|\*\*:)\s*`([^`]+)`", c, re.M))) or "o fonte citado na regra"
                for v in p.regras().values() for rn, _, c in v}
        falta = governanca.problemas_do_parecer(p, sys.modules[__name__])
        print(f"\n## Amostra para o auditor\n- **Regras sha256:** `{marca}`\n" + "\n".join(f"- {rn}: abra primeiro {onde[rn]}" for rn in rns) + f"\n\n## Parecer: {len(falta)} pendência(s)")
        print("\n".join(f"- {x}" for x in falta))
    return 1 if desvios else 0


def cmd_aprovar(a):
    p = Projeto(a.raiz)
    if p.situacao(4) != "passou":
        print(f"a etapa 4 (Dados) está {p.situacao(4)}; não há o que aprovar ainda", file=sys.stderr)
        return 1
    if len(a.citacao.strip()) < 3 or a.por.strip().lower() in AGENTES - {"humano"}:
        print("a aprovação precisa do nome e das palavras da pessoa", file=sys.stderr)
        return 1
    p.estado["aprovacao"] = {"por": a.por, "citacao": a.citacao, "em": agora(),
                             "digest": digerir([x for n in range(2, 6) for x in p.entregas(n)], p.raiz)}
    p.salvar()
    print("aprovação registrada; rode 'trava 5'")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def novo(nome):
        s = sub.add_parser(nome)
        s.add_argument("--raiz", default=governanca.RAIZ_PADRAO)
        return s
    s = novo("iniciar")
    s.add_argument("--perfil")
    s.add_argument("--base", default=".", help="raiz do repositório; os caminhos do perfil partem dela")
    for x in ("fonte", "dclgen", "jcl"):
        s.add_argument(f"--{x}")
    s.add_argument("--programas", help="padrão: os do perfil. Aceita caminho com curinga: 'venda/**'")
    s.add_argument("--por", help="quem aprovou o perfil proposto")
    s.add_argument("--citacao")
    s = sub.add_parser("reconhecer")
    s.add_argument("--base", default=".")
    s.add_argument("--saida", default=governanca.RAIZ_PADRAO + "-perfil")
    s.add_argument("--so", help="só esta subpasta, para repositório grande")
    s = novo("cobertura")
    s.add_argument("--programa")
    s.add_argument("--max", type=int, default=40)
    novo("status")
    novo("extrair")
    novo("conformidade")
    s = novo("trava")
    s.add_argument("etapa", type=int)
    s.add_argument("--max", type=int, default=200)
    s = novo("conferir")
    s.add_argument("etapa", type=int)
    s.add_argument("--programa", help="mostra só os problemas deste programa")
    s.add_argument("--ajustar-linhas", action="store_true",
                   help="etapa 2: corrige a linha quando o trecho é literal e único no arquivo")
    s = novo("reabrir")
    s.add_argument("etapa", type=int)
    s.add_argument("--por", required=True)
    s.add_argument("--citacao", required=True)
    s = novo("perfil")
    s.add_argument("--perfil", required=True)
    s.add_argument("--manter-programas", action="store_true")
    s = novo("mensagem")
    for x in ("de", "para", "ato", "etapa", "assunto"):
        s.add_argument(f"--{x}", required=True)
    s.add_argument("--ref")
    s.add_argument("--precisa")
    s.add_argument("--anexo", action="append", default=[])
    s = novo("checkpoint")
    s.add_argument("--de", required=True, help="agente ou agente/PROGRAMA")
    s.add_argument("--feito", required=True)
    s.add_argument("--proximo", required=True)
    s.add_argument("--lido", action="append", default=[], help="faixa do fonte já lida, ARQUIVO:INI-FIM")
    s.add_argument("--duvida", action="append", default=[])
    s = novo("retomar")
    s.add_argument("--de", default="maestro", help="agente ou agente/PROGRAMA")
    s.add_argument("--max", type=int, default=25)
    s = novo("aprovar")
    s.add_argument("--por", required=True)
    s.add_argument("--citacao", required=True)
    novo("auditar")
    s = novo("selar")
    s.add_argument("--por", required=True)
    s.add_argument("--citacao", required=True)
    s = novo("decisao")
    for x in ("de", "titulo", "pergunta", "recomendacao"):
        s.add_argument(f"--{x}", required=True)
    s.add_argument("--opcao", action="append", default=[])
    s.add_argument("--regras")
    s = novo("decidir")
    s.add_argument("decisao")
    for x in ("resposta", "por", "citacao"):
        s.add_argument(f"--{x}", required=True)
    s = novo("descartar")
    s.add_argument("--de", required=True)
    s.add_argument("--fato", required=True)
    s.add_argument("--motivo", default="")
    s.add_argument("--retirar", action="store_true")
    s = sub.add_parser("hash")
    s.add_argument("arquivo")
    a = ap.parse_args(argv)
    if a.cmd == "hash":
        print(extrator.sha256(a.arquivo))
        return 0
    codigo = {"iniciar": cmd_iniciar, "status": cmd_status, "extrair": cmd_extrair, "trava": cmd_trava,
              "mensagem": cmd_mensagem, "aprovar": cmd_aprovar, "conformidade": cmd_conformidade,
              "conferir": cmd_conferir, "reconhecer": cmd_reconhecer, "cobertura": cmd_cobertura, "reabrir": cmd_reabrir, "perfil": cmd_perfil,
              "checkpoint": cmd_checkpoint, "retomar": cmd_retomar, "auditar": cmd_auditar, "selar": cmd_selar,
              "decisao": cmd_decisao, "decidir": cmd_decidir, "descartar": cmd_descartar}[a.cmd](a)
    if a.cmd in REGISTRADOS:
        anotar(a, codigo)
    return codigo


REGISTRADOS = {"extrair", "trava", "mensagem", "aprovar", "reabrir", "checkpoint", "decisao", "decidir", "descartar"}


def anotar(a, codigo):
    d = {k: v for k in ("etapa", "ato", "para", "fato", "decisao", "por", "citacao") if (v := getattr(a, k, None))}
    if a.cmd == "trava":
        reg = Projeto(a.raiz).estado["etapas"].get(str(a.etapa)) if codigo == 0 else None
        d.update(etapa=a.etapa, passou=codigo == 0, digest=reg and reg["digest"])
    elif a.cmd == "aprovar" and codigo == 0:
        d["digest"] = Projeto(a.raiz).estado["aprovacao"]["digest"]
    governanca.registrar(a.raiz, getattr(a, "de", None) or "maestro", a.cmd, codigo=codigo, **d)


if __name__ == "__main__":
    sys.exit(main())
