# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "numpy==2.3.5",
#     "scikit-learn==1.7.2",
# ]
# ///
"""Concordância entre as avaliadoras X e Y, antes da conciliação (issue #20).

Uso:
    uv run scripts/concordancia.py \\
        [--avaliadora-x dados/processados/humano-avaliador-1.csv] \\
        [--avaliadora-y dados/processados/humano-avaliador-2.csv] \\
        [--saida dados/processados/concordancia.csv]

Lê as notas originais das duas avaliações (colunas `identificador`, `criterio` e
`nota`) e calcula, por critério e no conjunto (linha `geral`), o kappa de Cohen
com pesos lineares (`weights="linear"`, escala 0, 1 e 2), como pede a Seção 7 do
protocolo. A taxa de divergências é a fração de pares com notas diferentes.

Um par em que uma avaliação deu nota e a outra marcou `n/a` sai do kappa e é
contado em `n_na_divergente` (Seção 8.10). Um par com `n/a` nas duas é um
critério pré-marcado e não entra em conta nenhuma.

A coluna `leitura` aplica os limiares da Seção 16. Abaixo de 0,667 o critério é
descartado da análise, de 0,667 a 0,8 sustenta só conclusões provisórias e acima
de 0,8 é confiável. Quando as duas avaliações dão a mesma nota a todos os pares,
o acaso já explica toda a concordância e o kappa fica indefinido. A tabela
escreve "indefinido" e o motivo.
"""

import argparse
import csv
import math
import warnings
from collections import defaultdict
from pathlib import Path

from sklearn.metrics import cohen_kappa_score

NA = "n/a"
ESCALA = [0, 1, 2]
NOTAS_VALIDAS = {"0", "1", "2", NA}
GERAL = "geral"
LIMIAR_DESCARTE = 0.667
LIMIAR_CONFIAVEL = 0.8
INDEFINIDO = "indefinido"
COLUNAS = ["criterio", "n_pares", "kappa_linear", "taxa_divergencia", "n_na_divergente", "leitura", "motivo"]

Pares = dict[str, list[tuple[int, int]]]


def ler_notas(caminho: Path) -> dict[tuple[str, str], str]:
    """Nota de cada par (identificador, critério), conferindo a escala e a repetição de pares."""
    notas: dict[tuple[str, str], str] = {}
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


def parear(notas_x: dict, notas_y: dict) -> tuple[Pares, dict[str, int]]:
    """Pares de notas numéricas por critério e a contagem de `n/a` contra nota."""
    if notas_x.keys() != notas_y.keys():
        raise ValueError("as duas avaliações precisam ter os mesmos pares (identificador, critério)")
    pares: Pares = defaultdict(list)
    na_divergente: dict[str, int] = defaultdict(int)
    for (identificador, criterio), nota_x in sorted(notas_x.items()):
        nota_y = notas_y[(identificador, criterio)]
        if NA in (nota_x, nota_y):
            na_divergente[criterio] += nota_x != nota_y
            continue
        pares[criterio].append((int(nota_x), int(nota_y)))
    return dict(pares), dict(na_divergente)


def kappa_linear(pares: list[tuple[int, int]]) -> float:
    """Kappa de Cohen com pesos lineares na escala 0 a 2, ou `nan` quando é indefinido."""
    if not pares:
        return math.nan
    notas_x, notas_y = zip(*pares, strict=True)
    with warnings.catch_warnings():
        # A divisão por zero do kappa indefinido vira `nan`, e a tabela diz o motivo.
        warnings.simplefilter("ignore", RuntimeWarning)
        return float(cohen_kappa_score(notas_x, notas_y, labels=ESCALA, weights="linear"))


def leitura_do_kappa(kappa: float, n_pares: int) -> tuple[str, str]:
    """Leitura da Seção 16 e, quando o kappa é indefinido, o motivo."""
    if n_pares == 0:
        return INDEFINIDO, "nenhum par com nota nas duas avaliações"
    if math.isnan(kappa):
        return INDEFINIDO, "as duas avaliações deram a mesma nota a todos os pares"
    if kappa < LIMIAR_DESCARTE:
        return "descartado", ""
    if kappa <= LIMIAR_CONFIAVEL:
        return "provisorio", ""
    return "confiavel", ""


def linha_do_criterio(criterio: str, pares: list[tuple[int, int]], n_na: int) -> dict:
    """Uma linha do `concordancia.csv`."""
    kappa = kappa_linear(pares)
    leitura, motivo = leitura_do_kappa(kappa, len(pares))
    divergencia = sum(x != y for x, y in pares) / len(pares) if pares else math.nan
    return {
        "criterio": criterio,
        "n_pares": len(pares),
        "kappa_linear": INDEFINIDO if math.isnan(kappa) else f"{kappa:.4f}",
        "taxa_divergencia": NA if math.isnan(divergencia) else f"{divergencia:.4f}",
        "n_na_divergente": n_na,
        "leitura": leitura,
        "motivo": motivo,
    }


def concordancia(notas_x: dict, notas_y: dict) -> list[dict]:
    """Linhas por critério, em ordem alfabética, e a linha `geral` no fim."""
    pares, na_divergente = parear(notas_x, notas_y)
    criterios = sorted(set(pares) | set(na_divergente))
    linhas = [linha_do_criterio(c, pares.get(c, []), na_divergente.get(c, 0)) for c in criterios]
    todos = [par for c in criterios for par in pares.get(c, [])]
    linhas.append(linha_do_criterio(GERAL, todos, sum(na_divergente.values())))
    return linhas


def gravar(saida: Path, linhas: list[dict]) -> None:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linhas)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--avaliadora-x", type=Path, default=Path("dados/processados/humano-avaliador-1.csv"))
    parser.add_argument("--avaliadora-y", type=Path, default=Path("dados/processados/humano-avaliador-2.csv"))
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/concordancia.csv"))
    args = parser.parse_args(argv)
    linhas = concordancia(ler_notas(args.avaliadora_x), ler_notas(args.avaliadora_y))
    gravar(args.saida, linhas)
    print("Kappa de Cohen com pesos lineares (weights='linear'), notas originais de X e Y")
    for linha in linhas:
        print(linha["criterio"], linha["n_pares"], linha["kappa_linear"], linha["taxa_divergencia"], linha["leitura"])


if __name__ == "__main__":
    main()
