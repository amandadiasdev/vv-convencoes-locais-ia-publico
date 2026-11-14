"""Testes de `scripts/sortear_subamostra.py` (protocolo, seções 4.3 e 17)."""

import collections
import csv
import hashlib
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sortear_subamostra as ss  # noqa: E402


def ler(caminho: Path) -> list[dict]:
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_mesma_semente_gera_os_mesmos_arquivos(tmp_path: Path) -> None:
    ss.main(tmp_path / "primeira")
    ss.main(tmp_path / "segunda")
    for saida in (ss.SAIDA_SUBAMOSTRA, ss.SAIDA_BLOCOS):
        assert sha256(tmp_path / "primeira" / saida) == sha256(
            tmp_path / "segunda" / saida
        )


def test_outra_semente_gera_outra_subamostra() -> None:
    assert ss.sortear(ss.SEMENTE)[0] != ss.sortear(ss.SEMENTE + 1)[0]


def test_subamostra_tem_240_linhas_e_2_por_celula(tmp_path: Path) -> None:
    ss.main(tmp_path)
    linhas = ler(tmp_path / ss.SAIDA_SUBAMOSTRA)
    assert len(linhas) == 240
    sorteadas = collections.Counter(
        (x["repo"], x["tarefa"], x["condicao"], x["agente"])
        for x in linhas
        if x["subamostra"] == "1"
    )
    assert len(sorteadas) == 48
    assert set(sorteadas.values()) == {2}
    assert sum(sorteadas.values()) == 96


def test_cada_celula_tem_uma_ordem_completa_das_5_execucoes(tmp_path: Path) -> None:
    ss.main(tmp_path)
    ordens = collections.defaultdict(dict)
    for x in ler(tmp_path / ss.SAIDA_SUBAMOSTRA):
        celula = (x["repo"], x["tarefa"], x["condicao"], x["agente"])
        ordens[celula][int(x["ordem_sorteio"])] = int(x["execucao"])
        assert x["subamostra"] == str(int(int(x["ordem_sorteio"]) <= 2))
    for ordem in ordens.values():
        assert sorted(ordem) == [1, 2, 3, 4, 5]
        assert sorted(ordem.values()) == ss.EXECUCOES


def test_ordem_dos_blocos_tem_80_blocos_com_as_tres_condicoes(tmp_path: Path) -> None:
    ss.main(tmp_path)
    linhas = ler(tmp_path / ss.SAIDA_BLOCOS)
    assert list(linhas[0]) == ss.COLUNAS_BLOCOS
    assert len(linhas) == 240
    blocos = collections.defaultdict(dict)
    for x in linhas:
        bloco = (x["agente"], x["repo"], x["tarefa"], x["execucao"])
        blocos[bloco][int(x["posicao"])] = x["condicao"]
    assert len(blocos) == 80
    for agente in ss.AGENTES:
        assert sum(1 for bloco in blocos if bloco[0] == agente) == 40
    for ordem in blocos.values():
        assert sorted(ordem) == [1, 2, 3]
        assert sorted(ordem.values()) == ss.CONDICOES


def test_gerar_a_ordem_dos_blocos_nao_muda_a_subamostra() -> None:
    sozinha = ss.sortear_subamostra(random.Random(ss.SEMENTE))
    com_blocos, _ = ss.sortear(ss.SEMENTE)
    assert sozinha == com_blocos


def test_csv_usa_quebra_de_linha_lf(tmp_path: Path) -> None:
    ss.main(tmp_path)
    for saida in (ss.SAIDA_SUBAMOSTRA, ss.SAIDA_BLOCOS):
        assert b"\r" not in (tmp_path / saida).read_bytes()
