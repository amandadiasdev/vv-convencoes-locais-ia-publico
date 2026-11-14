"""Testes do gerador de enunciados (protocolo, seção 21)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gerar_enunciados as ge

RAIZ = Path(__file__).resolve().parents[2]

TAREFA = """# Tarefa x

## Enunciado entregue ao agente

Texto que não é citado.

> Primeira linha.
> Segunda linha.
>
> - item

## Informações mínimas da condição 1

> Linguagem: Python 3.13.
>
> Não há código existente nesta pasta. Escreva a implementação completa em arquivos Python aqui.

## Critérios de aceitação funcional

- [ ] algo
"""


def test_condicao_1_e_o_enunciado_seguido_das_informacoes_minimas():
    demais, condicao_1 = ge.enunciados(TAREFA)
    assert demais == "Primeira linha.\nSegunda linha.\n\n- item\n"
    assert (
        condicao_1
        == demais
        + "\nLinguagem: Python 3.13.\n\nNão há código existente nesta pasta. Escreva a implementação completa em arquivos Python aqui.\n"
    )


def test_secao_ausente_falha():
    with pytest.raises(ValueError):
        ge.enunciados("# Tarefa\n\n## Enunciado entregue ao agente\n\n> texto\n")


def test_gera_dois_arquivos_por_tarefa(tmp_path):
    tarefas = tmp_path / "tarefas"
    tarefas.mkdir()
    (tarefas / "a-1.md").write_text(TAREFA, encoding="utf-8")
    (tarefas / "TEMPLATE.md").write_text("ignorado", encoding="utf-8")
    linhas = ge.gerar(tarefas, tmp_path / "saida")
    assert sorted(p.name for p in (tmp_path / "saida").iterdir()) == ["a-1-condicao-1.txt", "a-1.txt"]
    assert len(linhas) == 2


def test_as_oito_tarefas_reais_tem_a_frase_da_condicao_1(tmp_path):
    ge.gerar(RAIZ / "protocolo" / "tarefas", tmp_path)
    arquivos = sorted(tmp_path.glob("*-condicao-1.txt"))
    assert len(arquivos) == 8
    for arquivo in arquivos:
        texto = arquivo.read_text(encoding="utf-8")
        assert texto.rstrip().endswith("Escreva a implementação completa em arquivos Python aqui.")
        assert texto.startswith((tmp_path / arquivo.name.replace("-condicao-1", "")).read_text(encoding="utf-8"))
