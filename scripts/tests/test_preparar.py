"""Testes de `scripts/preparar.py`, sem criar ambiente nem chamar a CLI de verdade."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import preparar

RAIZ = Path(__file__).resolve().parents[2]


def test_requisitos_de_b_sem_a_linha_da_copia(tmp_path: Path) -> None:
    texto = preparar.requisitos("b-2", tmp_path).read_text(encoding="utf-8")
    assert "-e " not in texto and "pytest==" in texto
    assert preparar.requisitos("a-3", tmp_path) == preparar.LINHA_BASE / "ambiente-a.txt"


def test_versoes_do_python_vem_da_linha_base() -> None:
    versoes = preparar.versoes_do_python(RAIZ / "dados" / "processados" / "linha-base.csv")
    assert versoes["a-1"] == "3.13.15" and versoes["b-4"] == "3.14.4"


def test_sem_credencial_e_problema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(preparar.shutil, "which", lambda nome: f"/bin/{nome}")
    assert preparar.conferir_agente("claude-code", tmp_path) == [
        f"sem credencial em {tmp_path}/.credentials.json: entre com a sua conta nessa pasta"
    ]
    (tmp_path / ".credentials.json").write_text("{}")
    assert preparar.conferir_agente("claude-code", tmp_path) == []
    assert preparar.conferir_agente("antigravity", None) == []


def test_ambiente_existente_nao_e_recriado(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for nome in ("teste-a", "teste-b-1", "teste-b-2", "teste-b-3", "teste-b-4"):
        (tmp_path / nome / "bin").mkdir(parents=True)
        (tmp_path / nome / "bin" / "python").write_text("")
    monkeypatch.setattr(preparar, "criar_ambiente", lambda *a: pytest.fail("não devia criar"))
    args = preparar.construir_parser().parse_args(["--agente", "claude-code", "--venvs", str(tmp_path)])
    assert preparar.preparar_ambientes(args) == ([], [])


def test_ambiente_que_falta_e_criado_com_o_python_da_tarefa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos = []
    monkeypatch.setattr(preparar, "criar_ambiente", lambda nome, tarefa, python, *a: pedidos.append((nome, python)))
    args = preparar.construir_parser().parse_args(["--agente", "claude-code", "--venvs", str(tmp_path)])
    criados, problemas = preparar.preparar_ambientes(args)
    assert ("teste-a", "3.13.15") in pedidos and ("teste-b-4", "3.14.4") in pedidos
    assert len(criados) == 5 and problemas == []


def test_unshare_bloqueado_e_problema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(preparar, "conferir_clones", lambda args: [])
    monkeypatch.setattr(preparar, "conferir_agente", lambda agente, config: [])
    monkeypatch.setattr(preparar, "pacotes_faltando", lambda: [])
    monkeypatch.setattr(preparar.shutil, "which", lambda nome: f"/bin/{nome}")
    monkeypatch.setattr(preparar.gerar_enunciados, "gerar", lambda tarefas, destino: None)
    monkeypatch.setattr(preparar.rodar_suite, "rede_isolada_funciona", lambda: False)
    problemas = preparar.main(["--agente", "claude-code", "--sem-ambientes", "--enunciados", str(tmp_path)])
    assert len(problemas) == 1 and "make liberar-unshare" in problemas[0]
