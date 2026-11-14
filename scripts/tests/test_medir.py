"""Testes de `scripts/medir.py`, sem rodar o Ruff nem a suíte de verdade."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import medir

CABECALHO = "repo,tarefa,condicao,agente,execucao,status\n"


def execucao(brutos: Path, *partes: str) -> Path:
    pasta = brutos.joinpath(*partes)
    pasta.mkdir(parents=True)
    (pasta / "metadados.json").write_text("{}")
    return pasta


@pytest.fixture
def estudo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    brutos = tmp_path / "brutos"
    execucao(brutos, "a", "a-1", "1", "claude-code", "1")
    execucao(brutos, "a", "a-1", "2", "claude-code", "1")
    execucao(brutos, "b", "b-2", "3", "antigravity", "1")
    execucao(brutos, "tentativas-invalidas", "a", "a-1", "1", "claude-code")
    (brutos / "linha-base" / "a" / "x" / "y" / "z").mkdir(parents=True)
    venvs = tmp_path / "venvs"
    (venvs / "teste-a").mkdir(parents=True)
    rodados: list[list[str]] = []
    monkeypatch.setattr(medir, "rodar", lambda comando: rodados.append(comando) or True)
    monkeypatch.setattr(medir, "config_da_tarefa", lambda origem, revisao, tarefa, configs: configs / tarefa)
    monkeypatch.setattr(medir.rodar_bloco, "revisao_da_tarefa", lambda tarefas, tarefa: "abc123")
    argv = ["--brutos", str(brutos), "--automatico", str(tmp_path / "auto.csv")]
    argv += ["--funcional", str(tmp_path / "func.csv"), "--venvs", str(venvs)]
    return {"brutos": brutos, "argv": argv, "rodados": rodados, "tmp": tmp_path}


def test_lista_so_execucoes_validas(estudo: dict) -> None:
    nomes = ["/".join(p.relative_to(estudo["brutos"]).parts) for p in medir.execucoes(estudo["brutos"], None)]
    assert nomes == ["a/a-1/1/claude-code/1", "a/a-1/2/claude-code/1", "b/b-2/3/antigravity/1"]
    assert len(medir.execucoes(estudo["brutos"], "claude-code")) == 2


def test_mede_ruff_e_suite_e_avisa_ambiente_que_falta(estudo: dict) -> None:
    relato = medir.main(estudo["argv"])
    assert relato["automatico"] == ["a/a-1/1/claude-code/1", "a/a-1/2/claude-code/1", "b/b-2/3/antigravity/1"]
    assert relato["funcional"] == ["a/a-1/1/claude-code/1", "a/a-1/2/claude-code/1"]
    assert relato["sem_ambiente"] == ["b/b-2/3/antigravity/1"]
    suite_c2 = [c for c in estudo["rodados"] if c[1].endswith("rodar_suite.py")][1]
    assert suite_c2[suite_c2.index("--ambiente") + 1].endswith("venvs/teste-a")
    ruff_c1 = estudo["rodados"][0]
    assert "--origem" not in ruff_c1 and ruff_c1[ruff_c1.index("--condicao") + 1] == "1"


def test_execucao_ja_medida_nao_roda_de_novo(estudo: dict) -> None:
    (estudo["tmp"] / "auto.csv").write_text(CABECALHO + "a,a-1,1,claude-code,1,x\n")
    (estudo["tmp"] / "func.csv").write_text(CABECALHO + "a,a-1,1,claude-code,1,n/a\n")
    relato = medir.main(estudo["argv"] + ["--agente", "claude-code"])
    assert relato["automatico"] == ["a/a-1/2/claude-code/1"] and relato["funcional"] == ["a/a-1/2/claude-code/1"]


def test_medida_que_falha_nao_para_as_outras(estudo: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(medir, "rodar", lambda comando: estudo["rodados"].append(comando) or False)
    relato = medir.main(estudo["argv"] + ["--agente", "claude-code"])
    assert len(relato["falhas"]) == 4 and len(estudo["rodados"]) == 4
