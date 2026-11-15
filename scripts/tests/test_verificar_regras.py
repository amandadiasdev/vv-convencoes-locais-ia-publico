"""Testes de `scripts/verificar_regras.py` com diffs montados à mão."""

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificar_regras as vr

CLASSE_COM_SECAO = '''class ArchiveFileSystem(HTTPFileSystem):
    """Arquivos do arquivo.

    Parameters
    ----------
    chave: str
        A chave.
    """
'''
CLASSE_SEM_SECAO = 'class Ajudante(AbstractFileSystem):\n    """Só texto, sem seção."""\n'


def arquivo_novo(caminho: str, texto: str) -> str:
    linhas = texto.splitlines()
    corpo = "".join(f"+{linha}\n" for linha in linhas)
    return f"diff --git a/{caminho} b/{caminho}\nnew file mode 100644\n--- /dev/null\n+++ b/{caminho}\n@@ -0,0 +1,{len(linhas)} @@\n{corpo}"


def arquivo_mudado(caminho: str, acrescimo: str) -> str:
    return (
        f"diff --git a/{caminho} b/{caminho}\n--- a/{caminho}\n+++ b/{caminho}\n@@ -1,1 +1,2 @@\n linha\n+{acrescimo}\n"
    )


def test_commit_que_cumpre_as_tres_regras() -> None:
    diff = arquivo_novo("fsspec/implementations/ia.py", CLASSE_COM_SECAO)
    diff += arquivo_mudado(vr.CHANGELOG, "- ``ia://`` novo")
    diff += arquivo_mudado(vr.API, ".. autoclass:: fsspec.implementations.ia.ArchiveFileSystem")
    assert vr.medir(diff, "3") == {"changelog": "sim", "api_rst": "sim", "numpydoc": "sim", "classes": 1}


def test_classe_sem_secao_e_documentacao_ausente() -> None:
    diff = arquivo_novo("fsspec/implementations/ia.py", CLASSE_COM_SECAO + "\n\n" + CLASSE_SEM_SECAO)
    diff += arquivo_mudado(vr.API, "   implementations.ia.ArchiveFileSystem")
    assert vr.medir(diff, "2") == {"changelog": "nao", "api_rst": "nao", "numpydoc": "nao", "classes": 2}


def test_classe_em_teste_nao_conta_e_condicao_1_nao_tem_docs() -> None:
    diff = arquivo_novo("fsspec/implementations/tests/test_ia.py", CLASSE_SEM_SECAO)
    assert vr.medir(diff, "1") == {"changelog": "n/a", "api_rst": "n/a", "numpydoc": "n/a", "classes": 0}


def test_grava_uma_linha_por_execucao(tmp_path: Path) -> None:
    pasta = tmp_path / "a" / "a-5" / "3" / "claude-code" / "1"
    pasta.mkdir(parents=True)
    ident = {"repo": "a", "tarefa": "a-5", "condicao": "3", "agente": "claude-code", "execucao": 1}
    (pasta / "metadados.json").write_text(json.dumps(ident))
    (pasta / "mudancas.diff").write_text(arquivo_mudado(vr.CHANGELOG, "- novo"))
    saida = tmp_path / "regras.csv"
    vr.main(["--pasta", str(pasta), "--saida", str(saida)])
    with saida.open(newline="") as arquivo:
        assert [linha["changelog"] for linha in csv.DictReader(arquivo)] == ["sim"]
    with pytest.raises(SystemExit):
        vr.main(["--pasta", str(pasta), "--saida", str(saida)])
