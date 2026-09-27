"""Medidas automáticas do protocolo (seção 6) para uma implementação gerada.

Uso:
    python verificacao_automatica.py --copia DIR --diff ARQUIVO \\
        --repo R --tarefa T --condicao C --agente A --execucao E \\
        [--ruff "uvx ruff@0.14.3"] [--config ARQUIVO] [--saida CSV]

A cópia é a pasta do repositório depois da sessão do agente, e o diff é o
`mudancas.diff` da execução. As duas medidas olham só as linhas adicionadas ou
modificadas em arquivos Python:

- densidade de violações: violações do `ruff check` nessas linhas, por cem
  delas;
- conformidade de formatação: se o `ruff format` mudaria alguma delas.

Sem linha adicionada, as duas medidas valem `n/a`, e não `0`. O Ruff roda com
a configuração versionada do próprio repositório, em modo de verificação, sem
reescrever nenhum arquivo.
"""

import argparse
import csv
import difflib
import json
import re
import shlex
import subprocess
from pathlib import Path

EXTENSOES_PYTHON = {".py", ".pyi"}
CABECALHO_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
COLUNAS = [
    "repo",
    "tarefa",
    "condicao",
    "agente",
    "execucao",
    "linhas_adicionadas",
    "violacoes",
    "densidade",
    "formatacao",
    "codigos",
    "versao_ruff",
]

LinhasPorArquivo = dict[str, set[int]]


def _caminho_do_cabecalho(linha: str) -> str | None:
    """Caminho de um cabeçalho `+++`/`---`, sem o prefixo `a/` ou `b/`."""
    caminho = linha[4:].split("\t")[0].strip()
    if caminho == "/dev/null":
        return None
    return caminho[2:] if caminho[:2] in ("a/", "b/") else caminho


def linhas_adicionadas(diff: str) -> LinhasPorArquivo:
    """Números das linhas novas marcadas com `+` em cada arquivo do diff."""
    resultado: LinhasPorArquivo = {}
    arquivo, linha_nova = None, 0
    for linha in diff.splitlines():
        if linha.startswith("+++ "):
            arquivo = _caminho_do_cabecalho(linha)
            continue
        cabecalho = CABECALHO_HUNK.match(linha)
        if cabecalho:
            linha_nova = int(cabecalho.group(3))
            continue
        if arquivo is None or linha.startswith(("--- ", "\\")):
            continue
        if linha.startswith("+"):
            resultado.setdefault(arquivo, set()).add(linha_nova)
            linha_nova += 1
        elif linha.startswith(" "):
            linha_nova += 1
    return resultado


def linhas_que_o_formatador_muda(atual: str, formatado: str) -> set[int]:
    """Linhas do texto atual, contadas a partir de 1, que o formatador mudaria.

    Linha trocada ou apagada conta para ela mesma. Linha inserida, como uma
    linha em branco que faltou, conta para a linha que vem logo depois, porque é
    ela que ficou sem o espaço certo antes. A regra é fixa para que a atribuição
    não dependa de como um diff alinha as linhas em branco.
    """
    antes, depois = atual.splitlines(), formatado.splitlines()
    linhas: set[int] = set()
    for operacao, i1, i2, _, _ in difflib.SequenceMatcher(a=antes, b=depois, autojunk=False).get_opcodes():
        if operacao in ("replace", "delete"):
            linhas.update(range(i1 + 1, i2 + 1))
        elif operacao == "insert":
            linhas.add(min(i1 + 1, len(antes)))
    if antes and formatado.endswith("\n") and not atual.endswith("\n"):
        linhas.add(len(antes))
    return linhas


def so_python(linhas: LinhasPorArquivo) -> LinhasPorArquivo:
    return {arquivo: numeros for arquivo, numeros in linhas.items() if Path(arquivo).suffix in EXTENSOES_PYTHON}


def _rodar(comando: list[str], copia: Path, codigos_validos: set[int]) -> subprocess.CompletedProcess:
    """Roda o Ruff e falha alto quando a saída não é uma das esperadas.

    Aceitar um código de saída a mais faria uma falha do Ruff virar, em silêncio,
    "zero violações" ou "formatação conforme".
    """
    processo = subprocess.run(comando, cwd=copia, capture_output=True, text=True)
    if processo.returncode not in codigos_validos:
        raise RuntimeError(f"Ruff falhou ({processo.returncode}): {processo.stderr.strip()[-500:]}")
    return processo


def _opcoes_de_config(config: Path | None) -> list[str]:
    return ["--config", str(config)] if config else []


def versao_do_ruff(ruff: list[str], copia: Path) -> str:
    versao = _rodar([*ruff, "--version"], copia, {0}).stdout.strip()
    if not versao.startswith("ruff "):
        raise RuntimeError(f"Resposta inesperada de `ruff --version`: {versao!r}")
    return versao


def violacoes_nas_linhas(ruff: list[str], copia: Path, linhas: LinhasPorArquivo, config: Path | None) -> list[str]:
    """Códigos das violações do `ruff check` que começam em linhas adicionadas."""
    comando = [*ruff, "check", "--output-format=json", "--no-fix", "--force-exclude", "--exit-zero"]
    saida = _rodar([*comando, *_opcoes_de_config(config), *sorted(linhas)], copia, {0}).stdout
    codigos = []
    for violacao in json.loads(saida):
        arquivo = Path(violacao["filename"]).resolve().relative_to(copia.resolve()).as_posix()
        if violacao["location"]["row"] in linhas.get(arquivo, set()):
            # Erro de sintaxe também conta, com o código `invalid-syntax`.
            codigos.append(str(violacao["code"]))
    return sorted(codigos)


def formatacao(ruff: list[str], copia: Path, linhas: LinhasPorArquivo, config: Path | None) -> str:
    """`conforme` quando o `ruff format` não mudaria nenhuma linha adicionada.

    O texto formatado vem pela saída padrão (`ruff format -`), sem gravar nada
    no disco. Código que o formatador não consegue ler recebe `erro_de_sintaxe`.
    """
    for arquivo, numeros in sorted(linhas.items()):
        atual = (copia / arquivo).read_text()
        comando = [*ruff, "format", "--force-exclude", *_opcoes_de_config(config), "--stdin-filename", arquivo, "-"]
        processo = subprocess.run(comando, cwd=copia, input=atual, capture_output=True, text=True)
        if processo.returncode == 2 and "Failed to parse" in processo.stderr:
            return "erro_de_sintaxe"
        if processo.returncode != 0:
            raise RuntimeError(f"`ruff format` falhou ({processo.returncode}): {processo.stderr.strip()[-500:]}")
        if linhas_que_o_formatador_muda(atual, processo.stdout) & numeros:
            return "nao_conforme"
    return "conforme"


def medir(copia: Path, diff: str, ruff: list[str], config: Path | None = None) -> dict:
    """As duas medidas automáticas de uma implementação, com `n/a` quando não há o que medir."""
    linhas = so_python(linhas_adicionadas(diff))
    total = sum(len(numeros) for numeros in linhas.values())
    medida = {"linhas_adicionadas": total, "versao_ruff": versao_do_ruff(ruff, copia)}
    if total == 0:
        return {**medida, "violacoes": "n/a", "densidade": "n/a", "formatacao": "n/a", "codigos": ""}
    codigos = violacoes_nas_linhas(ruff, copia, linhas, config)
    return {
        **medida,
        "violacoes": len(codigos),
        "densidade": f"{100 * len(codigos) / total:.2f}",
        "formatacao": formatacao(ruff, copia, linhas, config),
        "codigos": ";".join(codigos),
    }


def gravar_linha(saida: Path, linha: dict) -> None:
    """Acrescenta a linha ao CSV, com cabeçalho quando o arquivo ainda não existe."""
    novo = not saida.exists()
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("a", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        if novo:
            escritor.writeheader()
        escritor.writerow(linha)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--copia", type=Path, required=True)
    parser.add_argument("--diff", type=Path, required=True)
    for campo in ("repo", "tarefa", "condicao", "agente", "execucao"):
        parser.add_argument(f"--{campo}", required=True)
    parser.add_argument("--ruff", default="ruff", help="comando do Ruff, por exemplo 'uvx ruff@0.14.3'")
    parser.add_argument("--config", type=Path, help="configuração do Ruff; sem ela, vale a da cópia")
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/automatico.csv"))
    args = parser.parse_args()
    if not args.copia.is_dir():
        parser.error(f"a cópia não existe: {args.copia}")
    diff = args.diff.read_text() if args.diff.exists() else ""
    medida = medir(args.copia, diff, shlex.split(args.ruff), args.config)
    identificacao = {campo: getattr(args, campo) for campo in ("repo", "tarefa", "condicao", "agente", "execucao")}
    gravar_linha(args.saida, {**identificacao, **medida})
    print(json.dumps({**identificacao, **medida}, ensure_ascii=False))


if __name__ == "__main__":
    main()
