"""Etapa 1 da seleção (protocolo, seção 2): busca de candidatos pela API do GitHub.

Uso: python busca.py AAAA-MM-DD PASTA

A data é o dia da busca. A consulta pega repositórios Python com commit nos três
meses anteriores. O resultado de cada faixa de estrelas fica em PASTA, e a união
de todas as faixas vai para PASTA/etapa1.json.
"""

import datetime
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Faixas pequenas o bastante para cada busca ficar abaixo do limite de 1000 resultados.
FAIXAS = [
    "300..330", "331..365", "366..405", "406..450", "451..500", "501..560",
    "561..630", "631..700", "701..800", "801..930", "931..1100", "1101..1250",
    "1251..1400", "1401..1600", "1601..1800", "1801..2050", "2051..2300",
    "2301..2600", "2601..3000", "3001..3800", "3801..5000",
]  # fmt: skip

CONSULTA = """query($q: String!, $cursor: String) {
  search(query: $q, type: REPOSITORY, first: 20, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on Repository {
      nameWithOwner stargazerCount description
      licenseInfo { spdxId }
      languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
        totalSize edges { size node { name } } }
      pyproject: object(expression: "HEAD:pyproject.toml") { ... on Blob { text } }
      ruff: object(expression: "HEAD:ruff.toml") { ... on Blob { text } }
      dotruff: object(expression: "HEAD:.ruff.toml") { ... on Blob { text } }
    } }
  }
}"""


def tres_meses_antes(dia: datetime.date) -> datetime.date:
    """Mesma data três meses antes, recuando o dia quando o mês é mais curto."""
    mes, ano = dia.month - 3, dia.year
    if mes < 1:
        mes, ano = mes + 12, ano - 1
    for recuo in range(4):
        try:
            return dia.replace(year=ano, month=mes, day=dia.day - recuo)
        except ValueError:
            continue
    raise ValueError(dia)


def pagina(consulta: str, cursor: str | None) -> dict | None:
    """Uma página da busca, com novas tentativas quando a API falha."""
    args = ["gh", "api", "graphql", "-f", f"query={CONSULTA}", "-f", f"q={consulta}"]
    if cursor:
        args += ["-f", f"cursor={cursor}"]
    for tentativa in range(6):
        saida = subprocess.run(args, check=False, capture_output=True, text=True).stdout
        try:
            return json.loads(saida)["data"]["search"]
        except (json.JSONDecodeError, KeyError, TypeError):
            time.sleep(5 * (tentativa + 1))
    return None


def resumir(no: dict) -> dict:
    """Guarda só o que a etapa 2 precisa de cada repositório."""
    arestas = no["languages"]["edges"]
    return {
        "repo": no["nameWithOwner"],
        "stars": no["stargazerCount"],
        "desc": (no.get("description") or "")[:150],
        "license": (no.get("licenseInfo") or {}).get("spdxId"),
        "py_bytes": next((e["size"] for e in arestas if e["node"]["name"] == "Python"), 0),
        "total_bytes": no["languages"]["totalSize"],
        "pyproject": (no.get("pyproject") or {}).get("text") or "",
        "ruff_toml": ((no.get("ruff") or {}).get("text") or "") or ((no.get("dotruff") or {}).get("text") or ""),
    }


def buscar_faixa(pasta: str, estrelas: str, desde: str) -> tuple[str, int]:
    """Percorre todas as páginas de uma faixa de estrelas e grava o resultado."""
    arquivo = os.path.join(pasta, f"faixa_{estrelas}.json")
    if os.path.exists(arquivo):
        with open(arquivo) as f:
            return estrelas, len(json.load(f))
    consulta = f"language:Python stars:{estrelas} pushed:>{desde} archived:false fork:false"
    linhas, cursor = [], None
    for _ in range(50):
        dados = pagina(consulta, cursor)
        if dados is None:
            break
        linhas += [resumir(n) for n in dados["nodes"] if n]
        if not dados["pageInfo"]["hasNextPage"]:
            break
        cursor = dados["pageInfo"]["endCursor"]
        time.sleep(1)
    with open(arquivo, "w") as f:
        json.dump(linhas, f)
    return estrelas, len(linhas)


def main() -> None:
    dia = datetime.date.fromisoformat(sys.argv[1])
    pasta = sys.argv[2]
    os.makedirs(pasta, exist_ok=True)
    desde = tres_meses_antes(dia).isoformat()
    with ThreadPoolExecutor(4) as executor:
        for estrelas, total in executor.map(lambda e: buscar_faixa(pasta, e, desde), FAIXAS):
            print(f"{estrelas}: {total}", flush=True)
    todos = {}
    for estrelas in FAIXAS:
        with open(os.path.join(pasta, f"faixa_{estrelas}.json")) as f:
            todos.update({r["repo"]: r for r in json.load(f)})
    with open(os.path.join(pasta, "etapa1.json"), "w") as f:
        json.dump(list(todos.values()), f)
    print(f"dia da busca: {dia} | commits desde: {desde} | repositórios: {len(todos)}", flush=True)


if __name__ == "__main__":
    main()
