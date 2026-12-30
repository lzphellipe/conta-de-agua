"""Leitores por linguagem.

Para acrescentar uma linguagem, crie um módulo aqui com:
  NOME_LEITOR, EXTENSOES, PARAGRAFOS_TECNICOS
  e_programa(caminho, linhas) -> bool    o arquivo entra na lista de programas?
  extrair(caminho, linhas) -> dict       tipo, program_id, paragrafos, fatos, problemas
  formas(caminho, linhas) -> [[str]]     o texto de cada linha, sem comentário, que vale como prova
e ponha o módulo em LEITORES. O núcleo não muda. Tipos de fato: ver NUCLEO em extrator.py.
"""
import json
from pathlib import Path

from . import cobol, generico, java

TODOS = {"cobol": cobol, "java": java}
_CFG = Path(__file__).resolve().parent.parent.parent / "linguagem.json"
ATIVOS = json.loads(_CFG.read_text(encoding="utf-8"))["leitores"] if _CFG.is_file() else list(TODOS)
# Cada harness lê só a sua linguagem. O arquivo da outra fica para o outro harness.
LEITORES = [TODOS[x] for x in ATIVOS]
DE_OUTRO = {ext: n for n, l in TODOS.items() if n not in ATIVOS for ext in l.EXTENSOES}
PRECISA_ABRIR = {".cpy", ".xml"}  # a extensão não basta para saber se é programa


def leitor_de(caminho):
    ext = caminho.suffix.lower()
    if ext in DE_OUTRO:
        return None
    return next((l for l in LEITORES if ext in l.EXTENSOES), generico if ext in generico.EXTENSOES else None)
