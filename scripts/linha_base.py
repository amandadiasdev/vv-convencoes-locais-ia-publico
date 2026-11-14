"""Linha de base de cada tarefa (protocolo, seção 12): o projeto antes de qualquer agente.

Uso, dentro de um clone do projeto na revisão inicial da tarefa:

    python linha_base.py medir --copia DIR --revisao HASH \\
        --ruff "uvx ruff@0.14.3" --saida dados/brutos/linha-base/a-1 \\
        [--sem-formatacao] [--suite "COMANDO COM {junit}"] [--pasta-local DIR]
    python linha_base.py consolidar --brutos dados/brutos/linha-base \\
        --saida dados/processados/linha-base.csv
    python linha_base.py versoes --copia b-1=DIR [--copia ...] \\
        --ruff 0.15.20=COMANDO [--ruff ...] --saida dados/brutos/linha-base/versoes-do-ruff.csv

`medir` grava na pasta de saída:

- `pyproject.toml`: a configuração extraída da revisão inicial, a régua que
  a verificação automática recebe com `--config` nas três condições;
- `ruff-check.json` e `ruff-format.txt`: violações e arquivos fora da
  formatação que já existiam;
- `config-externa.txt`: confere que a configuração extraída, passada com
  `--config`, dá as mesmas violações que a configuração descoberta na cópia,
  com as regras do projeto e com todas as regras ligadas;
- `pytest.txt`, `junit.xml` e `falhas.txt`: a suíte sem rede, quando
  `--suite` é informado;
- `versoes.txt`: Python, Ruff, pytest e a revisão medida.

Os caminhos absolutos sob `--pasta-local` (por padrão, a cópia) são trocados por
`<pasta-local>`, e a pasta pessoal por `<home>`, como nas
evidências da seleção. `consolidar` lê as pastas e escreve uma linha por tarefa.
"""

import argparse
import csv
import json
import re
import shlex
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

COLUNAS = [
    "tarefa",
    "revisao_inicial",
    "versao_ruff",
    "violacoes_preexistentes",
    "arquivos_nao_formatados",
    "formatacao_cobrada",
    "config_externa_igual",
    "testes_passaram",
    "testes_falharam",
    "testes_com_erro",
    "testes_pulados",
    "versao_python",
    "versao_pytest",
]
NAO_FORMATADOS = re.compile(r"(\d+) files? would be reformatted")


def _rodar(comando: list[str] | str, copia: Path, codigos_validos: set[int], shell: bool = False) -> str:
    processo = subprocess.run(comando, check=False, cwd=copia, capture_output=True, text=True, shell=shell)
    if processo.returncode not in codigos_validos:
        raise RuntimeError(f"{comando!r} saiu com {processo.returncode}: {processo.stderr.strip()[-500:]}")
    return processo.stdout + processo.stderr


def _anonimizar(texto: str, pasta_local: Path, xml: bool = False) -> str:
    # Dentro de XML, `<` abriria uma marca; o relatório do pytest leva a forma escapada.
    pasta, casa = ("&lt;pasta-local&gt;", "&lt;home&gt;") if xml else ("<pasta-local>", "<home>")
    return texto.replace(str(pasta_local), pasta).replace(str(Path.home()), casa)


def _violacoes(ruff: list[str], copia: Path, config: Path | None = None, *extra: str) -> list[dict]:
    opcoes = ["--config", str(config)] if config else []
    comando = [*ruff, "check", "--output-format=json", "--no-fix", "--exit-zero", *opcoes, *extra, "."]
    saida = subprocess.run(comando, cwd=copia, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(saida)


def _gravar(caminho: Path, texto: str) -> None:
    caminho.write_text(texto, encoding="utf-8")


def _chave(violacao: dict) -> tuple:
    return violacao["filename"], violacao["location"]["row"], violacao["location"]["column"], violacao["code"]


def contar_junit(junit: Path) -> dict:
    """Contagem de testes e lista dos que falharam, do relatório `--junitxml` do pytest."""
    raiz = ET.parse(junit).getroot()
    suites = [raiz] if raiz.tag == "testsuite" else raiz.findall("testsuite")
    total, falhas, erros, pulados = (
        sum(int(s.get(k, 0)) for s in suites) for k in ("tests", "failures", "errors", "skipped")
    )
    falharam = [
        f"{caso.get('classname')}::{caso.get('name')}"
        for caso in raiz.iter("testcase")
        if caso.find("failure") is not None or caso.find("error") is not None
    ]
    return {
        "testes_passaram": total - falhas - erros - pulados,
        "testes_falharam": falhas,
        "testes_com_erro": erros,
        "testes_pulados": pulados,
        "lista": falharam,
    }


def medir(args: argparse.Namespace) -> None:
    copia, saida, ruff = args.copia.resolve(), args.saida, shlex.split(args.ruff)
    pasta_local = (args.pasta_local or copia).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    cabeca = _rodar(["git", "rev-parse", "HEAD"], copia, {0}).strip()
    if cabeca != args.revisao:
        raise SystemExit(f"a cópia está em {cabeca}, não na revisão inicial {args.revisao}")

    config = saida / "pyproject.toml"
    _gravar(config, _rodar(["git", "show", f"{args.revisao}:pyproject.toml"], copia, {0}))

    violacoes = _violacoes(ruff, copia)
    _gravar(saida / "ruff-check.json", _anonimizar(json.dumps(violacoes, indent=2), pasta_local) + "\n")
    # Com zero violações a comparação não prova nada; com todas as regras ligadas,
    # ela também confere as exceções por caminho e as exclusões.
    linhas = []
    for nome, extra in (("regras do projeto", ()), ("todas as regras", ("--extend-select", "ALL"))):
        descoberta = _violacoes(ruff, copia, None, *extra)
        externa = _violacoes(ruff, copia, config.resolve(), *extra)
        igual = sorted(map(_chave, descoberta)) == sorted(map(_chave, externa))
        linhas.append(f"{nome}: {len(descoberta)} na configuração descoberta, {len(externa)} com --config")
        linhas.append(f"{nome}, mesmo resultado violação a violação: {'sim' if igual else 'nao'}")
    _gravar(saida / "config-externa.txt", "\n".join(linhas) + "\n")

    formato = subprocess.run([*ruff, "format", "--check", "."], check=False, cwd=copia, capture_output=True, text=True)
    if formato.returncode not in (0, 1):
        raise RuntimeError(f"`ruff format --check` saiu com {formato.returncode}: {formato.stderr[-500:]}")
    texto = _anonimizar(formato.stdout + formato.stderr, pasta_local)
    _gravar(saida / "ruff-format.txt", f"{texto}código de saída: {formato.returncode}\n")
    if args.sem_formatacao:
        _gravar(
            saida / "formatacao-nao-cobrada.txt",
            "A revisão inicial não cobrava `ruff format` na integração contínua.\n"
            "A conformidade de formatação desta tarefa vale n/a (protocolo, seção 12.3).\n",
        )

    versoes = [f"revisao: {cabeca}", f"ruff: {_rodar([*ruff, '--version'], copia, {0}).strip()}"]
    if args.suite:
        if "{junit}" not in args.suite:
            raise SystemExit("o comando da suíte precisa de --junitxml={junit}")
        junit = saida / "junit.xml"
        # O marcador fica dentro do comando, porque a suíte roda dentro de `sh -c "..."`.
        comando = args.suite.replace("{junit}", shlex.quote(str(junit.resolve())))
        processo = subprocess.run(comando, check=False, cwd=copia, capture_output=True, text=True, encoding="utf-8", shell=True)
        # O pytest imprime o caminho do relatório, que fica na pasta pessoal de quem roda.
        texto = (processo.stdout + processo.stderr).replace(str(junit.resolve()), "junit.xml")
        _gravar(saida / "pytest.txt", _anonimizar(texto, pasta_local))
        _gravar(junit, _anonimizar(junit.read_text(encoding="utf-8"), pasta_local, xml=True))
        contagem = contar_junit(junit)
        resumo = (
            f"passaram={contagem['testes_passaram']} falharam={contagem['testes_falharam']} "
            f"erros={contagem['testes_com_erro']} pulados={contagem['testes_pulados']}\n"
        )
        _gravar(saida / "falhas.txt", resumo + "".join(f"FALHOU {teste}\n" for teste in contagem["lista"]))
        versoes += [
            f"python: {_rodar(['python', '--version'], copia, {0}).strip()}",
            f"pytest: {_rodar(['python', '-m', 'pytest', '--version'], copia, {0}).strip()}",
            f"suite: {args.suite}",
        ]
    _gravar(saida / "versoes.txt", "\n".join(versoes) + "\n")


def linha_da_tarefa(pasta: Path) -> dict:
    versoes = dict(linha.split(": ", 1) for linha in (pasta / "versoes.txt").read_text(encoding="utf-8").splitlines())
    formato = (pasta / "ruff-format.txt").read_text(encoding="utf-8")
    nao_formatados = NAO_FORMATADOS.search(formato)
    linha = {
        "tarefa": pasta.name,
        "revisao_inicial": versoes["revisao"],
        "versao_ruff": versoes["ruff"].removeprefix("ruff "),
        "violacoes_preexistentes": len(json.loads((pasta / "ruff-check.json").read_text(encoding="utf-8"))),
        "arquivos_nao_formatados": int(nao_formatados.group(1)) if nao_formatados else 0,
        "formatacao_cobrada": "nao" if (pasta / "formatacao-nao-cobrada.txt").exists() else "sim",
        "config_externa_igual": "sim"
        if (pasta / "config-externa.txt").read_text(encoding="utf-8").count("violação: sim") == 2
        else "nao",
        "versao_python": versoes.get("python", "").removeprefix("Python "),
        "versao_pytest": versoes.get("pytest", "").removeprefix("pytest "),
    }
    if (pasta / "junit.xml").exists():
        contagem = contar_junit(pasta / "junit.xml")
        linha.update({chave: contagem[chave] for chave in COLUNAS if chave in contagem})
    return {coluna: linha.get(coluna, "") for coluna in COLUNAS}


def consolidar(args: argparse.Namespace) -> None:
    pastas = sorted(p for p in args.brutos.iterdir() if (p / "versoes.txt").exists())
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with args.saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linha_da_tarefa(pasta) for pasta in pastas)


def comparar_versoes(args: argparse.Namespace) -> None:
    """Violações e arquivos fora da formatação de cada revisão inicial em cada versão do Ruff.

    É a evidência da escolha da versão por tarefa (protocolo, seção 12.3): a
    versão certa é a que o projeto cobrava, e as outras mostram o que mudaria.
    """
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with args.saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["tarefa", "versao_ruff", "violacoes", "codigos_mais_frequentes", "arquivos_nao_formatados"])
        for tarefa, copia in (par.split("=", 1) for par in args.copia):
            for versao, comando in (par.split("=", 1) for par in args.ruff):
                ruff, pasta = shlex.split(comando), Path(copia)
                codigos: dict[str, int] = {}
                try:
                    violacoes = _violacoes(ruff, pasta)
                except subprocess.CalledProcessError as erro:
                    # Versão anterior à configuração: o Ruff nem consegue lê-la.
                    motivo = (erro.stderr or "").strip().splitlines()[:1] or ["sem mensagem"]
                    escritor.writerow([tarefa, versao, "erro", f"não lê a configuração: {motivo[0]}", "erro"])
                    continue
                for violacao in violacoes:
                    codigos[violacao["code"]] = codigos.get(violacao["code"], 0) + 1
                frequentes = sorted(codigos.items(), key=lambda item: -item[1])[:3]
                formato = subprocess.run([*ruff, "format", "--check", "."], check=False, cwd=pasta, capture_output=True, text=True)
                nao_formatados = NAO_FORMATADOS.search(formato.stdout + formato.stderr)
                escritor.writerow(
                    [
                        tarefa,
                        versao,
                        sum(codigos.values()),
                        ";".join(f"{codigo}:{n}" for codigo, n in frequentes),
                        int(nao_formatados.group(1)) if nao_formatados else 0,
                    ]
                )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comandos = parser.add_subparsers(dest="comando", required=True)
    m = comandos.add_parser("medir")
    m.add_argument("--copia", type=Path, required=True, help="clone do projeto na revisão inicial")
    m.add_argument("--revisao", required=True)
    m.add_argument("--ruff", required=True, help="por exemplo 'uvx ruff@0.14.3'")
    m.add_argument("--saida", type=Path, required=True)
    m.add_argument("--sem-formatacao", action="store_true", help="a revisão não cobrava `ruff format`")
    m.add_argument("--suite", help="comando da suíte sem rede, com --junitxml={junit} no lugar do relatório")
    m.add_argument("--pasta-local", type=Path, help="pasta cujo caminho absoluto é trocado por <pasta-local>")
    c = comandos.add_parser("consolidar")
    c.add_argument("--brutos", type=Path, default=Path("dados/brutos/linha-base"))
    c.add_argument("--saida", type=Path, default=Path("dados/processados/linha-base.csv"))
    v = comandos.add_parser("versoes")
    v.add_argument("--copia", action="append", required=True, help="TAREFA=PASTA, uma por revisão inicial")
    v.add_argument("--ruff", action="append", required=True, help="VERSAO=COMANDO, uma por versão do Ruff")
    v.add_argument("--saida", type=Path, default=Path("dados/brutos/linha-base/versoes-do-ruff.csv"))
    args = parser.parse_args()
    {"medir": medir, "consolidar": consolidar, "versoes": comparar_versoes}[args.comando](args)


if __name__ == "__main__":
    main()
