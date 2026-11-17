"""Testes de `scripts/media_notas.py`."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import media_notas


def escrever(caminho: Path, linhas: list[tuple[str, str, str]]) -> Path:
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["identificador", "criterio", "nota"])
        escritor.writerows(linhas)
    return caminho


@pytest.mark.parametrize(
    ("nota_1", "nota_2", "esperado"),
    [
        ("0", "0", "0"),
        ("0", "1", "0.5"),
        ("1", "1", "1"),
        ("1", "2", "1.5"),
        ("0", "2", "1"),
        ("n/a", "n/a", "n/a"),
    ],
)
def test_media_de_cada_par_da_escala(nota_1, nota_2, esperado):
    assert media_notas.media(nota_1, nota_2) == esperado


def test_media_recusa_n_a_de_um_lado_so():
    with pytest.raises(ValueError, match="só uma avaliação"):
        media_notas.media("n/a", "2")


def test_main_grava_as_duas_notas_e_a_media(tmp_path):
    um = escrever(
        tmp_path / "1.csv",
        [("b", "Nomenclatura", "2"), ("a", "Nomenclatura", "0"), ("a", "Teste", "n/a")],
    )
    dois = escrever(
        tmp_path / "2.csv",
        [("a", "Nomenclatura", "1"), ("a", "Teste", "n/a"), ("b", "Nomenclatura", "2")],
    )
    saida = tmp_path / "conciliado.csv"
    media_notas.main(
        ["--avaliadora-1", str(um), "--avaliadora-2", str(dois), "--saida", str(saida)]
    )
    with saida.open(newline="", encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert [
        (l["identificador"], l["criterio"], l["nota_1"], l["nota_2"], l["nota_final"])
        for l in linhas
    ] == [
        ("a", "Nomenclatura", "0", "1", "0.5"),
        ("a", "Teste", "n/a", "n/a", "n/a"),
        ("b", "Nomenclatura", "2", "2", "2"),
    ]


def test_combinar_recusa_pares_diferentes():
    with pytest.raises(ValueError, match="pares diferentes"):
        media_notas.combinar({("a", "X"): "2"}, {("b", "X"): "2"})


def test_ler_notas_recusa_par_repetido_e_nota_fora_da_escala(tmp_path):
    with pytest.raises(ValueError, match="par repetido"):
        media_notas.ler_notas(
            escrever(tmp_path / "r.csv", [("a", "X", "2"), ("a", "X", "1")])
        )
    with pytest.raises(ValueError, match="fora da escala"):
        media_notas.ler_notas(escrever(tmp_path / "e.csv", [("a", "X", "3")]))
