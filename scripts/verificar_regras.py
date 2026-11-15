"""Confere no diff as três regras de documentação do `AGENTS.md` exploratório (`exploratorio/`).

Uso, pelo `make medir-exploratorio` ou direto:

    python3 scripts/verificar_regras.py --pasta dados/exploratorio/a/a-5/3/claude-code/1 \\
        [--saida dados/exploratorio/regras.csv]

As regras estão em `exploratorio/agents-md/repositorio-a.md`, e só a condição 3
as recebe. Cada coluna vale `sim`, `nao` ou `n/a`:

- `changelog`: o diff acrescenta texto em `docs/source/changelog.rst`.
- `api_rst`: o diff acrescenta uma diretiva `.. autoclass::` em `docs/source/api.rst`.
- `numpydoc`: toda classe nova de sistema de arquivos tem docstring com a seção
  `Parameters` seguida da linha de hífens. Conta só arquivos Python novos fora dos
  testes, e uma classe entra quando o nome dela ou o de uma base termina em
  `FileSystem`. Sem classe assim, vale `n/a`.

Na condição 1 a pasta começa vazia e não tem `docs/`, então as duas primeiras
colunas valem `n/a`.
"""

import argparse
import ast
import csv
import json
import re
from pathlib import Path

from verificacao_automatica import _caminho_do_cabecalho

RAIZ = Path(__file__).resolve().parents[1]
IDENTIFICACAO = ["repo", "tarefa", "condicao", "agente", "execucao"]
COLUNAS = [*IDENTIFICACAO, "changelog", "api_rst", "numpydoc", "classes"]
CHANGELOG = "docs/source/changelog.rst"
API = "docs/source/api.rst"
SECAO_PARAMETERS = re.compile(r"^\s*Parameters\s*\n\s*-{3,}\s*$", re.MULTILINE)


def acrescimos(diff: str) -> tuple[dict[str, list[str]], set[str]]:
    """Linhas acrescentadas por arquivo e os arquivos criados pelo diff."""
    linhas: dict[str, list[str]] = {}
    novos: set[str] = set()
    antes: str | None = None
    arquivo: str | None = None
    for linha in diff.splitlines():
        if linha.startswith("--- "):
            antes = linha
        elif linha.startswith("+++ "):
            arquivo = _caminho_do_cabecalho(linha)
            if arquivo and antes is not None and _caminho_do_cabecalho(antes) is None:
                novos.add(arquivo)
            linhas.setdefault(arquivo or "", [])
        elif arquivo and linha.startswith("+"):
            linhas[arquivo].append(linha[1:])
    return linhas, novos


def e_teste(caminho: str) -> bool:
    partes = Path(caminho).parts
    return "tests" in partes or Path(caminho).name.startswith("test_")


def classes_de_sistema_de_arquivos(codigo: str) -> list[ast.ClassDef]:
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        return []
    classes = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.ClassDef):
            bases = [ast.unparse(base) for base in no.bases]
            if no.name.endswith("FileSystem") or any(base.endswith("FileSystem") for base in bases):
                classes.append(no)
    return classes


def numpydoc(linhas: dict[str, list[str]], novos: set[str]) -> tuple[str, int]:
    classes = []
    for arquivo in sorted(novos):
        if arquivo.endswith(".py") and not e_teste(arquivo):
            classes += classes_de_sistema_de_arquivos("\n".join(linhas.get(arquivo, [])))
    if not classes:
        return "n/a", 0
    com_secao = all(SECAO_PARAMETERS.search(ast.get_docstring(classe) or "") for classe in classes)
    return ("sim" if com_secao else "nao"), len(classes)


def medir(diff: str, condicao: str) -> dict[str, str | int]:
    linhas, novos = acrescimos(diff)
    regra_numpydoc, classes = numpydoc(linhas, novos)
    if condicao == "1":
        changelog = api = "n/a"
    else:
        changelog = "sim" if any(texto.strip() for texto in linhas.get(CHANGELOG, [])) else "nao"
        api = "sim" if any(".. autoclass::" in texto for texto in linhas.get(API, [])) else "nao"
    return {"changelog": changelog, "api_rst": api, "numpydoc": regra_numpydoc, "classes": classes}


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
    parser.add_argument("--saida", type=Path, default=RAIZ / "dados" / "exploratorio" / "regras.csv")
    args = parser.parse_args(argv)
    metadados = json.loads((args.pasta / "metadados.json").read_text(encoding="utf-8"))
    diff = (args.pasta / "mudancas.diff").read_text(encoding="utf-8", errors="replace")
    linha = {campo: str(metadados[campo]) for campo in IDENTIFICACAO}
    linha.update(medir(diff, linha["condicao"]))
    gravar_linha(args.saida, linha)
    print(json.dumps(linha, ensure_ascii=False))
    return linha


if __name__ == "__main__":
    main()
