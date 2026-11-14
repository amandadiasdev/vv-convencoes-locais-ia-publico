"""Estimativa do critério 5 pela API, parecida com o cloc: ignora linhas vazias, comentários e docstrings.

Uso: python tamanho.py DONO/REPO [DONO/REPO ...]

Serve só como pré-filtro da inspeção manual. A medida oficial é o cloc na
revisão de leitura.
"""

import io
import json
import re
import subprocess
import sys
import tokenize
from concurrent.futures import ThreadPoolExecutor

TESTE = re.compile(r"(^|/)(tests?|testing)(/|$)|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$", re.IGNORECASE)
FORA = re.compile(
    r"(^|/)(docs?|examples?|benchmarks?|scripts?|tools|\.github|migrations|vendor|_vendor|third_party)(/|$)"
    r"|^(noxfile|setup)\.py$",
    re.IGNORECASE,
)
ESTRUTURA = (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)
IGNORADOS = (tokenize.COMMENT, tokenize.NL, tokenize.ENDMARKER, tokenize.ENCODING)


def gh(*args: str) -> dict:
    return json.loads(subprocess.run(["gh", "api", *args], check=False, capture_output=True, text=True).stdout or "{}")


def e_docstring(tokens: list, i: int, anterior: int | None) -> bool:
    """Uma string que abre uma instrução e a ocupa inteira é docstring."""
    if anterior not in (None, *ESTRUTURA):
        return False
    proximo = next((t for t in tokens[i + 1 :] if t.type not in (tokenize.COMMENT, tokenize.NL)), None)
    return proximo is None or proximo.type in (tokenize.NEWLINE, tokenize.ENDMARKER)


def linhas_de_codigo(fonte: str) -> int:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(fonte).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return sum(1 for linha in fonte.splitlines() if linha.strip() and not linha.strip().startswith("#"))
    linhas, anterior = set(), None
    for i, token in enumerate(tokens):
        if token.type in ESTRUTURA:
            anterior = token.type
            continue
        if token.type in IGNORADOS:
            continue
        if not (token.type == tokenize.STRING and e_docstring(tokens, i, anterior)):
            linhas.update(range(token.start[0], token.end[0] + 1))
        anterior = token.type
    return len(linhas)


def medir(repo: str) -> tuple[str, int, int]:
    dono, nome = repo.split("/")
    arvore = gh(f"repos/{repo}/git/trees/HEAD?recursive=1").get("tree", [])
    producao = [
        t["path"]
        for t in arvore
        if t["type"] == "blob"
        and t["path"].endswith(".py")
        and not TESTE.search(t["path"])
        and not FORA.search(t["path"])
    ]
    total = 0
    for inicio in range(0, len(producao), 60):
        lote = producao[inicio : inicio + 60]
        partes = " ".join(
            f'f{j}: object(expression: "HEAD:{p}") {{ ... on Blob {{ text }} }}' for j, p in enumerate(lote)
        )
        consulta = f'query=query {{ repository(owner: "{dono}", name: "{nome}") {{ {partes} }} }}'
        dados = (gh("graphql", "-f", consulta).get("data") or {}).get("repository") or {}
        total += sum(linhas_de_codigo((dados.get(f"f{j}") or {}).get("text") or "") for j in range(len(lote)))
    return repo, len(producao), total


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as executor:
        for repo, arquivos, linhas in executor.map(medir, sys.argv[1:]):
            print(f"{repo:<42} {arquivos:>4} arquivos  ~{linhas:>6} linhas", flush=True)
