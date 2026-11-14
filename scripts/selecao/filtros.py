"""Etapa 2 da seleção: critérios verificáveis pela API, com o primeiro critério que falhou.

Uso: python filtros.py AAAA-MM-DD PASTA

Lê PASTA/etapa1.json (gerado por busca.py) e grava PASTA/etapa2.json com o motivo
de descarte de cada repositório. Motivo nulo significa que o repositório segue
para a inspeção manual dos critérios 8 e 9.
"""

import datetime
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

NAO_OSI = {None, "NOASSERTION", "OTHER", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0",
           "CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "WTFPL"}  # fmt: skip
BOT = re.compile(r"\[bot\]$|^(dependabot|renovate|pre-commit-ci|github-actions|mergify|allcontributors|weblate)", re.IGNORECASE)
AGENTE = re.compile(r"^(copilot|claude|codex|devin-ai|cursor|jules|gemini|openhands|sweep)", re.IGNORECASE)
TRAILER = re.compile(
    r"co-authored-by:\s*[^\n]*(claude|copilot|codex|cursor|gemini|aider|openai|gpt|devin|jules|windsurf|anthropic)"
    r"|generated with \[?claude",
    re.IGNORECASE,
)
ARQ_AGENTE = re.compile(
    r"(^|/)(AGENTS\.md|CLAUDE\.md|GEMINI\.md|\.cursorrules|copilot-instructions\.md)$|(^|/)\.(claude|cursor)(/|$)"
)
LINT = re.compile(r"ruff\s+check|ruff-check|id:\s*ruff\s*$|\bruff\s+\.(\s|$)", re.MULTILINE)
FMT = re.compile(r"ruff\s+format|ruff-format")
PRECOMMIT_NA_CI = re.compile(r"pre-commit/action|pre-commit run|prek run|pre-commit-ci|pre-commit\.ci")
EXECUTOR_DE_TAREFAS = re.compile(r"\b(tox|nox|poe|make|just|hatch run|invoke|task)\b")
ACAO_RUFF = re.compile(r"ruff-action@[^\n]*((?:\n[ \t]+[^\n]*){0,6})")

ARQUIVOS_DE_CI = """
  precommit: object(expression: "HEAD:.pre-commit-config.yaml") { ... on Blob { text } }
  workflows: object(expression: "HEAD:.github/workflows") { ... on Tree { entries { object { ... on Blob { text } } } } }
  tox: object(expression: "HEAD:tox.ini") { ... on Blob { text } }
  nox: object(expression: "HEAD:noxfile.py") { ... on Blob { text } }
  make: object(expression: "HEAD:Makefile") { ... on Blob { text } }
  just: object(expression: "HEAD:justfile") { ... on Blob { text } }
  pyproject: object(expression: "HEAD:pyproject.toml") { ... on Blob { text } }
"""
HISTORICO = """query($o: String!, $n: String!, $c: String, $desde: GitTimestamp!) {
  repository(owner: $o, name: $n) { defaultBranchRef { target { ... on Commit {
    history(since: $desde, first: 100, after: $c) { pageInfo { hasNextPage endCursor }
      nodes { message author { name email user { login } } } } } } } } }"""


def gh(*args: str) -> dict:
    for tentativa in range(5):
        saida = subprocess.run(["gh", "api", *args], check=False, capture_output=True, text=True).stdout
        try:
            return json.loads(saida)
        except json.JSONDecodeError:
            time.sleep(4 * (tentativa + 1))
    return {}


def regras_selecionadas(config: str) -> list[str]:
    regras = []
    for bloco in re.finditer(r"(?:^|\n)\s*(?:lint\.)?(?:extend-)?select\s*=\s*\[(.*?)\]", config, re.DOTALL):
        regras += re.findall(r'"([A-Z]+[0-9]*)"', bloco.group(1))
    return regras


def filtro_da_busca(r: dict) -> str | None:
    """Critério 1, filtros auxiliares do procedimento e configuração do critério 2."""
    if r["license"] in NAO_OSI:
        return "1: licença ausente ou não aprovada pela OSI"
    if "[project]" not in r["pyproject"] and "[tool.poetry]" not in r["pyproject"]:
        return "procedimento: não é projeto empacotado"
    if not r["total_bytes"] or r["py_bytes"] / r["total_bytes"] < 0.6:
        return "procedimento: Python é menos de 60% do código"
    if not 550_000 <= r["py_bytes"] <= 5_000_000:
        return "procedimento: fora do pré-filtro de tamanho (550 KB a 5 MB de Python)"
    inicio = r["pyproject"].find("[tool.ruff")
    config = r["ruff_toml"] or (r["pyproject"][inicio:] if inicio >= 0 else "")
    if not config:
        return "2: sem configuração versionada do Ruff"
    regras = regras_selecionadas(config)
    if "ALL" not in regras and len(regras) < 10:
        return f"2: só {len(regras)} regras ou famílias selecionadas"
    return None


def texto(dados: dict, chave: str) -> str:
    return (dados.get(chave) or {}).get("text") or ""


def ruff_na_ci(dados: dict) -> tuple[bool, bool]:
    """Diz se a integração contínua cobra `ruff check` e `ruff format`."""
    entradas = (dados.get("workflows") or {}).get("entries") or []
    wf = " ".join(((e.get("object") or {}).get("text") or "") for e in entradas)
    pc = texto(dados, "precommit")
    executores = " ".join(texto(dados, k) for k in ("tox", "nox", "make", "just", "pyproject"))
    via_pc = bool(PRECOMMIT_NA_CI.search(wf) or re.search(r"^ci:", pc, re.MULTILINE))
    via_executor = bool(EXECUTOR_DE_TAREFAS.search(wf))
    lint = bool(LINT.search(wf) or (via_pc and LINT.search(pc)) or (via_executor and LINT.search(executores)))
    fmt = bool(FMT.search(wf) or (via_pc and FMT.search(pc)) or (via_executor and FMT.search(executores)))
    # Ação oficial do Ruff: o comando vem em "args" e, sem "args", o padrão é "check".
    for acao in ACAO_RUFF.finditer(wf):
        args = re.search(r"args:\s*[\"']?\s*(\w+)", acao.group(1))
        comando = args.group(1) if args else "check"
        lint = lint or comando == "check"
        fmt = fmt or comando == "format"
    return lint, fmt


def historico(dono: str, nome: str, desde: str) -> list[dict]:
    commits, cursor = [], None
    for _ in range(20):
        args = ["graphql", "-f", f"query={HISTORICO}", "-f", f"o={dono}", "-f", f"n={nome}", "-f", f"desde={desde}"]
        if cursor:
            args += ["-f", f"c={cursor}"]
        repo = (gh(*args).get("data") or {}).get("repository") or {}
        hist = ((repo.get("defaultBranchRef") or {}).get("target") or {}).get("history")
        if not hist:
            break
        commits += hist["nodes"]
        if not hist["pageInfo"]["hasNextPage"]:
            break
        cursor = hist["pageInfo"]["endCursor"]
    return commits


def autor(commit: dict) -> str:
    a = commit.get("author") or {}
    return (a.get("user") or {}).get("login") or a.get("name") or ""


def atividade(commits: list[dict]) -> dict:
    """Critérios 4 e 6: commits humanos, autores humanos e coautoria ou autoria de IA."""
    agentes = [c for c in commits if AGENTE.search(autor(c))]
    humanos = [c for c in commits if not BOT.search(autor(c)) and not AGENTE.search(autor(c))]
    autores = {autor(c) or (c.get("author") or {}).get("email") for c in humanos}
    ia = sum(1 for c in humanos if TRAILER.search(c.get("message") or "")) + len(agentes)
    base = len(humanos) + len(agentes)
    return {
        "humanos": len(humanos),
        "autores": len(autores),
        "ia": ia,
        "razao_ia": round(ia / base, 3) if base else 0.0,
    }


def analisar(repo: str, desde: str) -> tuple[str, dict]:
    dono, nome = repo.split("/", 1)
    consulta = f'query=query {{ repository(owner: "{dono}", name: "{nome}") {{ {ARQUIVOS_DE_CI} }} }}'
    dados = (gh("graphql", "-f", consulta).get("data") or {}).get("repository") or {}
    lint, fmt = ruff_na_ci(dados)
    if not (lint and fmt):
        falta = " e ".join(etapa for etapa, ok in (("ruff check", lint), ("ruff format", fmt)) if not ok)
        return repo, {"motivo": f"2: {falta} não encontrado na integração contínua"}
    arvore = gh(f"repos/{repo}/git/trees/HEAD?recursive=1").get("tree", [])
    achados = [t["path"] for t in arvore if ARQ_AGENTE.search(t["path"])]
    if achados:
        return repo, {"motivo": f"6: arquivo de instrução para agentes ({achados[0]})"}
    info = atividade(historico(dono, nome, desde))
    if info["humanos"] < 30 or info["autores"] < 3:
        return repo, {"motivo": f"4: {info['humanos']} commits humanos e {info['autores']} autores humanos", **info}
    if info["razao_ia"] > 0.05:
        return repo, {"motivo": f"6: {info['razao_ia']:.1%} dos commits com coautoria ou autoria de IA", **info}
    return repo, {"motivo": None, **info}


def main() -> None:
    dia = datetime.date.fromisoformat(sys.argv[1])
    pasta = sys.argv[2]
    desde = dia.replace(year=dia.year - 1).isoformat() + "T00:00:00Z"
    with open(os.path.join(pasta, "etapa1.json")) as f:
        linhas = json.load(f)
    resultado, seguem = {}, []
    for r in linhas:
        motivo = filtro_da_busca(r)
        campos = ("stars", "desc", "license", "py_bytes")
        resultado[r["repo"]] = {"motivo": motivo, **{c: r[c] for c in campos}}
        if motivo is None:
            seguem.append(r["repo"])
    print(f"passam nos filtros da busca: {len(seguem)}", flush=True)
    with ThreadPoolExecutor(4) as executor:
        for repo, info in executor.map(lambda r: analisar(r, desde), seguem):
            resultado[repo].update(info)
    with open(os.path.join(pasta, "etapa2.json"), "w") as f:
        json.dump(resultado, f, indent=1, ensure_ascii=False)
    restantes = sum(1 for v in resultado.values() if v["motivo"] is None)
    print(f"commits desde: {desde} | seguem para a inspeção manual: {restantes}", flush=True)


if __name__ == "__main__":
    main()
