"""Testes de `scripts/sobras.py` com pastas falsas no lugar de `/tmp` e `/var/tmp`."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sobras
import test_executar as te

# O clone de origem, o enunciado e as pastas da execução, montados como nos testes do `executar.py`.
projeto = te.projeto


@pytest.fixture
def raizes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    pastas = (tmp_path / "tmp", tmp_path / "var-tmp")
    for pasta in pastas:
        pasta.mkdir()
    monkeypatch.setattr(sobras, "RAIZES_TEMPORARIAS", pastas)
    return pastas


@pytest.mark.parametrize(
    ("texto", "casa"),
    [
        ("python3 -m venv /tmp/venv", True),
        ("/tmp/venv/bin/pip install -e .", True),
        ("cd '/tmp/venv' && ls", True),
        ('{"file_path": "/tmp/venv"}', True),
        ("python3 -m venv /tmp/venv2", False),
        ("ls /var/tmp/venv", False),
        ("ls /tmp/venv.bak", False),
    ],
)
def test_citada_casa_o_caminho_inteiro(texto: str, casa: bool) -> None:
    assert sobras.citada(Path("/tmp/venv"), [texto]) is casa


def test_textos_vem_dos_argumentos_e_nao_da_saida_das_ferramentas() -> None:
    objetos = [
        {"type": "tool_use", "name": "Write", "input": {"file_path": "/tmp/a.py", "content": "x"}},
        {"step_update": {"state": "DONE", "tool_info": {"parameters": {"AbsolutePath": "/var/tmp/b"}}}},
        {"type": "tool_result", "content": "/tmp/de-outro-programa"},
    ]
    textos = sobras.textos_das_ferramentas(["ls /tmp/c"], objetos)
    assert textos == ["ls /tmp/c", "/tmp/a.py", "x", "/var/tmp/b"]


def test_entrada_que_contem_a_base_fica_de_fora(raizes: tuple[Path, Path]) -> None:
    tmp, _ = raizes
    base = tmp / "vv-execucoes" / "a"
    antes = sobras.retrato([base])
    base.mkdir(parents=True)
    (tmp / "nova").mkdir()
    assert sobras.novas(antes, [base]) == [tmp / "nova"]


def test_entrada_que_ja_existia_nao_sai_mesmo_citada(raizes: tuple[Path, Path]) -> None:
    tmp, _ = raizes
    (tmp / "antiga").mkdir()
    antes = sobras.retrato([])
    assert sobras.limpar(antes, [], [f"rm -rf {tmp / 'antiga'}"]) == {"sobras_apagadas": [], "sobras_fora_da_copia": []}
    assert (tmp / "antiga").is_dir()


def test_entrada_de_outro_dono_fica(raizes: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    tmp, _ = raizes
    antes = sobras.retrato([])
    (tmp / "venv").mkdir()
    outro_dono = os.getuid() + 1
    monkeypatch.setattr(sobras.os, "getuid", lambda: outro_dono)
    resultado = sobras.limpar(antes, [], [f"python3 -m venv {tmp / 'venv'}"])
    assert resultado == {"sobras_apagadas": [], "sobras_fora_da_copia": [str(tmp / "venv")]}
    assert (tmp / "venv").is_dir()


def test_nada_fora_das_raizes_e_apagado(raizes: tuple[Path, Path], tmp_path: Path) -> None:
    fora = tmp_path / "fora"
    fora.mkdir()
    assert sobras._apagar(fora) is False and fora.is_dir()
    funda = raizes[0] / "pasta" / "funda"
    funda.mkdir(parents=True)
    assert sobras._apagar(funda) is False and funda.is_dir()


def test_contexto_sem_sobras_diz_nenhuma(raizes: tuple[Path, Path]) -> None:
    linhas = sobras.linhas_do_contexto({"sobras_apagadas": [], "sobras_fora_da_copia": []})
    assert linhas[-1] == "  nenhuma" and linhas[1].startswith("[sobras] entradas novas em ")


# --- sobras fora da cópia (protocolo, seção 4.7) --------------------------------


def agente_que_deixa_sobras(tmp: Path, var_tmp: Path, alvo: Path) -> str:
    """Agente de mentira que cria pastas nas raízes temporárias e cita parte delas."""
    eventos = [
        {"type": "tool_use", "name": "Bash", "input": {"command": f"python3 -m venv {tmp / 'venv'}"}},
        {"type": "tool_use", "name": "Bash", "input": {"command": f"ls {tmp / 'antiga'} && rm -rf {tmp / 'link'}"}},
        {"type": "tool_use", "name": "Write", "input": {"file_path": str(var_tmp / "rascunho.py")}},
        {"type": "tool_result", "content": f"{tmp / 'outro'}"},
    ]
    fonte = (
        "import json, os, pathlib\n"
        f"tmp, var_tmp = pathlib.Path({str(tmp)!r}), pathlib.Path({str(var_tmp)!r})\n"
        "(tmp / 'venv' / 'bin').mkdir(parents=True)\n"
        "(tmp / 'venv' / 'bin' / 'pip').write_text('x')\n"
        "(tmp / 'outro').mkdir()\n"
        "(var_tmp / 'rascunho.py').write_text('X = 1\\n')\n"
        f"os.symlink({str(alvo)!r}, tmp / 'link')\n"
        "pathlib.Path('a.py').write_text('X = 1\\n')\n"
        f"for evento in {eventos!r}:\n"
        "    print(json.dumps(evento))\n"
    )
    return te.programa(fonte)


def test_sobras_citadas_saem_e_as_outras_ficam(
    projeto: dict, raizes: tuple[Path, Path], tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    tmp, var_tmp = raizes
    (tmp / "antiga").mkdir()  # já existia antes da sessão
    alvo = tmp_path / "alvo-do-vinculo"
    alvo.mkdir()
    (alvo / "dado.txt").write_text("fica")
    metadados = te.rodar(projeto, comando=agente_que_deixa_sobras(tmp, var_tmp, alvo), modelo="modelo-x")
    assert metadados["sobras_apagadas"] == [str(tmp / "link"), str(tmp / "venv"), str(var_tmp / "rascunho.py")]
    assert metadados["sobras_fora_da_copia"] == [str(tmp / "outro")]
    assert sorted(p.name for p in tmp.iterdir()) == ["antiga", "outro"]
    assert not any(var_tmp.iterdir())
    assert (alvo / "dado.txt").read_text() == "fica"  # o vínculo sai, o destino fica
    contexto = (te.pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert f"  apagada (citada pelo agente ou cache derivado): {tmp / 'venv'}" in contexto
    assert f"  mantida, conferir na #33: {tmp / 'outro'}" in contexto
    resumo = capsys.readouterr().out
    assert " Sobras      3 apagadas: " in resumo and f"1 mantida (conferir na #33): {tmp / 'outro'}" in resumo


def test_sem_sobras_o_registro_diz_nenhuma(
    projeto: dict, raizes: tuple[Path, Path], capsys: pytest.CaptureFixture
) -> None:
    metadados = te.rodar(projeto)
    assert metadados["sobras_apagadas"] == [] and metadados["sobras_fora_da_copia"] == []
    assert "[sobras] entradas novas em " in (te.pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert " Sobras      nenhuma em /tmp e /var/tmp" in capsys.readouterr().out


def test_sobras_em_amarelo_no_terminal(
    projeto: dict, raizes: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tela = te.em_terminal(monkeypatch)
    tmp, var_tmp = raizes
    te.rodar(projeto, comando=agente_que_deixa_sobras(tmp, var_tmp, tmp_path), modelo="modelo-x")
    assert f"\033[33;1m1 mantida (conferir na #33): {tmp / 'outro'}\033[0m" in tela.getvalue()


def test_cache_derivado_sai_mesmo_sem_citacao(raizes: tuple[Path, Path]) -> None:
    tmp, _ = raizes
    antes = sobras.retrato([])
    for nome in ("__pycache__", ".pytest_cache", "tmpabc123"):
        (tmp / nome).mkdir()
    restos = sobras.limpar(antes, [], [])
    assert restos["sobras_apagadas"] == [str(tmp / ".pytest_cache"), str(tmp / "__pycache__")]
    assert restos["sobras_fora_da_copia"] == [str(tmp / "tmpabc123")]
