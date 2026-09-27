"""Testes de `scripts/verificacao_automatica.py` sobre repositórios git montados na hora."""

import csv
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificacao_automatica as va  # noqa: E402

if shutil.which("ruff") is None:
    pytest.skip("o executável `ruff` precisa estar no PATH", allow_module_level=True)
RUFF = [shutil.which("ruff")]
# Imita um Ruff que quebra: sai com 1, como o `ruff format` quando há mudança, mas sem diff.
RUFF_QUEBRADO = [sys.executable, "-c", "import sys; print('ruff 0.0.0') if '--version' in sys.argv else sys.exit(1)"]
CONFIG = """[tool.ruff]
fix = true

[tool.ruff.lint]
select = ["E", "F"]
"""
# Linha 1 tem uma violação que já existia (F401), e a linha 7 tem formatação errada.
ORIGINAL = """import os


def dobro(x):
    return 2 * x

y=1
"""


def git(copia: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=copia, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def copia(tmp_path: Path) -> Path:
    """Repositório na revisão inicial, com violação e formatação ruins preexistentes."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pyproject.toml").write_text(CONFIG)
    (tmp_path / "pkg" / "modulo.py").write_text(ORIGINAL)
    git(tmp_path, "init", "-q")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "vazio")
    git(tmp_path, "add", "-A")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "revisão inicial")
    return tmp_path


def diff_do_agente(copia: Path) -> str:
    """Diff da cópia contra a revisão inicial, incluindo arquivos novos."""
    git(copia, "add", "-A")
    return git(copia, "diff", "--cached", "--no-color")


def acrescentar(copia: Path, texto: str, arquivo: str = "pkg/modulo.py") -> None:
    caminho = copia / arquivo
    anterior = caminho.read_text() if caminho.exists() else ""
    caminho.write_text(anterior + texto)


def test_sem_mudancas_devolve_na(copia: Path) -> None:
    medida = va.medir(copia, diff_do_agente(copia), RUFF)
    assert medida["linhas_adicionadas"] == 0
    assert medida["densidade"] == "n/a"
    assert medida["formatacao"] == "n/a"
    assert medida["violacoes"] == "n/a"


def test_execucao_sem_codigo_devolve_na(copia: Path) -> None:
    medida = va.medir(copia, "", RUFF)
    assert medida["densidade"] == "n/a"


def test_violacao_preexistente_nao_conta(copia: Path) -> None:
    acrescentar(copia, "\n\ndef triplo(x):\n    return 3 * x\n")
    medida = va.medir(copia, diff_do_agente(copia), RUFF)
    assert medida["violacoes"] == 0
    assert medida["densidade"] == "0.00"


def test_violacao_nova_conta(copia: Path) -> None:
    acrescentar(copia, "import sys\n", "pkg/novo.py")
    medida = va.medir(copia, diff_do_agente(copia), RUFF)
    assert medida["linhas_adicionadas"] == 1
    assert medida["codigos"] == "F401"
    assert medida["densidade"] == "100.00"


def test_formatacao_preexistente_nao_conta(copia: Path) -> None:
    acrescentar(copia, "\n\ndef triplo(x):\n    return 3 * x\n")
    assert va.medir(copia, diff_do_agente(copia), RUFF)["formatacao"] == "conforme"


def test_formatacao_nova_conta(copia: Path) -> None:
    acrescentar(copia, "z=3\n")
    assert va.medir(copia, diff_do_agente(copia), RUFF)["formatacao"] == "nao_conforme"


def test_ruff_nao_reescreve_arquivos(copia: Path) -> None:
    acrescentar(copia, "import sys\nw=4\n", "pkg/novo.py")
    diff = diff_do_agente(copia)
    antes = {p: hashlib.md5(p.read_bytes()).hexdigest() for p in copia.rglob("*.py")}
    va.medir(copia, diff, RUFF)
    depois = {p: hashlib.md5(p.read_bytes()).hexdigest() for p in copia.rglob("*.py")}
    assert antes == depois


def test_arquivo_nao_python_fica_fora(copia: Path) -> None:
    acrescentar(copia, "texto qualquer\n", "LEIAME.md")
    assert va.medir(copia, diff_do_agente(copia), RUFF)["linhas_adicionadas"] == 0


def test_versao_do_ruff_aparece(copia: Path) -> None:
    assert va.medir(copia, "", RUFF)["versao_ruff"].startswith("ruff ")


def test_ruff_quebrado_falha_alto_em_vez_de_devolver_conforme(copia: Path) -> None:
    acrescentar(copia, "z=3\n")
    with pytest.raises(RuntimeError):
        va.medir(copia, diff_do_agente(copia), RUFF_QUEBRADO)


def test_linhas_adicionadas_le_hunks_e_arquivos_novos() -> None:
    diff = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,3 +1,4 @@
 um
-dois
+DOIS
+dois e meio
 tres
diff --git a/novo.py b/novo.py
new file mode 100644
--- /dev/null
+++ b/novo.py
@@ -0,0 +1,2 @@
+x = 1
+y = 2
diff --git a/velho.py b/velho.py
deleted file mode 100644
--- a/velho.py
+++ /dev/null
@@ -1 +0,0 @@
-apagado
"""
    assert va.linhas_adicionadas(diff) == {"a.py": {2, 3}, "novo.py": {1, 2}}


def test_formatador_troca_conta_para_a_propria_linha() -> None:
    assert va.linhas_que_o_formatador_muda("x = 1\ny=1\nz = 3\n", "x = 1\ny = 1\nz = 3\n") == {2}


def test_formatador_insercao_conta_para_a_linha_seguinte() -> None:
    atual = "x = 1\ndef f():\n    pass\n"
    formatado = "x = 1\n\n\ndef f():\n    pass\n"
    assert va.linhas_que_o_formatador_muda(atual, formatado) == {2}


def test_formatador_quebra_de_linha_final_conta_para_a_ultima_linha() -> None:
    assert va.linhas_que_o_formatador_muda("x = 1", "x = 1\n") == {1}


def test_sintaxe_invalida_tem_valor_proprio(copia: Path) -> None:
    acrescentar(copia, "def quebrada(:\n    pass\n", "pkg/novo.py")
    medida = va.medir(copia, diff_do_agente(copia), RUFF)
    assert medida["formatacao"] == "erro_de_sintaxe"
    assert "invalid-syntax" in medida["codigos"]


def test_gravar_linha_escreve_cabecalho_uma_vez(tmp_path: Path) -> None:
    saida = tmp_path / "processados" / "automatico.csv"
    linha = dict.fromkeys(va.COLUNAS, "x")
    va.gravar_linha(saida, linha)
    va.gravar_linha(saida, linha)
    with saida.open() as arquivo:
        linhas = list(csv.reader(arquivo))
    assert linhas[0] == va.COLUNAS
    assert len(linhas) == 3
