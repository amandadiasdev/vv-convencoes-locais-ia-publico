"""Correção funcional de uma implementação gerada (protocolo, seções 12.4 e 18, issue #15).

Uso, a partir da raiz deste repositório:

    python3 scripts/rodar_suite.py --pasta dados/brutos/a/a-1/2/claude-code/3 \\
        --origem CLONE --ambiente ~/venvs/teste-a [--saida dados/processados/funcional.csv]
    python3 scripts/rodar_suite.py --diff mudancas.diff \\
        --repo R --tarefa T --condicao C --agente A --execucao E \\
        --origem CLONE --ambiente VENV [--agents-md ARQUIVO] [--base /var/tmp/vv-suite] \\
        [--linha-base CSV] [--brutos-linha-base DIR] [--limite-min 60]

A pasta é a da execução, gravada pelo `scripts/executar.py`: a identificação e a
revisão inicial vêm do `metadados.json`, e o código, do `mudancas.diff`. Sem
`--pasta`, os mesmos dados vêm das opções.

O script faz, nesta ordem:

1. confere a revisão inicial contra a linha da tarefa no `linha-base.csv`.
2. refaz a cópia numa pasta nova dentro de `--base`, com a preparação do
   `scripts/executar.py` (cópia sem histórico, arquivos de instrução removidos,
   `AGENTS.md` na condição 3 e um commit só) e o `git apply` do diff.
3. aplica o `correcao-humana.diff` que estiver ao lado do diff, se houver.
4. instala a cópia no ambiente (`uv pip install --no-deps -e`, sem rede) e
   confere que o pacote importado vem dela, que o Python e os pacotes são os da
   linha de base (`versoes.txt` e `ambiente.txt` da tarefa).
5. roda a suíte sem rede, com o mesmo comando da linha de base (`versoes.txt`).
   Antes de tudo, confere que o `unshare -rn` desse comando roda na máquina.
6. compara as falhas com o `falhas.txt` da tarefa e acrescenta uma linha em
   `--saida`.
7. apaga a pasta nova, tenha a suíte rodado ou não.

Na condição 1 não há projeto onde rodar a suíte, então a linha é gravada com
`n/a` nas colunas de teste, sem cópia e sem ambiente. O script nunca escreve em
`dados/brutos/`, e a correção humana é sempre escrita por uma pessoa.
"""

import argparse
import csv
import hashlib
import json
import os
import shlex
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import executar
import sessao
import validade
from linha_base import contar_junit
from verificacao_automatica import apagar

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"
CONDICOES = ("1", "2", "3")
# Pacote que a suíte testa e passos do job de testes que vêm antes dela (receitas da #5 e da #6).
PACOTE = {"a": "fsspec", "b": "novelwriter"}
PREPARO = {"a": [], "b": [["python", "pkgutils.py", "qtlrelease"], ["python", "pkgutils.py", "sample"]]}
CORRECAO = "correcao-humana.diff"
NA = "n/a"
COLUNAS_DE_TESTE = [
    "testes_passaram",
    "testes_falharam",
    "testes_com_erro",
    "testes_pulados",
    "erros_de_coleta",
    "falhas_novas",
    "testes_sumidos",
    "tempo_s",
]
IDENTIFICACAO = ["repo", "tarefa", "condicao", "agente", "execucao"]
COMO_LIBERAR_O_UNSHARE = "rode `make liberar-unshare`, que pede sudo (protocolo, Seção 24)"
COLUNAS = [*IDENTIFICACAO, *COLUNAS_DE_TESTE, "correcao_humana", "status", "lista_falhas_novas"]


class ErroDeAmbiente(RuntimeError):
    """A suíte rodaria noutra régua que não a da linha de base, e nenhuma linha é gravada."""


# --- linha de base da tarefa -------------------------------------------------


def revisao_da_tarefa(linha_base: Path, tarefa: str) -> str:
    with linha_base.open(newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            if linha["tarefa"] == tarefa:
                return linha["revisao_inicial"]
    raise ErroDeAmbiente(f"a tarefa {tarefa} não está na linha de base: {linha_base}")


def ler_versoes(pasta: Path) -> dict[str, str]:
    linhas = (pasta / "versoes.txt").read_text(encoding="utf-8").splitlines()
    return dict(linha.split(": ", 1) for linha in linhas if ": " in linha)


def falhas_da_linha_de_base(pasta: Path) -> set[str]:
    linhas = (pasta / "falhas.txt").read_text(encoding="utf-8").splitlines()
    return {linha.removeprefix("FALHOU ") for linha in linhas if linha.startswith("FALHOU ")}


def ids_do_junit(junit: Path) -> set[str]:
    return {f"{caso.get('classname')}::{caso.get('name')}" for caso in ET.parse(junit).getroot().iter("testcase")}


def erros_de_coleta(junit: Path) -> int:
    """Módulos de teste que o pytest não conseguiu carregar (`collection failure` no relatório)."""
    return sum(
        1
        for erro in ET.parse(junit).getroot().iter("error")
        if (erro.get("message") or "").startswith("collection failure")
    )


def _sem_editaveis(linhas: list[str]) -> list[str]:
    """Pacotes de um `uv pip freeze`, sem a linha `-e` da cópia, cujo caminho muda a cada execução."""
    return sorted(linha.strip() for linha in linhas if linha.strip() and not linha.startswith(("-e ", "#")))


# --- cópia refeita a partir do diff ------------------------------------------


def refazer_copia(
    origem: str, revisao: str, copia: Path, diff: Path, agents_md: Path | None, correcao: Path | None
) -> None:
    """A cópia de depois da sessão, refeita como a do `scripts/executar.py` (passos 2 a 5).

    A preparação é a mesma da sessão para que o diff aplique sobre a mesma base:
    sem os arquivos de instrução do projeto e, na condição 3, com o `AGENTS.md`
    e o vínculo `CLAUDE.md` no commit inicial. Um diff que não aplica falha alto.
    """
    executar.preparar_copia(origem, revisao, copia)
    executar.limpar_arquivos_de_instrucao(copia)
    if agents_md:
        executar.instalar_agents_md(copia, agents_md)
    executar.commit_inicial(copia)
    for mudanca in (diff, correcao):
        if mudanca and mudanca.exists() and mudanca.read_bytes().strip():
            executar._git("apply", "--binary", "--whitespace=nowarn", str(mudanca.resolve()), cwd=copia)


# --- ambiente de teste -------------------------------------------------------


def variaveis(ambiente: Path) -> dict[str, str]:
    """Variáveis do processo da suíte, com o `bin/` do ambiente na frente e sem o `PYTHONPATH` de quem roda."""
    base = {chave: valor for chave, valor in os.environ.items() if chave not in ("PYTHONPATH", "PYTHONHOME")}
    return {**base, "PATH": f"{ambiente / 'bin'}{os.pathsep}{base.get('PATH', '')}", "VIRTUAL_ENV": str(ambiente)}


def rede_isolada_funciona() -> bool:
    """O `unshare -rn` do comando da suíte roda nesta máquina.

    O Ubuntu 24.04 em diante bloqueia, pelo AppArmor, o espaço de usuário que o
    `unshare -r` cria quando o terminal não tem perfil próprio. Sem essa conferência,
    o `unshare` sai na hora com código 1, e a medida viraria `suite_nao_carregou`.
    """
    try:
        return subprocess.run(["unshare", "-rn", "true"], check=False, capture_output=True).returncode == 0
    except OSError:
        return False


def conferir_rede_isolada(suite: str) -> None:
    if "unshare" in suite and not rede_isolada_funciona():
        raise ErroDeAmbiente(f"o `unshare -rn` da suíte não roda nesta máquina: {COMO_LIBERAR_O_UNSHARE}")


def instalar_copia(ambiente: Path, copia: Path) -> None:
    """Instala a cópia no ambiente, como a linha de base fez, sem rede e sem trocar dependência."""
    comando = ["uv", "pip", "install", "-q", "--offline", "--no-deps", "--no-build-isolation"]
    comando += ["--python", str(ambiente / "bin" / "python"), "-e", str(copia)]
    processo = subprocess.run(comando, check=False, capture_output=True, text=True)
    if processo.returncode != 0:
        raise ErroDeAmbiente(f"a cópia não instalou no ambiente: {processo.stderr.strip()[-500:]}")


def pacotes_do_ambiente(ambiente: Path) -> list[str]:
    comando = ["uv", "pip", "freeze", "--python", str(ambiente / "bin" / "python")]
    return subprocess.run(comando, capture_output=True, text=True, check=True).stdout.splitlines()


def _saida(comando: list[str], pasta: Path, ambiente: Path) -> str:
    processo = subprocess.run(comando, check=False, cwd=pasta, env=variaveis(ambiente), capture_output=True, text=True)
    if processo.returncode != 0:
        raise ErroDeAmbiente(f"`{shlex.join(comando)}` falhou: {processo.stderr.strip()[-500:]}")
    return (processo.stdout + processo.stderr).strip()


def conferir_ambiente(ambiente: Path, copia: Path, pacote: str, linha_base: Path) -> None:
    """Falha alto se a suíte fosse testar outra coisa que não a cópia, ou noutro ambiente.

    O pacote é importado de fora da cópia. De dentro dela, o Python acharia a
    pasta do pacote pelo diretório atual, e a conferência passaria mesmo com
    outra instalação no ambiente.
    """
    arquivo = _saida(["python", "-c", f"import {pacote}; print({pacote}.__file__)"], copia.parent, ambiente)
    if not Path(arquivo).resolve().is_relative_to(copia.resolve()):
        raise ErroDeAmbiente(f"o {pacote} importado vem de {arquivo}, e não da cópia {copia}")
    versoes = ler_versoes(linha_base)
    for nome, comando in (("python", ["python", "--version"]), ("pytest", ["python", "-m", "pytest", "--version"])):
        if (atual := _saida(comando, copia.parent, ambiente)) != versoes[nome]:
            raise ErroDeAmbiente(f"o ambiente tem {atual}, e a linha de base usou {versoes[nome]}")
    esperado = _sem_editaveis((linha_base / "ambiente.txt").read_text(encoding="utf-8").splitlines())
    atual = _sem_editaveis(pacotes_do_ambiente(ambiente))
    if atual != esperado:
        diferenca = sorted(set(atual) ^ set(esperado))
        raise ErroDeAmbiente(f"o ambiente difere do ambiente.txt da linha de base: {diferenca[:10]}")


# --- suíte -------------------------------------------------------------------


def rodar_comando_da_suite(comando: str, copia: Path, ambiente: Path, limite_s: float) -> tuple[int | None, int]:
    """Roda a suíte em grupo de processos próprio e devolve o código de saída (None no corte) e os segundos."""
    inicio = time.monotonic()
    processo = subprocess.Popen(
        comando,
        shell=True,
        cwd=copia,
        env=variaveis(ambiente),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        codigo = processo.wait(timeout=limite_s)
    except subprocess.TimeoutExpired:
        sessao.encerrar_grupo(processo)
        codigo = None
    return codigo, round(time.monotonic() - inicio)


def status_da_suite(codigo: int | None, junit: Path, correcao: bool) -> str:
    """`rodou` quando o pytest terminou os testes (saída 0 ou 1), e `suite_nao_carregou` nos outros casos.

    Os códigos 2 a 5 do pytest são interrupção (um módulo que não importa para
    a coleta inteira), erro interno, erro de uso e nenhum teste coletado.
    """
    if codigo is None:
        return "tempo_esgotado"
    if codigo not in (0, 1) or not junit.exists():
        return "suite_nao_carregou"
    return "rodou_com_correcao" if correcao else "rodou"


def comparar(junit: Path, linha_base: Path) -> dict:
    """Contagens do relatório e o que é novo em relação à linha de base da tarefa."""
    contagem = contar_junit(junit)
    novas = sorted(set(contagem.pop("lista")) - falhas_da_linha_de_base(linha_base))
    sumidos = ids_do_junit(linha_base / "junit.xml") - ids_do_junit(junit)
    return {
        **contagem,
        "erros_de_coleta": erros_de_coleta(junit),
        "falhas_novas": len(novas),
        "testes_sumidos": len(sumidos),
        "lista_falhas_novas": ";".join(novas),
    }


def medir(args: argparse.Namespace, pasta: Path) -> dict:
    """Roda a suíte numa cópia nova dentro de `pasta` e devolve as colunas de teste e o status."""
    linha_base = args.brutos_linha_base / args.tarefa
    copia, junit = pasta / "copia", pasta / "junit.xml"
    suite = ler_versoes(linha_base)["suite"].replace("{junit}", shlex.quote(str(junit)))
    conferir_rede_isolada(suite)
    refazer_copia(args.origem, args.revisao, copia, args.diff, args.agents_md, args.correcao)
    instalar_copia(args.ambiente, copia)
    for passo in PREPARO[args.repo]:
        _saida(passo, copia, args.ambiente)
    conferir_ambiente(args.ambiente, copia, PACOTE[args.repo], linha_base)
    codigo, tempo = rodar_comando_da_suite(suite, copia, args.ambiente, args.limite_min * 60)
    status = status_da_suite(codigo, junit, args.correcao is not None)
    medida = (
        comparar(junit, linha_base) if junit.exists() else dict.fromkeys([*COLUNAS_DE_TESTE, "lista_falhas_novas"], NA)
    )
    return {**medida, "tempo_s": tempo, "status": status}


# --- funcional.csv -----------------------------------------------------------


def gravar_linha(saida: Path, linha: dict) -> None:
    """Acrescenta a linha, uma por implementação.

    Uma segunda linha da mesma execução só entra quando substitui uma
    `suite_nao_carregou` pela medida com a correção humana (protocolo, seção 18).
    """
    linhas = []
    if saida.exists():
        with saida.open(newline="", encoding="utf-8") as arquivo:
            linhas = list(csv.DictReader(arquivo))
    chave = [str(linha[campo]) for campo in IDENTIFICACAO]
    anteriores = [antiga for antiga in linhas if [antiga[campo] for campo in IDENTIFICACAO] == chave]
    if anteriores and not (linha["correcao_humana"] and anteriores[0]["status"] == "suite_nao_carregou"):
        raise SystemExit(f"a execução {'/'.join(chave)} já está em {saida}, com status {anteriores[0]['status']}")
    linhas = [antiga for antiga in linhas if antiga not in anteriores] + [linha]
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linhas)


def correcao_ao_lado(diff: Path) -> Path | None:
    """O `correcao-humana.diff` escrito por uma pessoa ao lado do diff, com o `.txt` que o justifica."""
    correcao = diff.parent / CORRECAO
    if not correcao.exists():
        return None
    if not correcao.with_suffix(".txt").exists():
        raise SystemExit(f"{correcao} existe sem o correcao-humana.txt que diz o que mudou e por quê")
    return correcao


def _relativo(caminho: Path) -> str:
    absoluto = caminho.resolve()
    return absoluto.relative_to(RAIZ).as_posix() if absoluto.is_relative_to(RAIZ) else str(absoluto)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pasta", type=Path, help="pasta da execução, com metadados.json e mudancas.diff")
    parser.add_argument("--diff", type=Path, help="mudancas.diff, quando não se passa --pasta")
    for campo in IDENTIFICACAO:
        parser.add_argument(f"--{campo}", help="quando não se passa --pasta")
    parser.add_argument("--origem", help="clone local do projeto, obrigatório nas condições 2 e 3")
    parser.add_argument("--ambiente", type=Path, help="ambiente virtual da linha de base, por exemplo ~/venvs/teste-a")
    parser.add_argument("--agents-md", type=Path, help="AGENTS.md da condição 3 (padrão: protocolo/agents-md/)")
    parser.add_argument("--base", type=Path, default=Path("/var/tmp/vv-suite"), help="onde nasce a pasta nova")
    parser.add_argument("--linha-base", type=Path, default=RAIZ / "dados/processados/linha-base.csv")
    parser.add_argument("--brutos-linha-base", type=Path, default=BRUTOS / "linha-base")
    parser.add_argument("--limite-min", type=float, default=60.0, help="corte da suíte inteira, em minutos")
    parser.add_argument("--saida", type=Path, default=RAIZ / "dados/processados/funcional.csv")
    return parser


def _identificar(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Preenche a identificação e o diff a partir da pasta da execução, quando ela é dada."""
    if args.pasta:
        metadados = json.loads((args.pasta / "metadados.json").read_text(encoding="utf-8"))
        for campo in IDENTIFICACAO:
            setattr(args, campo, str(metadados[campo]))
        args.diff, args.metadados = args.pasta / "mudancas.diff", metadados
    else:
        args.metadados = {}
    faltando = [f"--{campo}" for campo in ("diff", *IDENTIFICACAO) if not getattr(args, campo)]
    if faltando:
        parser.error(f"sem --pasta, faltam {', '.join(faltando)}")
    # Tentativa inválida fica registrada, mas não entra na medida (protocolo, seção 19).
    if args.metadados.get("valida") is False or validade.PASTA_DAS_INVALIDAS in args.diff.resolve().parts:
        parser.error(f"tentativa inválida não entra no funcional.csv (protocolo, seção 19): {args.diff.parent}")
    if args.condicao not in CONDICOES or args.repo not in PACOTE or not args.tarefa.startswith(f"{args.repo}-"):
        parser.error(f"identificação inválida: {args.repo}/{args.tarefa}/{args.condicao}")


def _validar(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    for nome, caminho in (("--saida", args.saida), ("--base", args.base)):
        if caminho.resolve().is_relative_to(BRUTOS.resolve()):
            parser.error(f"{nome} fica dentro de dados/brutos/, que é imutável: {caminho}")
    if args.condicao == "1":
        return
    if not (args.origem and args.ambiente):
        parser.error(f"a condição {args.condicao} precisa de --origem e --ambiente")
    args.revisao = revisao_da_tarefa(args.linha_base, args.tarefa)
    informada = args.metadados.get("revisao_inicial")
    if informada and informada != args.revisao:
        parser.error(f"a execução partiu de {informada}, e a linha de base de {args.tarefa} é {args.revisao}")
    if args.condicao != "3":
        args.agents_md = None
    elif args.agents_md is None:
        args.agents_md = RAIZ / f"protocolo/agents-md/repositorio-{args.repo}.md"
    esperado = args.metadados.get("sha256_agents_md")
    if args.agents_md and esperado and hashlib.sha256(args.agents_md.read_bytes()).hexdigest() != esperado:
        parser.error(f"{args.agents_md} não é o AGENTS.md da sessão (sha256 {esperado} nos metadados)")
    args.ambiente = args.ambiente.expanduser().absolute()


def main(argv: list[str] | None = None) -> dict:
    parser = construir_parser()
    args = parser.parse_args(argv)
    _identificar(parser, args)
    _validar(parser, args)
    args.correcao = correcao_ao_lado(args.diff)
    linha = {campo: getattr(args, campo) for campo in IDENTIFICACAO}
    linha["correcao_humana"] = _relativo(args.correcao) if args.correcao else ""
    if args.condicao == "1":
        # Sem projeto não há suíte nem o que quebrar (seção 12.4).
        linha.update({**dict.fromkeys(COLUNAS_DE_TESTE, NA), "status": NA, "lista_falhas_novas": NA})
    else:
        args.base.mkdir(parents=True, exist_ok=True)
        pasta = Path(tempfile.mkdtemp(prefix=f"{args.tarefa}-{args.condicao}-", dir=args.base))
        try:
            linha.update(medir(args, pasta))
        finally:
            apagar(pasta)
    gravar_linha(args.saida, linha)
    print(json.dumps(linha, ensure_ascii=False))
    return linha


if __name__ == "__main__":
    main()
