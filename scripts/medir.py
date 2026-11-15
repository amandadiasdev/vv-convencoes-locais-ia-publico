"""Mede todas as execuções válidas ainda sem medida, com um comando só (protocolo, Seção 24).

Uso, pelo `Makefile` da raiz (`make medir`, `make medir-piloto`) ou direto:

    python3 scripts/medir.py [--brutos dados/brutos] [--agente claude-code] \\
        [--automatico dados/processados/automatico.csv] [--funcional dados/processados/funcional.csv]

Para cada pasta de execução válida em `--brutos` (as tentativas inválidas ficam de
fora), na ordem do caminho:

1. Se a execução ainda não tem linha no `--automatico`, roda o
   `verificacao_automatica.py` (Ruff, Seção 12.3). A cópia é refeita a partir do
   `mudancas.diff`, e o `pyproject.toml` da revisão inicial é extraído do clone
   para `/var/tmp/vv-config/<tarefa>/`.
2. Se ainda não tem linha no `--funcional`, roda o `rodar_suite.py` (suíte do
   projeto, Seções 12.4 e 18), com o ambiente da linha de base da tarefa
   (`~/venvs/teste-a` no repositório A, `~/venvs/teste-<tarefa>` no B).

Uma execução cujo ambiente não existe fica sem a medida funcional e aparece no
fim, com o comando para criar o ambiente no `README.md`. Uma medida que falha não
para as outras, e o script termina com código 1 quando alguma falhou.
"""

import argparse
import csv
import subprocess
import sys
from pathlib import Path

import rodar_bloco
import validade

RAIZ = Path(__file__).resolve().parents[1]
CONFIGS = Path("/var/tmp/vv-config")
VENVS = Path.home() / "venvs"
CHAVE = ("repo", "tarefa", "condicao", "agente", "execucao")


def execucoes(brutos: Path, agente: str | None) -> list[Path]:
    """Pastas das execuções válidas, sem as tentativas inválidas e sem a linha de base."""
    pastas = []
    for metadados in sorted(brutos.glob("*/*/*/*/*/metadados.json")):
        pasta = metadados.parent
        relativo = pasta.relative_to(brutos).parts
        if relativo[0] == validade.PASTA_DAS_INVALIDAS or relativo[0] not in rodar_bloco.ORIGENS:
            continue
        if agente is None or relativo[3] == agente:
            pastas.append(pasta)
    return pastas


def ja_medidas(arquivo: Path) -> set[tuple[str, ...]]:
    if not arquivo.exists():
        return set()
    with arquivo.open(newline="", encoding="utf-8") as entrada:
        return {tuple(linha[campo] for campo in CHAVE) for linha in csv.DictReader(entrada)}


def config_da_tarefa(origem: Path, revisao: str, tarefa: str, configs: Path) -> Path:
    """O `pyproject.toml` da revisão inicial, extraído uma vez por tarefa."""
    destino = configs / tarefa / "pyproject.toml"
    if not destino.exists():
        conteudo = subprocess.run(
            ["git", "-C", str(origem), "show", f"{revisao}:pyproject.toml"], check=True, capture_output=True
        ).stdout
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)
    return destino


def ambiente_da_tarefa(repo: str, tarefa: str, venvs: Path) -> Path:
    return venvs / ("teste-a" if repo == "a" else f"teste-{tarefa}")


def comando_automatico(pasta: Path, chave: tuple[str, ...], args: argparse.Namespace) -> list[str]:
    repo, tarefa, condicao, agente, execucao = chave
    origem = args.origens[repo]
    revisao = rodar_bloco.revisao_da_tarefa(args.tarefas, tarefa)
    comando = [sys.executable, str(RAIZ / "scripts" / "verificacao_automatica.py")]
    comando += ["--diff", str(pasta / "mudancas.diff"), "--repo", repo, "--tarefa", tarefa, "--condicao", condicao]
    comando += ["--agente", agente, "--execucao", execucao, "--saida", str(args.automatico)]
    comando += ["--config", str(config_da_tarefa(origem, revisao, tarefa, args.configs))]
    comando += ["--linha-base", str(args.linha_base)]
    if condicao != "1":
        comando += ["--origem", str(origem), "--revisao-inicial", revisao]
    if condicao == "3":
        comando += ["--agents-md", str(args.agents_md / f"repositorio-{repo}.md")]
    return comando


def comando_funcional(pasta: Path, chave: tuple[str, ...], args: argparse.Namespace) -> list[str]:
    repo, tarefa, condicao = chave[:3]
    comando = [sys.executable, str(RAIZ / "scripts" / "rodar_suite.py"), "--pasta", str(pasta)]
    comando += ["--saida", str(args.funcional), "--linha-base", str(args.linha_base)]
    comando += ["--brutos-linha-base", str(args.brutos_linha_base)]
    if condicao == "3":
        comando += ["--agents-md", str(args.agents_md / f"repositorio-{repo}.md")]
    if condicao != "1":
        comando += [
            "--origem",
            str(args.origens[repo]),
            "--ambiente",
            str(ambiente_da_tarefa(repo, tarefa, args.venvs)),
        ]
    return comando


def rodar(comando: list[str]) -> bool:
    return subprocess.run(comando, cwd=RAIZ, check=False).returncode == 0


def medir_execucao(pasta: Path, args: argparse.Namespace, feitas: dict[str, set], relato: dict[str, list]) -> None:
    chave = pasta.relative_to(args.brutos).parts
    nome = "/".join(chave)
    if chave not in feitas["automatico"]:
        relato["automatico" if rodar(comando_automatico(pasta, chave, args)) else "falhas"].append(nome)
    if chave in feitas["funcional"]:
        return
    if chave[2] != "1" and not ambiente_da_tarefa(chave[0], chave[1], args.venvs).is_dir():
        relato["sem_ambiente"].append(nome)
        return
    relato["funcional" if rodar(comando_funcional(pasta, chave, args)) else "falhas"].append(nome)


def medir_regras(pastas: list[Path], args: argparse.Namespace, relato: dict[str, list]) -> None:
    """Regras do `AGENTS.md` exploratório (`scripts/verificar_regras.py`), só com `--regras`."""
    feitas = ja_medidas(args.regras)
    for pasta in pastas:
        chave = pasta.relative_to(args.brutos).parts
        if chave in feitas:
            continue
        repo, tarefa, condicao = chave[:3]
        comando = [sys.executable, str(RAIZ / "scripts" / "verificar_regras.py"), "--pasta", str(pasta)]
        comando += ["--saida", str(args.regras)]
        if condicao != "1":
            comando += ["--origem", str(args.origens[repo])]
            comando += ["--revisao-inicial", rodar_bloco.revisao_da_tarefa(args.tarefas, tarefa)]
        if condicao == "3":
            comando += ["--agents-md", str(args.agents_md / f"repositorio-{repo}.md")]
        relato["regras" if rodar(comando) else "falhas"].append("/".join(chave))


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--brutos", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--agente", choices=("claude-code", "antigravity"), help="sem ela, os dois agentes")
    parser.add_argument("--automatico", type=Path, default=RAIZ / "dados" / "processados" / "automatico.csv")
    parser.add_argument("--funcional", type=Path, default=RAIZ / "dados" / "processados" / "funcional.csv")
    parser.add_argument("--origem-a", type=Path, default=rodar_bloco.ORIGENS["a"], help="clone do filesystem_spec")
    parser.add_argument("--origem-b", type=Path, default=rodar_bloco.ORIGENS["b"], help="clone do novelWriter")
    parser.add_argument("--tarefas", type=Path, default=RAIZ / "protocolo" / "tarefas")
    parser.add_argument("--venvs", type=Path, default=VENVS, help="pasta dos ambientes teste-a e teste-b-<n>")
    parser.add_argument("--configs", type=Path, default=CONFIGS, help="onde guardar o pyproject.toml de cada tarefa")
    parser.add_argument("--linha-base", type=Path, default=RAIZ / "dados" / "processados" / "linha-base.csv")
    parser.add_argument("--brutos-linha-base", type=Path, default=RAIZ / "dados" / "brutos" / "linha-base")
    parser.add_argument(
        "--agents-md", type=Path, default=rodar_bloco.AGENTS_MD, help="pasta dos AGENTS.md da condição 3"
    )
    parser.add_argument("--regras", type=Path, help="CSV das regras do AGENTS.md exploratório; sem ela, não mede")
    return parser


def main(argv: list[str] | None = None) -> dict[str, list]:
    args = construir_parser().parse_args(argv)
    args.brutos = args.brutos.resolve()
    args.automatico, args.funcional = args.automatico.resolve(), args.funcional.resolve()
    args.origens = {"a": args.origem_a.resolve(), "b": args.origem_b.resolve()}
    args.linha_base, args.brutos_linha_base = args.linha_base.resolve(), args.brutos_linha_base.resolve()
    args.agents_md = args.agents_md.resolve()
    feitas = {"automatico": ja_medidas(args.automatico), "funcional": ja_medidas(args.funcional)}
    relato: dict[str, list] = {"automatico": [], "funcional": [], "regras": [], "sem_ambiente": [], "falhas": []}
    pastas = execucoes(args.brutos, args.agente)
    for pasta in pastas:
        medir_execucao(pasta, args, feitas, relato)
    if args.regras:
        args.regras = args.regras.resolve()
        medir_regras(pastas, args, relato)
    novas = f"{len(relato['automatico'])} no Ruff, {len(relato['funcional'])} na suíte"
    print(f"\nMedidas novas: {novas}, {len(relato['regras'])} nas regras.")
    for nome in relato["sem_ambiente"]:
        print(f"Sem ambiente da linha de base, suíte não medida: {nome} (veja o README, seção da correção funcional)")
    for nome in relato["falhas"]:
        print(f"FALHOU: {nome}")
    return relato


if __name__ == "__main__":
    sys.exit(1 if main()["falhas"] else 0)
