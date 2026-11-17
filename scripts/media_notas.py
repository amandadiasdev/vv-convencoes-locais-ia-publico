# /// script
# requires-python = ">=3.12"
# ///
"""Média das notas de P1 e P2, no lugar da conciliação (protocolo, Seção 25.4).

Uso:
    python3 scripts/media_notas.py \\
        [--avaliadora-1 dados/processados/humano-avaliador-1.csv] \\
        [--avaliadora-2 dados/processados/humano-avaliador-2.csv] \\
        [--saida dados/processados/humano-conciliado.csv]

Lê as notas originais das duas avaliações (colunas `identificador`, `criterio` e
`nota`) e grava uma linha por par (identificador, critério) com as duas notas e a
média em `nota_final`, que pode valer 0, 0.5, 1, 1.5 ou 2. Um par com `n/a` nas
duas avaliações é critério pré-marcado e fica `n/a`. O `scripts/analise.py` lê a
coluna `nota_final`.

O script para com erro quando os dois arquivos não têm os mesmos pares, quando um
par aparece duas vezes, quando uma nota sai da escala ou quando só uma das
avaliações marcou `n/a`, porque as duas receberam a mesma ficha (Seção 12.5).
"""

import argparse
import csv
from pathlib import Path

NA = "n/a"
NOTAS_VALIDAS = {"0", "1", "2", NA}
COLUNAS = ["identificador", "criterio", "nota_1", "nota_2", "nota_final"]

Notas = dict[tuple[str, str], str]


def ler_notas(caminho: Path) -> Notas:
    """Nota de cada par (identificador, critério), conferindo a escala e a repetição."""
    notas: Notas = {}
    with Path(caminho).open(newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (linha["identificador"].strip(), linha["criterio"].strip())
            nota = linha["nota"].strip().lower()
            if nota not in NOTAS_VALIDAS:
                raise ValueError(f"{caminho}: nota {nota!r} fora da escala em {chave}")
            if chave in notas:
                raise ValueError(f"{caminho}: par repetido {chave}")
            notas[chave] = nota
    return notas


def media(nota_1: str, nota_2: str) -> str:
    """A média das duas notas, escrita sem zeros sobrando (`1`, `1.5`), ou `n/a` nas duas."""
    if NA in (nota_1, nota_2):
        if nota_1 != nota_2:
            raise ValueError(f"só uma avaliação marcou n/a ({nota_1} e {nota_2})")
        return NA
    valor = (int(nota_1) + int(nota_2)) / 2
    return f"{valor:g}"


def combinar(notas_1: Notas, notas_2: Notas) -> list[dict]:
    """Uma linha por par, na ordem de identificador e critério."""
    if notas_1.keys() != notas_2.keys():
        diferentes = sorted(notas_1.keys() ^ notas_2.keys())
        raise ValueError(f"as duas avaliações têm pares diferentes, como {diferentes[:3]}")
    linhas = []
    for chave in sorted(notas_1):
        try:
            final = media(notas_1[chave], notas_2[chave])
        except ValueError as erro:
            raise ValueError(f"{chave}: {erro}") from erro
        linhas.append(dict(zip(COLUNAS, [*chave, notas_1[chave], notas_2[chave], final])))
    return linhas


def gravar(saida: Path, linhas: list[dict]) -> None:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linhas)


def main(argv: list[str] | None = None) -> list[dict]:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--avaliadora-1", type=Path, default=Path("dados/processados/humano-avaliador-1.csv"))
    parser.add_argument("--avaliadora-2", type=Path, default=Path("dados/processados/humano-avaliador-2.csv"))
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/humano-conciliado.csv"))
    args = parser.parse_args(argv)
    linhas = combinar(ler_notas(args.avaliadora_1), ler_notas(args.avaliadora_2))
    gravar(args.saida, linhas)
    print(f"{len(linhas)} pares gravados em {args.saida}")
    return linhas


if __name__ == "__main__":
    main()
