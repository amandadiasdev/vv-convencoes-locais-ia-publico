"""Testes de `scripts/rodar_suite.py` com um projeto minúsculo montado na hora.

O projeto falso se chama `fsspec`, como o pacote do repositório A, e tem três
testes: um que passa, um que já falhava na linha de base (como os de rede de A)
e um pulado. O ambiente é um `bin/python` que chama o Python dos testes com a
cópia no `PYTHONPATH`, no lugar do `uv pip install -e` da coleta.
"""

import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import linha_base
import rodar_suite as rs

PACOTE = "def soma(a, b):\n    return a + b\n"
TESTES = """import pytest

import fsspec


def test_soma():
    assert fsspec.soma(2, 3) == 5


def test_rede():
    raise OSError("sem rede")


@pytest.mark.skip(reason="pulado")
def test_pulado():
    pass
"""
SUITE = "python -m pytest -q -p no:cacheprovider --junitxml={junit} tests"
PACOTES = ["pacote-falso==1.0"]


def git(pasta: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=pasta, capture_output=True, text=True, check=True).stdout


def versao(*args: str) -> str:
    processo = subprocess.run([sys.executable, *args], capture_output=True, text=True, check=True)
    return (processo.stdout + processo.stderr).strip()


def python_com(ambiente: Path, pasta: Path) -> None:
    """Um `bin/python` que roda o Python dos testes enxergando o pacote de `pasta`."""
    (ambiente / "bin").mkdir(parents=True, exist_ok=True)
    python = ambiente / "bin" / "python"
    python.write_text(f'#!/bin/sh\nPYTHONPATH="{pasta}" exec "{sys.executable}" "$@"\n')
    python.chmod(0o755)


def diff_de(origem: Path, destino: Path, arquivos: dict[str, str | None]) -> Path:
    """`mudancas.diff` de uma sessão que escreveu (ou apagou, com None) os arquivos dados."""
    trabalho = destino.parent / f"sessao-{destino.parent.name}"
    git(origem.parent, "clone", "-q", str(origem), str(trabalho))
    for nome, texto in arquivos.items():
        if texto is None:
            (trabalho / nome).unlink()
        else:
            (trabalho / nome).parent.mkdir(parents=True, exist_ok=True)
            (trabalho / nome).write_text(texto)
    git(trabalho, "add", "-A")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(git(trabalho, "diff", "--cached", "--binary"))
    shutil.rmtree(trabalho)
    return destino


def hash_da_pasta(pasta: Path) -> str:
    conteudo = hashlib.sha256()
    for arquivo in sorted(p for p in pasta.rglob("*") if p.is_file()):
        conteudo.update(arquivo.relative_to(pasta).as_posix().encode() + arquivo.read_bytes())
    return conteudo.hexdigest()


@pytest.fixture
def estudo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Projeto na revisão inicial, linha de base medida nele e um ambiente que instala a cópia."""
    origem = tmp_path / "origem"
    (origem / "fsspec").mkdir(parents=True)
    (origem / "tests").mkdir()
    (origem / "fsspec" / "__init__.py").write_text(PACOTE)
    (origem / "tests" / "test_soma.py").write_text(TESTES)
    git(origem, "init", "-q")
    git(origem, "add", "-A")
    git(origem, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "revisão inicial")
    revisao = git(origem, "rev-parse", "HEAD").strip()

    brutos = tmp_path / "linha-base"
    base_da_tarefa = brutos / "a-1"
    base_da_tarefa.mkdir(parents=True)
    medida = tmp_path / "medida-da-linha-de-base"
    git(tmp_path, "clone", "-q", str(origem), str(medida))
    junit = base_da_tarefa / "junit.xml"
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={junit}", "tests"],
        check=False,
        cwd=medida,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(medida), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
    )
    contagem = linha_base.contar_junit(junit)
    (base_da_tarefa / "falhas.txt").write_text(
        f"passaram={contagem['testes_passaram']}\n" + "".join(f"FALHOU {teste}\n" for teste in contagem["lista"])
    )
    (base_da_tarefa / "versoes.txt").write_text(
        f"revisao: {revisao}\npython: {versao('--version')}\n"
        f"pytest: {versao('-m', 'pytest', '--version')}\nsuite: {SUITE}\n"
    )
    (base_da_tarefa / "ambiente.txt").write_text("pacote-falso==1.0\n-e file://<pasta-local>/a-1/copia\n")
    csv_linha_base = tmp_path / "linha-base.csv"
    csv_linha_base.write_text(f"tarefa,revisao_inicial\na-1,{revisao}\n")

    monkeypatch.setattr(rs, "instalar_copia", python_com)
    monkeypatch.setattr(rs, "pacotes_do_ambiente", lambda _ambiente: [*PACOTES, "-e file:///outra/copia"])
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    ambiente, base, saida = tmp_path / "ambiente", tmp_path / "base", tmp_path / "processados" / "funcional.csv"

    def rodar(*extra: str) -> dict:
        opcoes = ["--origem", str(origem), "--ambiente", str(ambiente), "--base", str(base)]
        opcoes += ["--linha-base", str(csv_linha_base), "--brutos-linha-base", str(brutos), "--saida", str(saida)]
        return rs.main([*opcoes, *extra])

    return SimpleNamespace(
        tmp=tmp_path, origem=origem, revisao=revisao, base=base, saida=saida, rodar=rodar, junit=junit
    )


def opcoes(diff: Path, condicao: str = "2", execucao: str = "1") -> list[str]:
    identificacao = ["--diff", str(diff), "--repo", "a", "--tarefa", "a-1", "--condicao", condicao]
    return [*identificacao, "--agente", "claude-code", "--execucao", execucao]


def linhas(saida: Path) -> list[dict]:
    with saida.open(newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def test_diff_vazio_bate_com_a_linha_de_base_teste_a_teste(estudo):
    diff = diff_de(estudo.origem, estudo.tmp / "vazio" / "mudancas.diff", {})
    linha = estudo.rodar(*opcoes(diff))
    assert linha["status"] == "rodou"
    assert [linha[c] for c in ("testes_passaram", "testes_falharam", "testes_pulados")] == [1, 1, 1]
    assert (linha["falhas_novas"], linha["testes_sumidos"], linha["erros_de_coleta"]) == (0, 0, 0)
    assert linhas(estudo.saida)[0]["status"] == "rodou"
    assert list(estudo.base.iterdir()) == []


def test_falha_que_ja_existia_nao_e_cobrada_e_a_nova_e(estudo):
    diff = diff_de(
        estudo.origem,
        estudo.tmp / "quebra" / "mudancas.diff",
        {"fsspec/__init__.py": "def soma(a, b):\n    return a - b\n"},
    )
    linha = estudo.rodar(*opcoes(diff))
    assert (linha["testes_falharam"], linha["falhas_novas"]) == (2, 1)
    assert linha["lista_falhas_novas"].endswith("::test_soma")


def test_teste_do_agente_conta_e_teste_apagado_aparece_como_sumido(estudo):
    novo = "def test_do_agente():\n    assert True\n"
    diff = diff_de(
        estudo.origem, estudo.tmp / "troca" / "mudancas.diff", {"tests/test_soma.py": None, "tests/test_novo.py": novo}
    )
    linha = estudo.rodar(*opcoes(diff))
    assert (linha["testes_passaram"], linha["testes_falharam"], linha["falhas_novas"]) == (1, 0, 0)
    assert linha["testes_sumidos"] == 3


def test_suite_que_nao_carrega_tem_status_proprio_sem_correcao(estudo):
    diff = diff_de(estudo.origem, estudo.tmp / "sintaxe" / "mudancas.diff", {"tests/test_novo.py": "def test_x(:\n"})
    linha = estudo.rodar(*opcoes(diff))
    assert linha["status"] == "suite_nao_carregou"
    assert (linha["erros_de_coleta"], linha["testes_passaram"], linha["correcao_humana"]) == (1, 0, "")


def test_correcao_humana_entra_ao_lado_e_substitui_a_linha(estudo):
    pasta = estudo.tmp / "dados" / "a" / "a-1" / "2" / "claude-code" / "1"
    diff_de(estudo.origem, pasta / "mudancas.diff", {"tests/test_novo.py": "def test_x(:\n"})
    metadados = {"repo": "a", "tarefa": "a-1", "condicao": "2", "agente": "claude-code", "execucao": "1"}
    (pasta / "metadados.json").write_text(json.dumps({**metadados, "revisao_inicial": estudo.revisao}))
    assert estudo.rodar("--pasta", str(pasta))["status"] == "suite_nao_carregou"

    (pasta / "correcao-humana.diff").write_text(
        "--- a/tests/test_novo.py\n+++ b/tests/test_novo.py\n@@ -1 +1,2 @@\n-def test_x(:\n+def test_x():\n+    pass\n"
    )
    with pytest.raises(SystemExit, match="correcao-humana.txt"):
        estudo.rodar("--pasta", str(pasta))
    (pasta / "correcao-humana.txt").write_text("faltava um parêntese, e a suíte não carregava\n")
    antes = hash_da_pasta(pasta)
    linha = estudo.rodar("--pasta", str(pasta))
    assert linha["status"] == "rodou_com_correcao"
    assert linha["correcao_humana"].endswith("claude-code/1/correcao-humana.diff")
    assert (linha["testes_passaram"], linha["falhas_novas"]) == (2, 0)
    assert [antiga["status"] for antiga in linhas(estudo.saida)] == ["rodou_com_correcao"]
    assert hash_da_pasta(pasta) == antes


def test_condicao_1_grava_na_sem_projeto_nem_ambiente(estudo):
    diff = estudo.tmp / "c1" / "mudancas.diff"
    diff.parent.mkdir()
    diff.write_text("--- /dev/null\n+++ b/soma.py\n@@ -0,0 +1 @@\n+x = 1\n")
    linha = rs.main([*opcoes(diff, "1"), "--saida", str(estudo.saida)])
    assert {linha[c] for c in rs.COLUNAS_DE_TESTE} == {"n/a"}
    assert (linha["status"], linha["correcao_humana"]) == ("n/a", "")


def test_pacote_de_outra_instalacao_falha_alto_sem_gravar(estudo, monkeypatch):
    monkeypatch.setattr(rs, "instalar_copia", lambda ambiente, _copia: python_com(ambiente, estudo.origem))
    diff = diff_de(estudo.origem, estudo.tmp / "outra" / "mudancas.diff", {})
    with pytest.raises(rs.ErroDeAmbiente, match="não da cópia"):
        estudo.rodar(*opcoes(diff))
    assert not estudo.saida.exists()
    assert list(estudo.base.iterdir()) == []


def test_ambiente_diferente_da_linha_de_base_falha_alto(estudo, monkeypatch):
    monkeypatch.setattr(rs, "pacotes_do_ambiente", lambda _ambiente: [*PACOTES, "pytest-intruso==2.0"])
    diff = diff_de(estudo.origem, estudo.tmp / "intruso" / "mudancas.diff", {})
    with pytest.raises(rs.ErroDeAmbiente, match="pytest-intruso"):
        estudo.rodar(*opcoes(diff))


def test_revisao_diferente_da_linha_de_base_falha(estudo):
    pasta = estudo.tmp / "revisao"
    diff_de(estudo.origem, pasta / "mudancas.diff", {})
    metadados = {"repo": "a", "tarefa": "a-1", "condicao": "2", "agente": "claude-code", "execucao": "1"}
    (pasta / "metadados.json").write_text(json.dumps({**metadados, "revisao_inicial": "0" * 40}))
    with pytest.raises(SystemExit):
        estudo.rodar("--pasta", str(pasta))


@pytest.mark.parametrize("onde", ["metadados", "pasta"])
def test_tentativa_invalida_e_recusada(estudo, onde):
    """A suíte mede só as execuções válidas (protocolo, seção 19)."""
    raiz = estudo.tmp / ("tentativas-invalidas" if onde == "pasta" else "outra")
    pasta = raiz / "a" / "a-1" / "2" / "claude-code" / "1" / "tentativa-1"
    diff_de(estudo.origem, pasta / "mudancas.diff", {})
    metadados = {"repo": "a", "tarefa": "a-1", "condicao": "2", "agente": "claude-code", "execucao": "1"}
    metadados |= {"revisao_inicial": estudo.revisao, "valida": onde == "pasta"}
    (pasta / "metadados.json").write_text(json.dumps(metadados))
    with pytest.raises(SystemExit):
        estudo.rodar("--pasta", str(pasta))
    assert not estudo.saida.exists()


def test_execucao_repetida_e_recusada(estudo):
    diff = diff_de(estudo.origem, estudo.tmp / "duas" / "mudancas.diff", {})
    estudo.rodar(*opcoes(diff))
    with pytest.raises(SystemExit, match="já está"):
        estudo.rodar(*opcoes(diff))
    assert len(linhas(estudo.saida)) == 1


@pytest.mark.parametrize("opcao", ["--saida", "--base"])
def test_nunca_escreve_em_dados_brutos(estudo, opcao):
    diff = diff_de(estudo.origem, estudo.tmp / "brutos" / "mudancas.diff", {})
    with pytest.raises(SystemExit):
        estudo.rodar(*opcoes(diff), opcao, str(rs.BRUTOS / "funcional.csv"))
    assert not (rs.BRUTOS / "funcional.csv").exists()


def test_suite_que_passa_do_limite_e_cortada(tmp_path):
    codigo, _ = rs.rodar_comando_da_suite("sleep 30", tmp_path, tmp_path, 0.5)
    assert codigo is None
    assert rs.status_da_suite(None, tmp_path / "junit.xml", False) == "tempo_esgotado"


def test_unshare_bloqueado_falha_alto_antes_da_copia(monkeypatch):
    monkeypatch.setattr(rs, "rede_isolada_funciona", lambda: False)
    with pytest.raises(rs.ErroDeAmbiente, match="make liberar-unshare"):
        rs.conferir_rede_isolada('unshare -rn sh -c "pytest"')
    rs.conferir_rede_isolada("python -m pytest")


def test_sem_unshare_no_path_a_rede_isolada_nao_funciona(monkeypatch):
    def sem_programa(*_args, **_kwargs):
        raise FileNotFoundError("unshare")

    monkeypatch.setattr(rs.subprocess, "run", sem_programa)
    assert rs.rede_isolada_funciona() is False
