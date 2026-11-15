"""Testes de `scripts/gerar_enunciados.py`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gerar_enunciados as ge

TAREFA = """# Tarefa x-1

## Enunciado entregue ao agente

> Primeira linha
> segunda linha.

## Informações mínimas da condição 1

> Linguagem: Python.
>
> Não há código existente nesta pasta.

## Critérios de aceitação funcional

- [ ] algo
"""


def test_condicao_1_traz_o_enunciado_e_as_informacoes_minimas(tmp_path: Path) -> None:
    tarefas = tmp_path / "tarefas"
    tarefas.mkdir()
    (tarefas / "a-9.md").write_text(TAREFA.replace("\n", "\r\n"), encoding="utf-8")
    resumos = ge.gerar(tmp_path / "saida", tarefas)
    assert set(resumos) == {"a-9.txt", "a-9-condicao-1.txt"}
    assert (tmp_path / "saida" / "a-9.txt").read_bytes() == b"Primeira linha\nsegunda linha.\n"
    assert (tmp_path / "saida" / "a-9-condicao-1.txt").read_text(encoding="utf-8") == (
        "Primeira linha\nsegunda linha.\n\nLinguagem: Python.\n\nNão há código existente nesta pasta.\n"
    )


def test_todas_as_tarefas_reais_dizem_que_nao_ha_codigo_na_condicao_1(tmp_path: Path) -> None:
    ge.gerar(tmp_path)
    arquivos = sorted(tmp_path.glob("*-condicao-1.txt"))
    assert len(arquivos) == 8
    for arquivo in arquivos:
        assert "Não há código existente nesta pasta." in arquivo.read_text(encoding="utf-8"), arquivo
