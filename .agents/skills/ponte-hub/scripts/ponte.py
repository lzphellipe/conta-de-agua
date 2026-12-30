#!/usr/bin/env python3
"""Ponte entre os harnesses COBOL e Java e o hub Foursys.

Rode na raiz do projeto analisado. Só biblioteca padrão; nada sai do computador por este script.

  ponte.py verificar --harness cobol --servico ../servico-novo     mostra o que falta para ligar
  ponte.py instalar  --harness cobol --servico ../servico-novo     copia as instruções para o serviço
  ponte.py enviar    --harness cobol --servico ../servico-novo --destino java --por NOME --citacao "palavras da pessoa"
  ponte.py receber   --harness cobol --servico ../servico-novo     traz planos, tarefas e testes de volta

  --harness cobol|java             de qual rodada saem as histórias
  --destino java|cobol|angular|node  linguagem em que o hub vai construir (padrão: java)
  enviar --historia 04             só uma história (pode repetir)
  enviar --ensaio [--origem PASTA] história ainda não aprovada, marcada como ensaio
  enviar --substituir              troca no serviço uma história que foi alterada lá
  receber --relatorios 'PADRAO'    onde estão os relatórios de teste em XML do JUnit, se não for Maven nem Gradle

Código de saída: 0 certo, 1 falta algo, 2 uso incorreto.
"""
import argparse
import hashlib
import importlib
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
HARNESSES = ("cobol", "java")
LIMITE = 200  # CONTEXT_FILE_MAX_LINES do hub 1.2.9: o resto do arquivo é cortado no Plan e no Tasks
ARQUIVOS = ("user_story.md", "technical_spec.md")
DO_HUB = ("implementation_plan.md", "task_list.md", "relatorio_implementacao.md", "qa")
# O hub escolhe a esteira pela linha TECNOLOGIA da história (stack-registry do hub 1.2.9).
DESTINOS = {"java": "Java + Spring Boot", "cobol": "COBOL", "angular": "Angular 18+", "node": "Node.js / NestJS"}
DIRETRIZES = "foundation_guidelines/architecture"
NA_CONSTITUICAO = ("constitution.md", "diretrizes-arquitetura-hexagonal.md")
REGRAS = """# Constituição do serviço

> Gerada pela ponte com as diretrizes do projeto analisado. Não rode a fase Constitution do hub: ela troca este arquivo.

## Regras da integração
- Onde um playbook do hub divergir deste documento ou da história aprovada, valem este documento e a história.
- `user_story.md` e `technical_spec.md` já foram aprovados e não podem ser editados. Cite no plano e nas tarefas as `RN` e `DEC` atendidas.
- O que a história não define não se inventa: marque `[SUPOSIÇÃO S1]` no plano e siga só no que não depende disso.
- Cada critério tem um id em `criterios.md`, na pasta da história. O nome do teste começa por ele: `us04_c01_...`.
- Sem senha em arquivo, sem criar ou migrar tabela e sem chamar o mainframe real nos testes.
"""


def agora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ler(a):
    return a.read_text(encoding="utf-8-sig") if a.is_file() else ""


def gravar(a, texto):
    a.parent.mkdir(parents=True, exist_ok=True)
    a.write_bytes(texto.encode("utf-8"))


def resumo(texto):
    """Hash que ignora a troca de fim de linha feita por editor ou Git no Windows."""
    return hashlib.sha256(texto.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def linhas_no_hub(texto):
    return len(texto.split("\n"))


def fora_de_bloco(linhas):
    """Para cada linha, True se ela não está dentro de um bloco de código."""
    saida, dentro = [], False
    for l in linhas:
        cerca = l.lstrip().startswith(("```", "~~~"))
        saida.append(not dentro and not cerca)
        dentro ^= cerca
    return saida


def compactar(texto, limite=LIMITE):
    """Se passar do limite, tira só linhas em branco que não mudam o Markdown."""
    linhas = texto.rstrip().split("\n")
    if len(linhas) <= limite:
        return "\n".join(linhas)
    livre, saida = fora_de_bloco(linhas), []
    for i, l in enumerate(linhas):
        if not l.strip() and livre[i]:
            vizinhas = [linhas[j] for j in (i - 1, i + 1) if 0 <= j < len(linhas) and livre[j]]
            if any(re.match(r"#{1,6}\s", v) for v in vizinhas) or (saida and not saida[-1].strip()):
                continue
        saida.append(l)
    return "\n".join(saida)


# ------------------------------------------------------------- os três lados

def achar_skill(piloto, qual, pedida=None):
    if pedida:
        return Path(pedida).resolve()
    for base in (piloto, Path.home()):
        for pasta in (".agents", ".claude", ".github", ".copilot"):
            s = base / pasta / "skills" / f"harness-{qual}"
            if (s / "scripts" / "harness.py").is_file():
                return s
    return None


def abrir_rodada(skill, raiz):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(skill / "scripts"))
    harness = importlib.import_module("harness")
    return harness, harness.Projeto(raiz)


def historias_de(pasta):
    if not pasta.is_dir():
        return []
    return sorted(p for p in pasta.iterdir() if p.is_dir() and re.match(r"\d{2}-", p.name) and (p / ARQUIVOS[0]).is_file())


def criterios(us):
    """Títulos dos cenários, na ordem: Gherkin ou '### nome' em 'Critérios de aceite'."""
    achados = re.findall(r"^\s*(?:Cenário|Esquema do Cenário):\s*(.+)$", us, re.M)
    if not achados:
        secao = re.search(r"^##\s+[^\n]*Critérios de aceite[^\n]*\n(.*?)(?=^##\s|\Z)", us, re.M | re.S | re.I)
        achados = re.findall(r"^###\s+(.+)$", secao.group(1), re.M) if secao else []
    return [x.strip() for x in achados]


def id_criterio(num, i):
    return f"us{num}_c{i:02d}"


def problemas_do_servico(piloto, servico):
    if not servico.is_dir():
        return [f"a pasta do serviço não existe: {servico}"]
    if servico == piloto or piloto in servico.parents or servico in piloto.parents:
        return ["o serviço precisa ficar em uma pasta separada do piloto: o hub lê e altera a pasta em que é aberto"]
    return []


def problemas_do_texto(nome, texto):
    e = []
    if re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", texto):
        e.append(f"{nome}: tem um CPF ou CNPJ escrito; troque por um exemplo mascarado")
    if re.search(r"\bEXEC\s+SQL\b|\bPROCEDURE\s+DIVISION\b", texto):
        e.append(f"{nome}: tem trecho de COBOL; a história deve citar a RN, não o fonte")
    return e


# ------------------------------------------------------------------- enviar

def com_cabecalho(us, ensaio, destino="java"):
    """Declara a stack e avisa o hub de que a história já foi refinada."""
    aviso = ("> **ENSAIO:** história não aprovada, só para testar a ligação. Não use este código em produção." if ensaio else
             "> **História refinada** e aprovada na engenharia reversa. Não rode o Specify: ele reescreve este arquivo.")
    linhas = us.replace("\r\n", "\n").rstrip().split("\n")
    topo = [linhas.pop(0)] if linhas[0].startswith("# ") else []
    if not re.search(r"\*\*tecnologia:\*\*", us, re.I):
        topo.append(f"**TECNOLOGIA:** {DESTINOS[destino]}")
    topo.append(aviso)
    if linhas and linhas[0].strip():
        topo.append("")
    return "\n".join(topo + linhas)


def montar_constituicao(piloto):
    """(constituição, {arquivo: texto}) com as diretrizes do piloto, ou (None, {})."""
    pasta = piloto / DIRETRIZES
    partes = [ler(pasta / n).replace("\r\n", "\n").strip() for n in NA_CONSTITUICAO]
    if not all(partes):
        return None, {}
    extras = {a.name: ler(a) for a in sorted(pasta.glob("diretrizes-*.md")) if a.name not in NA_CONSTITUICAO}
    cabeca = REGRAS
    if extras:
        cabeca += "- Antes de escrever código, leia também: " + ", ".join(f"`doc_projeto/{n}`" for n in extras) + ".\n"
    corpo = [re.sub(r"^(#{1,5} )", r"#\1", p, flags=re.M) for p in partes]
    return compactar(cabeca + "\n" + "\n\n".join(corpo)), extras


def arquivar_saidas(pasta):
    """Plano e tarefas feitos sobre a versão anterior da história não valem mais."""
    antigos = [pasta / n for n in DO_HUB if (pasta / n).exists()]
    if not antigos:
        return None
    n = 1 + sum(1 for x in pasta.glob("anterior-*"))
    destino = pasta / f"anterior-{n:02d}"
    destino.mkdir()
    for a in antigos:
        shutil.move(str(a), str(destino / a.name))
    return destino.name


def liberacao(a, piloto):
    """(pasta das histórias, problemas) conforme as travas da skill."""
    raiz = Path(a.raiz)
    if a.origem and not a.ensaio:
        return None, ["--origem só vale com --ensaio: história de fora da rodada não passou pelas travas"]
    if a.origem:
        return Path(a.origem), []
    if a.ensaio:
        return raiz / "historias", []
    skill = achar_skill(piloto, a.harness, a.skill)
    if not skill:
        return None, [f"harness-{a.harness} não encontrado; rode instalar.py"]
    harness, p = abrir_rodada(skill, raiz)
    from leitores import leitor_de
    desvios = harness.governanca.problemas(p, harness.extrator, leitor_de)
    if desvios:
        return None, [f"governança: {x}" for x in desvios]
    abertas = [f"{n} ({nome})" for n, nome in enumerate(harness.ETAPAS) if p.situacao(n) != "passou"]
    e = [f"a rodada ainda não fechou; faltam as etapas {', '.join(abertas)}"] if abertas else []
    for h in historias_de(raiz / "historias"):
        for nome in ARQUIVOS:
            if not re.search(r"^\W*Status:?\W*Aprovada\b", ler(h / nome), re.M | re.I):
                e.append(f"{h.name}/{nome}: Status não é Aprovada")
    return raiz / "historias", e


def cmd_enviar(a):
    piloto, servico = Path.cwd(), Path(a.servico).resolve()
    if len(a.citacao.strip()) < 3 or a.por.strip().lower() in {"maestro", "agente", "copilot", "claude", "hub", "ponte"}:
        print("enviar precisa do nome e das palavras da pessoa que autorizou", file=sys.stderr)
        return 2
    pasta, erros = liberacao(a, piloto)
    erros += problemas_do_servico(piloto, servico)
    hs = historias_de(pasta) if pasta else []
    if pasta and not hs:
        erros.append(f"nenhuma história NN-nome em {pasta}")
    pedidas = {x.zfill(2) for x in a.historia}
    erros += [f"história {x} não existe em {pasta}" for x in sorted(pedidas - {h.name[:2] for h in hs}) if hs]
    hs = [h for h in hs if not pedidas or h.name[:2] in pedidas]
    diario = Path(a.raiz) / "construcao" / "ponte.json"
    reg = json.loads(ler(diario) or '{"historias": {}, "projeto": {}, "envios": []}')
    doc, plano, avisos = servico / "doc_projeto", {}, []
    for h in hs:
        us = com_cabecalho(ler(h / ARQUIVOS[0]), a.ensaio, a.destino)
        textos = {ARQUIVOS[0]: compactar(us), ARQUIVOS[1]: compactar(ler(h / ARQUIVOS[1]).replace("\r\n", "\n"))}
        cs = criterios(us)
        if not cs:
            erros.append(f"{h.name}: nenhum critério de aceite encontrado")
        for nome, t in textos.items():
            if not t.strip():
                erros.append(f"{h.name}/{nome} não existe ou está vazio")
                continue
            erros += problemas_do_texto(f"{h.name}/{nome}", t)
            sobra = linhas_no_hub(t) - LIMITE
            if sobra > 0:
                (avisos if a.ensaio else erros).append(
                    f"{h.name}/{nome}: {LIMITE + sobra} linhas; o hub corta as {sobra} últimas. Divida a história")
        num = h.name[:2]
        vizinhas = [x.name for x in doc.glob(f"{num}-*") if x.is_dir() and x.name != h.name] if doc.is_dir() else []
        if vizinhas:
            erros.append(f"{h.name}: o serviço já tem {vizinhas[0]} com o número {num}; os testes das duas se misturariam. Renumere")
        textos["criterios.md"] = "\n".join([f"# Critérios de {h.name}", "", "| Id | Critério |", "| --- | --- |",
                                            *(f"| {id_criterio(num, i)} | {c} |" for i, c in enumerate(cs, 1)), ""])
        plano[h.name] = textos
        for nome, t in textos.items():
            atual, antes = doc / h.name / nome, reg["historias"].get(h.name, {}).get("arquivos", {}).get(nome)
            if atual.is_file() and resumo(ler(atual)) not in (antes, resumo(t)) and not a.substituir:
                erros.append(f"{h.name}/{nome}: foi alterado no serviço; compare e use --substituir para trocar")
    const, extras = montar_constituicao(piloto)
    projeto = {**({"constitution.md": const} if const else {}), **extras}
    if const is None:
        avisos.append(f"{DIRETRIZES} não encontrada: rode a fase Constitution no hub e copie para ela as regras do SKILL.md da ponte")
    elif linhas_no_hub(const) > LIMITE:
        erros.append(f"constitution.md: {linhas_no_hub(const)} linhas, limite {LIMITE}; encurte as diretrizes")
    for nome in list(projeto):
        atual = doc / nome
        if atual.is_file() and resumo(ler(atual)) not in (reg["projeto"].get(nome), resumo(projeto[nome])) and not a.substituir:
            avisos.append(f"{nome}: já existe outro no serviço e foi mantido; use --substituir para pôr o do piloto")
            del projeto[nome]
    for x in avisos:
        print(f"aviso: {x}")
    if erros:
        print(f"NÃO ENVIADO: {len(erros)} problema(s); nada foi copiado")
        for x in erros:
            print(f"- {x}")
        return 1
    ordem = agora()
    for nome, t in projeto.items():
        gravar(doc / nome, t)
        reg["projeto"][nome] = resumo(t)
    for h, textos in plano.items():
        antes = reg["historias"].get(h, {})
        novos = {n: resumo(t) for n, t in textos.items()}
        mudou = any(resumo(ler(doc / h / n)) != x for n, x in novos.items())
        velho = arquivar_saidas(doc / h) if (doc / h).is_dir() and mudou else None
        for n, t in textos.items():
            gravar(doc / h / n, t)
        reg["historias"][h] = {"arquivos": novos, "ensaio": a.ensaio, "origem": resumo("".join(ler(pasta / h / n) for n in ARQUIVOS)),
                               "pasta": str(pasta), "enviado_em": ordem if mudou or not antes else antes["enviado_em"]}
        print(f"enviada: {h}{' (ENSAIO)' if a.ensaio else ''}" + (f"; plano e tarefas antigos foram para {velho}/" if velho else ""))
    ignorados = servico / ".gitignore"
    if "doc_projeto/" not in ler(ignorados).split():  # o hub faz o mesmo ao abrir
        gravar(ignorados, (ler(ignorados).rstrip() + "\ndoc_projeto/\n").lstrip())
    reg["envios"].append({"em": ordem, "harness": a.harness, "destino": a.destino, "por": a.por, "citacao": a.citacao, "servico": str(servico),
                          "historias": sorted(plano), "ensaio": a.ensaio})
    gravar(diario, json.dumps(reg, ensure_ascii=False, indent=1))
    anotar(a, "enviar", historias=sorted(plano), ensaio=a.ensaio, por=a.por, citacao=a.citacao, destino=a.destino)
    print(f"no hub, abra {servico}, selecione {min(plano)} e rode Plan, Tasks e Implement")
    return 0


# ------------------------------------------------------------------ receber

def resultados_de_teste(servico, padroes=()):
    """({id do critério: [(teste, passou)]}, motivo para não confiar ou '')."""
    relatorios = [x for p in ("**/target/surefire-reports/TEST-*.xml", "**/target/failsafe-reports/TEST-*.xml",
                              "**/build/test-results/**/TEST-*.xml", *padroes) for x in servico.glob(p)]
    achados = {}
    for r in relatorios:
        for caso in ET.parse(r).getroot().iter("testcase"):
            m = re.match(r"us[_-]?(\d{2})[_-]?c(\d{2})(?!\d)", caso.get("name", ""), re.I)
            if m:
                ok = not any(caso.find(x) is not None for x in ("failure", "error", "skipped"))
                achados.setdefault(f"us{m[1]}_c{m[2]}", []).append((f"{caso.get('classname', '').split('.')[-1]}.{caso.get('name')}", ok))
    if not relatorios:
        return {}, "nenhum teste foi executado no serviço"
    fontes = [x.stat().st_mtime for x in servico.rglob("*") if x.suffix.lower() in (".java", ".cbl", ".cob", ".cpy", ".ts") and not {"node_modules", "target", "build"} & set(x.parts)]
    if fontes and max(fontes) > max(r.stat().st_mtime for r in relatorios):
        return achados, "o código mudou depois do último teste; rode os testes de novo"
    return achados, ""


def fase(pasta):
    for nome, texto in (("task_list.md", "Implement"), ("implementation_plan.md", "Tasks")):
        if (pasta / nome).is_file():
            return texto
    return "Plan"


def cmd_receber(a):
    piloto, servico = Path.cwd(), Path(a.servico).resolve()
    saida = Path(a.raiz) / "construcao"
    reg = json.loads(ler(saida / "ponte.json") or "{}")
    if not reg.get("historias") or problemas_do_servico(piloto, servico):
        print("\n".join(problemas_do_servico(piloto, servico) or ["nada foi enviado ainda; rode 'enviar'"]), file=sys.stderr)
        return 2
    testes, duvida = resultados_de_teste(servico, a.relatorios)
    if duvida:
        print(f"aviso: {duvida}")
    prontas, perguntas = 0, []
    for h, r in sorted(reg["historias"].items()):
        num, pasta, falta = h[:2], servico / "doc_projeto" / h, []
        if r["ensaio"]:
            falta.append("é um ensaio: a história não foi aprovada")
        falta += [f"`{n}` foi alterado ou apagado no serviço" for n, x in r["arquivos"].items() if resumo(ler(pasta / n)) != x]
        if resumo("".join(ler(Path(r["pasta"]) / h / n) for n in ARQUIVOS)) != r["origem"]:
            falta.append("a história mudou no piloto depois do envio; envie de novo")
        tarefas = re.findall(r"^\s*- \[([ xX])\]", ler(pasta / "task_list.md"), re.M)
        feitas = sum(x != " " for x in tarefas)
        if not tarefas:
            falta.append(f"sem lista de tarefas; próxima fase no hub: {fase(pasta)}")
        elif feitas < len(tarefas):
            falta.append(f"{len(tarefas) - feitas} de {len(tarefas)} tarefas abertas")
        for nome in ("implementation_plan.md", "task_list.md", "relatorio_implementacao.md"):
            for i, l in enumerate(ler(pasta / nome).splitlines(), 1):
                if re.search(r"\[SUPOSI[ÇC][ÃA]O", l, re.I):
                    perguntas.append((h, f"{nome}:{i}", l.strip(" -|>*")[:300].replace("|", "\\|")))
        n_perg = sum(1 for p in perguntas if p[0] == h)
        if n_perg:
            falta.append(f"{n_perg} suposição(ões) do hub sem decisão, em `perguntas-do-hub.md`")
        linhas, cobertos = [], 0
        cs = criterios(ler(pasta / ARQUIVOS[0]))
        for i, c in enumerate(cs, 1):
            casos = testes.get(id_criterio(num, i), [])
            sit = "SEM TESTE" if not casos else "FALHOU" if not all(ok for _, ok in casos) else "DESATUALIZADO" if duvida else "PASSOU"
            cobertos += sit == "PASSOU"
            linhas.append(f"| {id_criterio(num, i)} | {c} | {', '.join(f'`{t}`' for t, _ in casos)} | {sit} |")
        if not cs or cobertos < len(cs):
            falta.append(f"{cobertos} de {len(cs)} critérios com teste que passa")
        rns = sorted(set(re.findall(r"\b(?:RN-[A-Z0-9$#@]+-\d{3}|DEC-\d{3})\b", ler(pasta / ARQUIVOS[0]) + ler(pasta / ARQUIVOS[1]))))
        prontas += not falta
        gravar(saida / f"US-{num}.md", "\n".join([
            f"# Construção de {h}", "", f"- **Situação:** {'PRONTA' if not falta else 'EM CONSTRUÇÃO'}",
            f"- **Conferida em:** {agora()}", f"- **Tarefas do hub:** {feitas} de {len(tarefas)}",
            f"- **Regras e decisões:** {', '.join(rns) or 'nenhuma citada'}", "", "| Id | Critério | Teste | Situação |",
            "| --- | --- | --- | --- |", *linhas, "", "## O que falta", "", *(f"- {x}" for x in falta or ["nada"]), ""]))
        print(f"{'pronta' if not falta else 'aberta'} {h}" + "".join(f"\n  - {x}" for x in falta))
    if perguntas:
        gravar(saida / "perguntas-do-hub.md", "\n".join([
            "# Perguntas do hub", "", "O maestro abre cada uma com `decisao`, leva à pessoa e envia a história de novo.", "",
            "| História | Onde | Suposição |", "| --- | --- | --- |", *(f"| {h} | {o} | {t} |" for h, o, t in perguntas), ""]))
    else:
        (saida / "perguntas-do-hub.md").unlink(missing_ok=True)
    anotar(a, "receber", prontas=prontas, historias=sorted(reg["historias"]))
    print(f"{prontas} de {len(reg['historias'])} histórias prontas; detalhes em {saida}")
    return 0 if prontas == len(reg["historias"]) else 1


# ------------------------------------------------------- verificar, instalar

def cmd_verificar(a):
    piloto, servico, faltas = Path.cwd(), Path(a.servico).resolve(), 0

    def diz(ok, texto, dica=""):
        nonlocal faltas
        faltas += ok is False
        print({True: "ok    ", False: "FALTA ", None: "aviso "}[ok] + texto + (f": {dica}" if dica and not ok else ""))
    print("Projeto analisado")
    diz((piloto / DIRETRIZES / NA_CONSTITUICAO[0]).is_file() or None, "diretrizes técnicas", f"{DIRETRIZES} não encontrada; rode a Constitution do hub no serviço")
    diz(None if (piloto / "doc_projeto").exists() else True, "hub fora do projeto analisado",
        "há doc_projeto/ aqui; abra o hub só no serviço")
    print(f"Harness {a.harness}")
    skill = achar_skill(piloto, a.harness, a.skill)
    diz(bool(skill), f"harness-{a.harness} instalado", "rode instalar.py")
    if skill and ".github" in skill.parts:
        diz(False, "harness em lugar seguro", "mova de .github/skills para .agents/skills; o hub apaga .github/skills")
    if skill and (Path(a.raiz) / "harness.json").is_file():
        harness, p = abrir_rodada(skill, Path(a.raiz))
        aberta = next((n for n in range(len(harness.ETAPAS)) if p.situacao(n) != "passou"), None)
        diz(aberta is None, "rodada concluída", f"parada na etapa {aberta} ({harness.ETAPAS[aberta]})" if aberta is not None else "")
    else:
        diz(False, "rodada iniciada", f"não há {a.raiz}/harness.json")
    print("Hub e serviço")
    es = problemas_do_servico(piloto, servico)
    diz(not es, "repositório do serviço separado", "; ".join(es))
    if not es:
        diz(any((servico / x).is_file() for x in ("pom.xml", "build.gradle", "build.gradle.kts")) or a.destino != "java" or None, "projeto Maven ou Gradle",
            "sem pom.xml; a história 00 precisa criá-lo antes das outras")
        diz((servico / ".github/instructions/ponte-reverso.instructions.md").is_file(), "instruções da ponte no serviço", "rode 'instalar'")
    ext = [x for d in (".vscode", ".vscode-insiders", ".vscode-server") for x in (Path.home() / d / "extensions").glob("*foursys-sdd-engine*")]
    diz(bool(ext) or None, "extensão do hub no VS Code", "não encontrada neste usuário; instale o .vsix do repositório do hub")
    print("pronto para enviar" if not faltas else f"{faltas} item(ns) em falta")
    return 1 if faltas else 0


def cmd_instalar(a):
    piloto, servico = Path.cwd(), Path(a.servico).resolve()
    erros = problemas_do_servico(piloto, servico)
    copias = [(AQUI / "modelos" / "ponte-reverso.instructions.md", servico / ".github/instructions/ponte-reverso.instructions.md")]
    erros += [f"{d} já existe com outro conteúdo; compare e apague antes" for o, d in copias if d.is_file() and resumo(ler(d)) != resumo(ler(o))]
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    for o, d in copias:
        gravar(d, ler(o))
        print(f"instalado: {d}")
    return 0


def anotar(a, acao, **detalhe):
    """Deixa a ida e a volta no registro de auditoria da rodada."""
    skill = achar_skill(Path.cwd(), a.harness, a.skill)
    if skill and (Path(a.raiz) / "harness.json").is_file():
        abrir_rodada(skill, Path(a.raiz))[0].governanca.registrar(a.raiz, "hub", acao, **detalhe)


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("verificar", "instalar", "enviar", "receber"):
        s = sub.add_parser(nome)
        s.add_argument("--harness", required=True, choices=HARNESSES)
        s.add_argument("--servico", required=True, help="pasta do repositório em que o hub é aberto")
        s.add_argument("--destino", default="java", choices=sorted(DESTINOS), help="linguagem em que o hub constrói")
        s.add_argument("--raiz", help="padrão: docs/reverso-<harness>")
        s.add_argument("--skill", help="pasta do harness, se não estiver instalado no projeto")
        if nome == "receber":
            s.add_argument("--relatorios", action="append", default=[])
        if nome == "enviar":
            s.add_argument("--por", required=True)
            s.add_argument("--citacao", required=True)
            s.add_argument("--historia", action="append", default=[])
            s.add_argument("--ensaio", action="store_true")
            s.add_argument("--origem")
            s.add_argument("--substituir", action="store_true")
    a = ap.parse_args(argv)
    a.raiz = a.raiz or f"docs/reverso-{a.harness}"
    return {"verificar": cmd_verificar, "instalar": cmd_instalar, "enviar": cmd_enviar, "receber": cmd_receber}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
