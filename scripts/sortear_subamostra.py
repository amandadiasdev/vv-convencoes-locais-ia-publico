"""Sorteia a subamostra do julgamento humano e a ordem das condições em cada bloco.

Uso, da raiz do repositório:

    python3 scripts/sortear_subamostra.py

Grava dois arquivos (protocolo, seções 4.3 e 17):

- `dados/processados/subamostra.csv`: uma ordem sorteada das 5 execuções de cada
  uma das 48 células. As duas primeiras da ordem formam a subamostra do
  julgamento humano (96 implementações).
- `dados/processados/ordem-blocos.csv`: a ordem das três condições em cada um
  dos 40 blocos de cada agente.

Os dois sorteios usam o mesmo gerador, criado com a semente registrada. A
subamostra é sorteada primeiro e a ordem dos blocos depois, então gerar a ordem
dos blocos deixa a subamostra igual. A ordem das células está escrita à mão,
porque outra ordem de consumo dos números aleatórios daria outro resultado com
a mesma semente. Os CSVs usam quebra de linha LF em qualquer sistema, para que o
`sha256sum` registrado no protocolo se repita.
"""

import csv
import random
from pathlib import Path

SEMENTE = 202602  # escolhida em 14/11/2026 (protocolo, seção 17)
REPOS = {"a": ["a-1", "a-2", "a-3", "a-4"], "b": ["b-1", "b-2", "b-3", "b-4"]}
CONDICOES = ["1", "2", "3"]
# O sorteio de 14/11/2026 previa dois agentes. A lista fica igual, porque outra lista
# mudaria a ordem dos números aleatórios e a semente não repetiria o sorteio registrado.
# A coleta usou só as linhas do `claude-code` (protocolo, Seção 25).
AGENTES = ["antigravity", "claude-code"]
EXECUCOES = [1, 2, 3, 4, 5]
COLUNAS_SUBAMOSTRA = [
    "repo",
    "tarefa",
    "condicao",
    "agente",
    "execucao",
    "ordem_sorteio",
    "subamostra",
]
COLUNAS_BLOCOS = ["agente", "repo", "tarefa", "execucao", "posicao", "condicao"]
SAIDA_SUBAMOSTRA = Path("dados/processados/subamostra.csv")
SAIDA_BLOCOS = Path("dados/processados/ordem-blocos.csv")


def sortear_subamostra(rng: random.Random) -> list[dict]:
    """Uma ordem aleatória das 5 execuções por célula. As 2 primeiras formam a subamostra."""
    linhas = []
    for repo, tarefas in REPOS.items():
        for tarefa in tarefas:
            for condicao in CONDICOES:
                for agente in AGENTES:
                    ordem = rng.sample(EXECUCOES, k=len(EXECUCOES))
                    for posicao, execucao in enumerate(ordem, start=1):
                        linhas.append(
                            {
                                "repo": repo,
                                "tarefa": tarefa,
                                "condicao": condicao,
                                "agente": agente,
                                "execucao": execucao,
                                "ordem_sorteio": posicao,
                                "subamostra": int(posicao <= 2),
                            }
                        )
    return sorted(
        linhas,
        key=lambda linha: (
            linha["repo"],
            linha["tarefa"],
            linha["condicao"],
            linha["agente"],
            linha["execucao"],
        ),
    )


def sortear_blocos(rng: random.Random) -> list[dict]:
    """A ordem das três condições em cada bloco (agente, repositório, tarefa, execução)."""
    linhas = []
    for agente in AGENTES:
        for repo, tarefas in REPOS.items():
            for tarefa in tarefas:
                for execucao in EXECUCOES:
                    ordem = rng.sample(CONDICOES, k=len(CONDICOES))
                    for posicao, condicao in enumerate(ordem, start=1):
                        linhas.append(
                            {
                                "agente": agente,
                                "repo": repo,
                                "tarefa": tarefa,
                                "execucao": execucao,
                                "posicao": posicao,
                                "condicao": condicao,
                            }
                        )
    return linhas


def sortear(semente: int) -> tuple[list[dict], list[dict]]:
    """Os dois sorteios com um só gerador, a subamostra antes dos blocos."""
    rng = random.Random(semente)
    subamostra = sortear_subamostra(rng)
    blocos = sortear_blocos(rng)
    return subamostra, blocos


def gravar(saida: Path, colunas: list[str], linhas: list[dict]) -> None:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def main(raiz: Path = Path("."), semente: int = SEMENTE) -> None:
    subamostra, blocos = sortear(semente)
    gravar(raiz / SAIDA_SUBAMOSTRA, COLUNAS_SUBAMOSTRA, subamostra)
    gravar(raiz / SAIDA_BLOCOS, COLUNAS_BLOCOS, blocos)


if __name__ == "__main__":
    main()
