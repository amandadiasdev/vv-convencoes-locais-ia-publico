"""Confere e prepara a máquina antes da coleta (protocolo, Seção 24).

Uso, pelo `Makefile` da raiz (`make preparar`, que `make tudo` também chama):

    python3 scripts/preparar.py --agente claude-code [--venvs ~/venvs] [--sem-ambientes]

Confere, nesta ordem, e para no fim com código 1 se algum item falhou:

1. Os clones dos dois projetos e a revisão inicial de cada uma das oito tarefas.
2. A CLI do agente (`claude` ou `agy`) e, no Claude Code, a credencial em
   `~/vv-config/claude/.credentials.json`.
3. O `uv`, os pacotes do sistema que a suíte de B pede (linha de base, README)
   e o `unshare -rn` que corta a rede da suíte.
4. Os ambientes da linha de base, criados quando faltam. O `teste-a` usa o
   `ambiente-a.txt`, e cada `teste-b-<n>` usa o `ambiente.txt` da tarefa, sem a
   linha `-e` da cópia. A versão do Python sai de `dados/processados/linha-base.csv`.
5. Os enunciados em `/var/tmp/vv-enunciados/`, gerados de novo.

Nada aqui gasta cota. Os pacotes do sistema não são instalados, porque pedem
`sudo`, e o script mostra o comando para instalar.
"""

import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path

import gerar_enunciados
import rodar_bloco
import rodar_suite
import terminal

RAIZ = Path(__file__).resolve().parents[1]
LINHA_BASE = RAIZ / "dados" / "brutos" / "linha-base"
PACOTES_DO_SISTEMA = (
    "git",
    "qttools5-dev-tools",
    "libenchant-2-2",
    "hunspell-en-us",
    "libegl1",
    "libgl1",
    "libxkbcommon0",
    "libfontconfig1",
    "libdbus-1-3",
    "libglib2.0-0t64",
)
CLI = {"claude-code": "claude", "antigravity": "agy"}


def versoes_do_python(csv_da_linha_base: Path) -> dict[str, str]:
    with csv_da_linha_base.open(newline="", encoding="utf-8") as arquivo:
        return {linha["tarefa"]: linha["versao_python"] for linha in csv.DictReader(arquivo)}


def tarefas(pasta: Path) -> list[str]:
    return sorted(arquivo.stem for arquivo in pasta.glob("[ab]-[0-9].md"))


def conferir_clones(args: argparse.Namespace) -> list[str]:
    problemas = []
    for tarefa in tarefas(args.tarefas):
        origem = args.origens[tarefa[0]]
        revisao = rodar_bloco.revisao_da_tarefa(args.tarefas, tarefa)
        comando = ["git", "-C", str(origem), "cat-file", "-e", f"{revisao}^{{commit}}"]
        if subprocess.run(comando, check=False, capture_output=True).returncode != 0:
            problemas.append(f"{tarefa}: a revisão {revisao[:12]} não está em {origem}")
    return problemas


def conferir_agente(agente: str, config_claude: Path | None) -> list[str]:
    problemas = []
    if not shutil.which(CLI[agente]):
        problemas.append(f"a CLI `{CLI[agente]}` não está no PATH")
    if agente == "claude-code" and not (config_claude and (config_claude / ".credentials.json").is_file()):
        problemas.append(f"sem credencial em {config_claude}/.credentials.json: entre com a sua conta nessa pasta")
    return problemas


def pacotes_faltando() -> list[str]:
    if not shutil.which("dpkg-query"):
        return []
    faltam = []
    for pacote in PACOTES_DO_SISTEMA:
        saida = subprocess.run(["dpkg-query", "-W", "-f=${Status}", pacote], check=False, capture_output=True)
        if b"install ok installed" not in saida.stdout:
            faltam.append(pacote)
    return faltam


def requisitos(tarefa: str, pasta_temporaria: Path) -> Path:
    """O arquivo de pacotes do ambiente, sem a linha `-e` da cópia nas tarefas B."""
    if tarefa.startswith("a"):
        return LINHA_BASE / "ambiente-a.txt"
    linhas = (LINHA_BASE / tarefa / "ambiente.txt").read_text(encoding="utf-8").splitlines()
    destino = pasta_temporaria / f"requisitos-{tarefa}.txt"
    destino.write_text("\n".join(linha for linha in linhas if not linha.startswith("-e ")) + "\n", encoding="utf-8")
    return destino


def criar_ambiente(nome: str, tarefa: str, python: str, venvs: Path, pasta_temporaria: Path) -> str | None:
    """Cria o ambiente com o `uv`, ou devolve o problema."""
    destino = venvs / nome
    passos = [
        ["uv", "venv", "--python", python, str(destino)],
        [
            "uv",
            "pip",
            "install",
            "--python",
            str(destino / "bin" / "python"),
            "-r",
            str(requisitos(tarefa, pasta_temporaria)),
        ],
    ]
    for passo in passos:
        if subprocess.run(passo, check=False).returncode != 0:
            shutil.rmtree(destino, ignore_errors=True)
            return f"falhou ao criar {destino}: `{' '.join(passo)}`"
    return None


def preparar_ambientes(args: argparse.Namespace) -> tuple[list[str], list[str]]:
    """Cria os ambientes que faltam e devolve os criados e os problemas."""
    versoes = versoes_do_python(args.linha_base)
    pedidos = {"teste-a": "a-1"} | {f"teste-{t}": t for t in tarefas(args.tarefas) if t.startswith("b")}
    criados, problemas = [], []
    pasta_temporaria = Path("/var/tmp")
    for nome, tarefa in pedidos.items():
        if (args.venvs / nome / "bin" / "python").exists():
            continue
        problema = criar_ambiente(nome, tarefa, versoes[tarefa], args.venvs, pasta_temporaria)
        if problema:
            problemas.append(problema)
        else:
            criados.append(nome)
    return criados, problemas


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agente", required=True, choices=tuple(CLI))
    parser.add_argument("--venvs", type=Path, default=Path.home() / "venvs")
    parser.add_argument("--sem-ambientes", action="store_true", help="não confere nem cria os ambientes da suíte")
    parser.add_argument("--origem-a", type=Path, default=rodar_bloco.ORIGENS["a"])
    parser.add_argument("--origem-b", type=Path, default=rodar_bloco.ORIGENS["b"])
    parser.add_argument("--config-claude", type=Path, default=rodar_bloco.CONFIG_CLAUDE)
    parser.add_argument("--tarefas", type=Path, default=RAIZ / "protocolo" / "tarefas")
    parser.add_argument("--linha-base", type=Path, default=RAIZ / "dados" / "processados" / "linha-base.csv")
    parser.add_argument("--enunciados", type=Path, default=rodar_bloco.situacao_coleta.ENUNCIADOS)
    return parser


def main(argv: list[str] | None = None) -> list[str]:
    args = construir_parser().parse_args(argv)
    args.origens = {"a": args.origem_a, "b": args.origem_b}
    pintar = terminal.Pintor(terminal.cores_ligadas(False))
    problemas = conferir_clones(args) + conferir_agente(args.agente, args.config_claude)
    if not shutil.which("uv"):
        problemas.append("o `uv` não está no PATH (https://docs.astral.sh/uv/)")
    faltam = pacotes_faltando()
    if faltam:
        problemas.append(f"pacotes do sistema que a suíte de B pede: sudo apt install {' '.join(faltam)}")
    if not rodar_suite.rede_isolada_funciona():
        problemas.append(f"o `unshare -rn` da suíte não roda nesta máquina: {rodar_suite.COMO_LIBERAR_O_UNSHARE}")
    criados: list[str] = []
    if not args.sem_ambientes and shutil.which("uv"):
        criados, falhas = preparar_ambientes(args)
        problemas += falhas
    gerar_enunciados.gerar(args.tarefas, args.enunciados)
    print(terminal.faixa())
    print(pintar(" PREPARAÇÃO DA MÁQUINA", "negrito"))
    print(terminal.faixa())
    print(f" Ambientes criados agora: {', '.join(criados) or 'nenhum'}")
    print(f" Enunciados: {args.enunciados}")
    for problema in problemas:
        print(pintar(f" PROBLEMA: {problema}", "vermelho"))
    print(pintar(" Tudo pronto." if not problemas else " Corrija os problemas e rode de novo.", "negrito"))
    print(terminal.faixa())
    return problemas


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
