"""Confere as três regras de documentação do `AGENTS.md` exploratório do fsspec (`exploratorio/`).

Uso, pelo `make medir-exploratorio` ou direto:

    python3 scripts/verificar_regras.py --pasta dados/exploratorio/tentativa-2/a/a-6/3/claude-code/1 \\
        --origem CLONE --revisao-inicial REV [--agents-md ARQUIVO] [--saida CSV]

As regras estão em `exploratorio/agents-md/repositorio-a.md`, e só a condição 3
as recebe. O script refaz a cópia de depois da sessão a partir do
`mudancas.diff`, como o `verificacao_automatica.py`, e grava uma linha por
execução. As colunas de regra valem `sim`, `nao` ou `n/a`:

- `changelog`: o diff acrescenta texto em `docs/source/changelog.rst`.
- `api_rst`: o diff acrescenta uma diretiva `.. autoclass::` em `docs/source/api.rst`.
  Só vale quando a sessão cria uma classe de sistema de arquivos (nome ou base
  terminando em `FileSystem`).
- `numpydoc`: toda função ou método público novo que recebe argumentos, e toda
  classe pública nova cujo construtor recebe argumentos, tem docstring com a
  seção `Parameters` seguida da linha de hífens. `itens` conta esses itens, e
  `itens_conformes`, os que cumprem a regra.

Um item é novo quando a linha do `def` ou do `class` está entre as linhas
acrescentadas pelo diff. Funções dentro de funções e arquivos de teste ficam de
fora. No repositório B, que não tem essas regras, todas as colunas valem `n/a`.
"""

import argparse
import ast
import csv
import json
import re
import tempfile
from pathlib import Path

from verificacao_automatica import apagar, linhas_adicionadas, reconstruir_copia

RAIZ = Path(__file__).resolve().parents[1]
IDENTIFICACAO = ["repo", "tarefa", "condicao", "agente", "execucao"]
COLUNAS = [*IDENTIFICACAO, "changelog", "api_rst", "numpydoc", "itens", "itens_conformes"]
CHANGELOG = "docs/source/changelog.rst"
API = "docs/source/api.rst"
SECAO_PARAMETERS = re.compile(r"^\s*Parameters\s*\n\s*-{3,}\s*$", re.MULTILINE)
DEFINICAO = (ast.FunctionDef, ast.AsyncFunctionDef)


def acrescimos(diff: str) -> dict[str, list[str]]:
    """Texto das linhas acrescentadas em cada arquivo do diff."""
    textos: dict[str, list[str]] = {}
    arquivo = None
    for linha in diff.splitlines():
        if linha.startswith("+++ "):
            arquivo = linha[4:].split("\t")[0].strip().removeprefix("b/")
        elif arquivo and linha.startswith("+"):
            textos.setdefault(arquivo, []).append(linha[1:])
    return textos


def e_teste(caminho: str) -> bool:
    return "tests" in Path(caminho).parts or Path(caminho).name.startswith("test_")


def tem_argumentos(funcao: ast.FunctionDef | ast.AsyncFunctionDef, metodo: bool) -> bool:
    args = funcao.args
    nomes = [a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs)]
    if metodo and nomes and nomes[0] in ("self", "cls"):
        nomes = nomes[1:]
    return bool(nomes or args.vararg or args.kwarg)


def construtor(classe: ast.ClassDef) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    return next((no for no in classe.body if isinstance(no, DEFINICAO) and no.name == "__init__"), None)


def publico_novo(no: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef, novas: set[int]) -> bool:
    return no.lineno in novas and not no.name.startswith("_")


def itens_novos(arvore: ast.Module, novas: set[int]) -> list[tuple[bool, bool]]:
    """Para cada item novo que a regra cobre: (é classe de sistema de arquivos, cumpre a regra)."""
    itens = []

    def visitar(corpo: list[ast.stmt], em_classe: bool) -> None:
        for no in corpo:
            if isinstance(no, ast.ClassDef):
                init = construtor(no)
                if no.lineno in novas and not no.name.startswith("_") and init and tem_argumentos(init, True):
                    itens.append((sistema_de_arquivos(no), cumpre(no)))
                visitar(no.body, True)
            elif isinstance(no, DEFINICAO) and publico_novo(no, novas) and tem_argumentos(no, em_classe):
                itens.append((False, cumpre(no)))

    visitar(arvore.body, False)
    return itens


def sistema_de_arquivos(classe: ast.ClassDef) -> bool:
    bases = [ast.unparse(base) for base in classe.bases]
    return classe.name.endswith("FileSystem") or any(base.endswith("FileSystem") for base in bases)


def classes_de_sistema_novas(arvore: ast.Module, novas: set[int]) -> bool:
    return any(
        isinstance(no, ast.ClassDef) and no.lineno in novas and sistema_de_arquivos(no) for no in ast.walk(arvore)
    )


def cumpre(no: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return bool(SECAO_PARAMETERS.search(ast.get_docstring(no) or ""))


def medir_copia(copia: Path, diff: str) -> dict[str, str | int]:
    novas_por_arquivo = linhas_adicionadas(diff)
    itens: list[tuple[bool, bool]] = []
    sistema_novo = False
    for arquivo, novas in sorted(novas_por_arquivo.items()):
        caminho = copia / arquivo
        if not arquivo.endswith(".py") or e_teste(arquivo) or not caminho.is_file():
            continue
        try:
            arvore = ast.parse(caminho.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        itens += itens_novos(arvore, novas)
        sistema_novo = sistema_novo or classes_de_sistema_novas(arvore, novas)
    textos = acrescimos(diff)
    conformes = sum(1 for _, ok in itens if ok)
    api = "n/a"
    if sistema_novo:
        api = "sim" if any(".. autoclass::" in texto for texto in textos.get(API, [])) else "nao"
    return {
        "changelog": "sim" if any(texto.strip() for texto in textos.get(CHANGELOG, [])) else "nao",
        "api_rst": api,
        "numpydoc": "n/a" if not itens else ("sim" if conformes == len(itens) else "nao"),
        "itens": len(itens),
        "itens_conformes": conformes,
    }


def gravar_linha(saida: Path, linha: dict) -> None:
    linhas = []
    if saida.exists():
        with saida.open(newline="", encoding="utf-8") as arquivo:
            linhas = list(csv.DictReader(arquivo))
    chave = [str(linha[campo]) for campo in IDENTIFICACAO]
    if any([antiga[campo] for campo in IDENTIFICACAO] == chave for antiga in linhas):
        raise SystemExit(f"a execução {'/'.join(chave)} já está em {saida}")
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows([*linhas, linha])


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pasta", type=Path, required=True, help="pasta da execução, com metadados.json")
    parser.add_argument("--origem", help="clone do projeto, para refazer a cópia nas condições 2 e 3")
    parser.add_argument("--revisao-inicial", help="revisão inicial da tarefa")
    parser.add_argument("--agents-md", type=Path, help="AGENTS.md da condição 3, o mesmo da sessão")
    parser.add_argument("--saida", type=Path, default=RAIZ / "dados" / "exploratorio" / "regras.csv")
    args = parser.parse_args(argv)
    metadados = json.loads((args.pasta / "metadados.json").read_text(encoding="utf-8"))
    linha = {campo: str(metadados[campo]) for campo in IDENTIFICACAO}
    if linha["repo"] != "a":
        linha.update(dict.fromkeys(COLUNAS[len(IDENTIFICACAO) :], "n/a"))
    else:
        if linha["condicao"] != "1" and not (args.origem and args.revisao_inicial):
            parser.error("nas condições 2 e 3, passe --origem e --revisao-inicial")
        diff_arquivo = args.pasta / "mudancas.diff"
        diff = diff_arquivo.read_text(encoding="utf-8", errors="replace")
        pasta = Path(tempfile.mkdtemp(prefix="vv-regras-"))
        try:
            copia = pasta / "copia"
            agents_md = args.agents_md if linha["condicao"] == "3" else None
            origem = args.origem if linha["condicao"] != "1" else None
            reconstruir_copia(diff_arquivo, copia, origem, args.revisao_inicial, agents_md)
            linha.update(medir_copia(copia, diff))
        finally:
            apagar(pasta)
    gravar_linha(args.saida, linha)
    print(json.dumps(linha, ensure_ascii=False))
    return linha


if __name__ == "__main__":
    main()
