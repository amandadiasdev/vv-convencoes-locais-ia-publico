"""Testes de `scripts/verificar_regras.py` com cópias e diffs montados à mão."""

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificar_regras as vr

COM_SECAO = '''class ArchiveFileSystem(HTTPFileSystem):
    """Arquivos do arquivo.

    Parameters
    ----------
    chave: str
        A chave.
    """

    def __init__(self, chave):
        self.chave = chave

    def ler(self, caminho):
        """Lê sem seção."""

    def _interno(self, caminho):
        pass

    def tamanho(self):
        return 0
'''


def copia_e_diff(tmp_path: Path, arquivos: dict[str, str]) -> tuple[Path, str]:
    """Cópia com os arquivos e o diff que os cria do zero."""
    copia = tmp_path / "copia"
    partes = []
    for caminho, texto in arquivos.items():
        destino = copia / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto)
        linhas = texto.splitlines()
        corpo = "".join(f"+{linha}\n" for linha in linhas)
        partes.append(f"--- /dev/null\n+++ b/{caminho}\n@@ -0,0 +1,{len(linhas)} @@\n{corpo}")
    return copia, "".join(partes)


def test_conta_funcoes_e_classes_novas_com_argumentos(tmp_path: Path) -> None:
    copia, diff = copia_e_diff(tmp_path, {"fsspec/implementations/ia.py": COM_SECAO})
    medida = vr.medir_copia(copia, diff)
    # A classe e `ler` contam. `_interno` é privado, e `tamanho` não tem argumento.
    assert (medida["itens"], medida["itens_conformes"], medida["numpydoc"]) == (2, 1, "nao")
    assert medida["api_rst"] == "nao" and medida["changelog"] == "nao"


def test_documentacao_completa(tmp_path: Path) -> None:
    texto = COM_SECAO.replace(
        '"""Lê sem seção."""', '"""Lê.\n\n        Parameters\n        ----------\n        caminho: str\n        """'
    )
    copia, diff = copia_e_diff(
        tmp_path,
        {
            "fsspec/implementations/ia.py": texto,
            vr.CHANGELOG: "- ``ia://`` novo\n",
            vr.API: ".. autoclass:: fsspec.implementations.ia.ArchiveFileSystem\n",
        },
    )
    assert vr.medir_copia(copia, diff) == {
        "changelog": "sim",
        "api_rst": "sim",
        "numpydoc": "sim",
        "itens": 2,
        "itens_conformes": 2,
    }


def test_linha_antiga_e_teste_nao_contam(tmp_path: Path) -> None:
    copia, diff = copia_e_diff(tmp_path, {"fsspec/tests/test_ia.py": "def test_x(m):\n    pass\n"})
    (copia / "fsspec" / "util.py").write_text("def velha(x):\n    return x\n")
    medida = vr.medir_copia(copia, diff)
    assert (medida["numpydoc"], medida["itens"], medida["api_rst"]) == ("n/a", 0, "n/a")


def test_repositorio_b_fica_todo_na(tmp_path: Path) -> None:
    pasta = tmp_path / "b" / "b-6" / "3" / "claude-code" / "1"
    pasta.mkdir(parents=True)
    ident = {"repo": "b", "tarefa": "b-6", "condicao": "3", "agente": "claude-code", "execucao": 1}
    (pasta / "metadados.json").write_text(json.dumps(ident))
    saida = tmp_path / "regras.csv"
    vr.main(["--pasta", str(pasta), "--saida", str(saida)])
    with saida.open(newline="") as arquivo:
        linha = next(csv.DictReader(arquivo))
    assert {linha[c] for c in vr.COLUNAS[5:]} == {"n/a"}
    with pytest.raises(SystemExit):
        vr.main(["--pasta", str(pasta), "--saida", str(saida)])


def test_condicao_2_sem_origem_e_recusada(tmp_path: Path) -> None:
    pasta = tmp_path / "x"
    pasta.mkdir()
    ident = {"repo": "a", "tarefa": "a-6", "condicao": "2", "agente": "claude-code", "execucao": 1}
    (pasta / "metadados.json").write_text(json.dumps(ident))
    with pytest.raises(SystemExit):
        vr.main(["--pasta", str(pasta), "--saida", str(tmp_path / "r.csv")])
