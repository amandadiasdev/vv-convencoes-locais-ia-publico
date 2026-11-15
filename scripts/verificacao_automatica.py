"""Medidas automáticas do protocolo (seção 6) para uma implementação gerada.

Uso:
    python verificacao_automatica.py --diff ARQUIVO \\
        --repo R --tarefa T --condicao C --agente A --execucao E \\
        --config ARQUIVO [--copia DIR | --origem CLONE --revisao-inicial HASH] \\
        [--linha-base CSV] [--ruff "ruff"] [--saida CSV]

A versão do Ruff e se a formatação é cobrada vêm da linha da tarefa no
`dados/processados/linha-base.csv` (protocolo, seção 12.3), e não de quem roda.
Sem `--ruff`, o Ruff é o `uvx ruff@<versão da tarefa>`; com `--ruff`, a versão que
ele informa precisa ser a da tarefa, ou o script falha.

A cópia é a pasta do repositório depois da sessão do agente, e o diff é o
`mudancas.diff` da execução. Na condição 1, a cópia é a pasta vazia, com um
commit vazio, em que o agente criou os arquivos, e o diff é o conjunto inteiro
deles. Sem `--copia`, a cópia é refeita a partir do diff, numa pasta temporária:
na condição 1, sobre uma pasta vazia; nas condições 2 e 3, sobre o projeto na
revisão inicial (`--origem` e `--revisao-inicial`). As duas medidas olham só as
linhas adicionadas ou modificadas em arquivos Python:

- densidade de violações: violações do `ruff check` nessas linhas, por cem
  delas;
- conformidade de formatação: se o `ruff format` mudaria alguma delas.

Sem linha adicionada, as duas medidas valem `n/a`, e não `0`. O Ruff roda em
modo de verificação, sem reescrever nenhum arquivo, com o `pyproject.toml`
extraído da revisão inicial da tarefa (`--config`, obrigatório nas três
condições). Assim a régua é a mesma nas três, e uma configuração que o agente
crie ou edite na cópia não muda a medida.
"""

import argparse
import csv
import difflib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

import executar

RAIZ = Path(__file__).resolve().parents[1]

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

# Como no `scripts/executar.py`: o git roda sem a configuração pessoal de quem mede,
# para que um `core.autocrlf` não mude as quebras de linha da cópia refeita.
AMBIENTE_GIT = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_TERMINAL_PROMPT": "0"}


ESCAPES_DO_GIT = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


def desfazer_aspas(caminho: str) -> str:
    """Nome do arquivo como está no disco, a partir do nome que o git escreve no diff.

    Um nome com acento sai entre aspas, com cada byte fora do ASCII em octal
    (`"b/caf\\303\\251.py"`). Sem desfazer isso, o arquivo não casa com o que está
    na cópia e some da medida (piloto, #27).
    """
    if not (len(caminho) >= 2 and caminho[0] == caminho[-1] == '"'):
        return caminho
    interno, bruto, i = caminho[1:-1], bytearray(), 0
    while i < len(interno):
        if interno[i] != "\\":
            bruto += interno[i].encode("utf-8")
            i += 1
        elif interno[i + 1] in "01234567":
            bruto.append(int(interno[i + 1 : i + 4], 8))
            i += 4
        else:
            bruto.append(ESCAPES_DO_GIT[interno[i + 1]])
            i += 2
    return bruto.decode("utf-8", errors="replace")


def _caminho_do_cabecalho(linha: str) -> str | None:
    """Caminho de um cabeçalho `+++`/`---`, sem as aspas do git e sem o prefixo `a/` ou `b/`."""
    caminho = desfazer_aspas(linha[4:].split("\t")[0].strip())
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
    processo = subprocess.run(comando, check=False, cwd=copia, capture_output=True, text=True)
    if processo.returncode not in codigos_validos:
        raise RuntimeError(f"Ruff falhou ({processo.returncode}): {processo.stderr.strip()[-500:]}")
    return processo


def _opcoes_de_config(config: Path | None) -> list[str]:
    return ["--config", str(config)] if config else []


def versao_do_ruff(ruff: list[str], copia: Path, esperada: str | None = None) -> str:
    """A versão que o Ruff informa, conferida contra a da tarefa quando ela é dada.

    Uma versão errada mede outra régua sem dar erro nenhum: regras mudam entre
    versões (protocolo, seção 12.3). Por isso a diferença falha alto.
    """
    versao = _rodar([*ruff, "--version"], copia, {0}).stdout.strip()
    if not versao.startswith("ruff "):
        raise RuntimeError(f"Resposta inesperada de `ruff --version`: {versao!r}")
    if esperada and versao.split()[1] != esperada:
        raise RuntimeError(f"o Ruff é {versao}, mas a tarefa é medida com o {esperada} (linha-base.csv, seção 12.3)")
    return versao


def regua_da_tarefa(linha_base: Path, tarefa: str) -> tuple[str, bool]:
    """Versão do Ruff e se a formatação é cobrada, lidas da linha da tarefa no `linha-base.csv`.

    O CSV é a fonte da seção 12.3: cada tarefa é medida com a versão que o projeto
    cobrava na sua revisão inicial, e b-2 e b-4 não cobravam o formatador. Ler daqui,
    e não de opções digitadas a cada execução, evita medir uma tarefa com a régua
    de outra nas 240 execuções.
    """
    if not linha_base.is_file():
        raise ValueError(f"a linha de base não existe: {linha_base}")
    with linha_base.open(newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            if linha["tarefa"] != tarefa:
                continue
            cobrada = linha["formatacao_cobrada"]
            if cobrada not in ("sim", "nao"):
                raise ValueError(f"formatacao_cobrada inválida para {tarefa}: {cobrada!r}")
            return linha["versao_ruff"], cobrada == "sim"
    raise ValueError(f"a tarefa {tarefa} não está na linha de base: {linha_base}")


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
        processo = subprocess.run(comando, check=False, cwd=copia, input=atual, capture_output=True, text=True)
        if processo.returncode == 2 and "Failed to parse" in processo.stderr:
            return "erro_de_sintaxe"
        if processo.returncode != 0:
            raise RuntimeError(f"`ruff format` falhou ({processo.returncode}): {processo.stderr.strip()[-500:]}")
        if linhas_que_o_formatador_muda(atual, processo.stdout) & numeros:
            return "nao_conforme"
    return "conforme"


def medir(
    copia: Path,
    diff: str,
    ruff: list[str],
    config: Path | None = None,
    formatacao_cobrada: bool = True,
    versao_esperada: str | None = None,
) -> dict:
    """As duas medidas automáticas de uma implementação, com `n/a` quando não há o que medir.

    A formatação também vale `n/a` quando a revisão inicial da tarefa não cobrava
    o `ruff format` (tarefas b-2 e b-4), porque ali o formatador não era a régua
    do projeto. Com `versao_esperada`, um Ruff de outra versão falha alto.
    """
    linhas = so_python(linhas_adicionadas(diff))
    total = sum(len(numeros) for numeros in linhas.values())
    medida = {"linhas_adicionadas": total, "versao_ruff": versao_do_ruff(ruff, copia, versao_esperada)}
    if total == 0:
        return {**medida, "violacoes": "n/a", "densidade": "n/a", "formatacao": "n/a", "codigos": ""}
    codigos = violacoes_nas_linhas(ruff, copia, linhas, config)
    return {
        **medida,
        "violacoes": len(codigos),
        "densidade": f"{100 * len(codigos) / total:.2f}",
        "formatacao": formatacao(ruff, copia, linhas, config) if formatacao_cobrada else "n/a",
        "codigos": ";".join(codigos),
    }


def _git(*args: str, cwd: Path | None = None) -> None:
    processo = subprocess.run(
        ["git", *args], check=False, cwd=cwd, env={**os.environ, **AMBIENTE_GIT}, capture_output=True, text=True
    )
    if processo.returncode != 0:
        raise RuntimeError(f"`git {' '.join(args)}` falhou ({processo.returncode}): {processo.stderr.strip()[-500:]}")


def apagar(pasta: Path) -> None:
    """Apaga a pasta mesmo com os objetos do git, que no Windows são somente leitura."""

    def liberar_e_repetir(funcao, caminho, _erro) -> None:
        os.chmod(caminho, stat.S_IWRITE)
        funcao(caminho)

    shutil.rmtree(pasta, onexc=liberar_e_repetir)


def reconstruir_copia(
    diff: Path,
    destino: Path,
    origem: str | None = None,
    revisao: str | None = None,
    agents_md: Path | None = None,
) -> None:
    """Refaz a cópia de depois da sessão a partir do `mudancas.diff` (protocolo, seção 12.1).

    A cópia da execução fica fora do repositório, e o dado bruto guarda só o diff.
    A base é a mesma do commit inicial da execução, montada pelos passos 2 a 5 do
    `scripts/executar.py`: uma pasta vazia na condição 1; o projeto na revisão
    inicial, sem o histórico e sem os arquivos de instrução do próprio projeto, nas
    condições 2 e 3; e, na condição 3, com o `AGENTS.md` experimental e o vínculo
    `CLAUDE.md`. Sem os passos 3 e 4, um diff que mexe no `AGENTS.md` não aplicaria
    (piloto, #27). Para as duas medidas, a cópia refeita equivale à original, porque
    elas olham só os arquivos e as linhas do diff. Um diff que não aplica falha alto.
    """
    if origem:
        _git("clone", "--quiet", origem, str(destino))
        _git("checkout", "--quiet", "--detach", revisao, cwd=destino)
        apagar(destino / ".git")
        executar.limpar_arquivos_de_instrucao(destino)
    else:
        destino.mkdir(parents=True)
    if agents_md:
        executar.instalar_agents_md(destino, agents_md)
    # O repositório próprio impede que o `git apply` suba até um repositório acima.
    executar.commit_inicial(destino)
    if diff.exists() and diff.read_bytes().strip():
        _git("apply", "--binary", "--whitespace=nowarn", str(diff.resolve()), cwd=destino)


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
    parser.add_argument(
        "--copia", type=Path, help="pasta depois da sessão; sem ela, a cópia é refeita a partir do diff"
    )
    parser.add_argument("--origem", help="clone do projeto, para refazer a cópia nas condições 2 e 3")
    parser.add_argument("--revisao-inicial", help="revisão inicial da tarefa, para refazer a cópia nas condições 2 e 3")
    parser.add_argument(
        "--agents-md",
        type=Path,
        help="AGENTS.md experimental da condição 3; sem ele, o de protocolo/agents-md/repositorio-<repo>.md",
    )
    parser.add_argument("--diff", type=Path, required=True)
    for campo in ("repo", "tarefa", "condicao", "agente", "execucao"):
        parser.add_argument(f"--{campo}", required=True)
    parser.add_argument(
        "--ruff",
        help="comando do Ruff; sem ele, `uvx ruff@<versão da tarefa>`. Precisa informar a versão da tarefa",
    )
    parser.add_argument(
        "--config",
        type=Path,
        required=True,
        help="pyproject.toml extraído da revisão inicial da tarefa, com esse nome, numa pasta por tarefa",
    )
    parser.add_argument(
        "--linha-base",
        type=Path,
        default=Path("dados/processados/linha-base.csv"),
        help="CSV da seção 12.3, de onde vêm a versão do Ruff e se a formatação é cobrada",
    )
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/automatico.csv"))
    args = parser.parse_args()
    try:
        versao, cobrada = regua_da_tarefa(args.linha_base, args.tarefa)
    except ValueError as erro:
        parser.error(str(erro))
    if args.copia:
        if args.origem or args.revisao_inicial:
            parser.error("--copia já é a cópia; --origem e --revisao-inicial servem só para refazê-la")
        if not args.copia.is_dir():
            parser.error(f"a cópia não existe: {args.copia}")
    elif args.condicao == "1":
        if args.origem or args.revisao_inicial:
            parser.error("a condição 1 não tem projeto: a cópia é refeita sobre uma pasta vazia")
    elif not (args.origem and args.revisao_inicial):
        parser.error(f"sem --copia, a condição {args.condicao} precisa de --origem e --revisao-inicial")
    if not args.config.is_file():
        parser.error(f"a configuração não existe: {args.config}")
    # O Ruff roda de dentro da cópia; um caminho relativo seria lido a partir dela.
    args.config = args.config.resolve()
    # Em bytes e decodificado sem falhar: aqui só os números de linha importam, e o
    # `git apply` da cópia refeita lê o arquivo original.
    diff = args.diff.read_bytes().decode("utf-8", errors="replace") if args.diff.exists() else ""
    ruff = shlex.split(args.ruff) if args.ruff else ["uvx", f"ruff@{versao}"]
    if args.copia:
        medida = medir(args.copia, diff, ruff, args.config, cobrada, versao)
    else:
        with tempfile.TemporaryDirectory(prefix="vv-copia-") as temporaria:
            copia = Path(temporaria) / "copia"
            agents_md = None
            if args.condicao == "3":
                agents_md = args.agents_md or RAIZ / "protocolo" / "agents-md" / f"repositorio-{args.repo}.md"
            reconstruir_copia(args.diff, copia, args.origem, args.revisao_inicial, agents_md)
            medida = medir(copia, diff, ruff, args.config, cobrada, versao)
    identificacao = {campo: getattr(args, campo) for campo in ("repo", "tarefa", "condicao", "agente", "execucao")}
    gravar_linha(args.saida, {**identificacao, **medida})
    print(json.dumps({**identificacao, **medida}, ensure_ascii=False))


if __name__ == "__main__":
    main()
