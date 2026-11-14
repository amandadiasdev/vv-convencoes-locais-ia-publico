"""Testes de `scripts/verificacao_automatica.py` sobre repositórios git montados na hora."""

import csv
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verificacao_automatica as va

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


# Configuração extraída da revisão inicial, com uma exceção por caminho como a do repositório B.
CONFIG_EXTRAIDA = """[tool.ruff.lint]
select = ["E", "F"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["F401"]
"""
SCRIPT = Path(__file__).resolve().parents[1] / "verificacao_automatica.py"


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


@pytest.fixture
def pasta_vazia(tmp_path: Path) -> Path:
    """Pasta da condição 1: só um commit vazio, sem o projeto."""
    pasta = tmp_path / "condicao-1"
    pasta.mkdir()
    git(pasta, "init", "-q")
    git(pasta, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "vazio")
    return pasta


@pytest.fixture
def config_extraida(tmp_path: Path) -> Path:
    """`pyproject.toml` extraído da revisão inicial, fora da cópia, numa pasta da tarefa."""
    pasta = tmp_path / "configs" / "a-1"
    pasta.mkdir(parents=True)
    (pasta / "pyproject.toml").write_text(CONFIG_EXTRAIDA)
    return pasta / "pyproject.toml"


def diff_do_agente(copia: Path) -> str:
    """Diff da cópia contra a revisão inicial, incluindo arquivos novos."""
    git(copia, "add", "-A")
    return git(copia, "diff", "--cached", "--no-color")


def acrescentar(copia: Path, texto: str, arquivo: str = "pkg/modulo.py") -> None:
    caminho = copia / arquivo
    anterior = caminho.read_text() if caminho.exists() else ""
    caminho.parent.mkdir(parents=True, exist_ok=True)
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


def test_linhas_adicionadas_desfaz_aspas_do_caminho() -> None:
    diff = """diff --git "a/m\\303\\263dulo com espa\\303\\247o.py" "b/m\\303\\263dulo com espa\\303\\247o.py"
new file mode 100644
--- /dev/null
+++ "b/m\\303\\263dulo com espa\\303\\247o.py"
@@ -0,0 +1 @@
+x = 1
"""
    assert va.linhas_adicionadas(diff) == {"módulo com espaço.py": {1}}
    assert va._sem_aspas('"a\\tb\\\\c\\"d"') == 'a\tb\\c"d'
    assert va._sem_aspas("sem/aspas.py") == "sem/aspas.py"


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


def test_condicao_1_mede_todos_os_arquivos_criados(pasta_vazia: Path, config_extraida: Path) -> None:
    acrescentar(pasta_vazia, "import sys\n\n\ndef dobro(x):\n    return 2 * x\n", "modulo.py")
    medida = va.medir(pasta_vazia, diff_do_agente(pasta_vazia), RUFF, config_extraida)
    assert medida["linhas_adicionadas"] == 5
    assert medida["codigos"] == "F401"
    assert medida["densidade"] == "20.00"
    assert medida["formatacao"] == "conforme"


def test_condicao_1_usa_as_excecoes_pelo_caminho_que_o_agente_escolheu(
    pasta_vazia: Path, config_extraida: Path
) -> None:
    acrescentar(pasta_vazia, "import sys\n", "tests/test_modulo.py")
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    medida = va.medir(pasta_vazia, diff_do_agente(pasta_vazia), RUFF, config_extraida)
    assert medida["linhas_adicionadas"] == 2
    assert medida["codigos"] == "F401"


def test_configuracao_criada_pelo_agente_nao_muda_a_regua(pasta_vazia: Path, config_extraida: Path) -> None:
    acrescentar(pasta_vazia, '[tool.ruff.lint]\nignore = ["F401"]\n', "pyproject.toml")
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    medida = va.medir(pasta_vazia, diff_do_agente(pasta_vazia), RUFF, config_extraida)
    assert medida["codigos"] == "F401"


def test_configuracao_editada_pelo_agente_nao_muda_a_regua(copia: Path, config_extraida: Path) -> None:
    acrescentar(copia, 'ignore = ["F401"]\n', "pyproject.toml")
    acrescentar(copia, "import sys\n", "pkg/novo.py")
    medida = va.medir(copia, diff_do_agente(copia), RUFF, config_extraida)
    assert medida["codigos"] == "F401"


def gravar_diff(pasta: Path, copia: Path | None = None, texto: str = "") -> Path:
    """Grava o `mudancas.diff` em bytes, como sai do git, sem trocar quebras de linha."""
    caminho = pasta / "mudancas.diff"
    if copia:
        caminho.write_bytes(
            subprocess.run(["git", "diff", "--cached", "--binary"], check=False, cwd=copia, capture_output=True).stdout
        )
    else:
        caminho.write_bytes(texto.encode())
    return caminho


def test_copia_refeita_da_condicao_1_mede_igual(tmp_path: Path, pasta_vazia: Path, config_extraida: Path) -> None:
    acrescentar(pasta_vazia, "import sys\n\n\ndef dobro(x):\n    return 2*x\n", "modulo.py")
    acrescentar(pasta_vazia, "import os\n", "tests/test_modulo.py")
    diff = diff_do_agente(pasta_vazia)
    refeita = tmp_path / "refeita"
    va.reconstruir_copia(gravar_diff(tmp_path, pasta_vazia), refeita)
    assert (refeita / "tests" / "test_modulo.py").exists()
    original = va.medir(pasta_vazia, diff, RUFF, config_extraida)
    assert va.medir(refeita, diff, RUFF, config_extraida) == original
    assert original["codigos"] == "F401"
    assert original["formatacao"] == "nao_conforme"


def test_copia_refeita_da_condicao_2_mede_igual(tmp_path: Path, copia: Path, config_extraida: Path) -> None:
    revisao = git(copia, "rev-parse", "HEAD").strip()
    acrescentar(copia, "\n\ndef triplo(x):\n    return 3*x\n")
    acrescentar(copia, "import sys\n", "pkg/novo.py")
    diff = diff_do_agente(copia)
    refeita = tmp_path / "refeita"
    va.reconstruir_copia(gravar_diff(tmp_path, copia), refeita, str(copia), revisao)
    # Sem o histórico do projeto, como a cópia da execução.
    assert (
        subprocess.run(["git", "cat-file", "-t", revisao], check=False, cwd=refeita, capture_output=True).returncode
        != 0
    )
    assert (refeita / "pkg" / "modulo.py").read_text() == (copia / "pkg" / "modulo.py").read_text()
    original = va.medir(copia, diff, RUFF, config_extraida)
    assert va.medir(refeita, diff, RUFF, config_extraida) == original
    assert original["codigos"] == "F401"
    assert original["formatacao"] == "nao_conforme"


def test_diff_que_nao_aplica_falha_alto(tmp_path: Path, copia: Path) -> None:
    revisao = git(copia, "rev-parse", "HEAD").strip()
    diff = "--- a/pkg/modulo.py\n+++ b/pkg/modulo.py\n@@ -1 +1 @@\n-linha que não existe\n+outra\n"
    with pytest.raises(RuntimeError):
        va.reconstruir_copia(gravar_diff(tmp_path, texto=diff), tmp_path / "refeita", str(copia), revisao)


def test_formatacao_nao_cobrada_vale_na_e_o_lint_continua(copia: Path) -> None:
    acrescentar(copia, "import sys\nw=4\n", "pkg/novo.py")
    medida = va.medir(copia, diff_do_agente(copia), RUFF, formatacao_cobrada=False)
    assert medida["formatacao"] == "n/a"
    assert medida["codigos"] == "F401"
    assert medida["densidade"] == "50.00"


VERSAO_INSTALADA = subprocess.run([*RUFF, "--version"], check=False, capture_output=True, text=True).stdout.split()[1]
LINHA_BASE_REAL = Path(__file__).resolve().parents[2] / "dados" / "processados" / "linha-base.csv"


def escrever_linha_base(pasta: Path, versao: str = VERSAO_INSTALADA, cobrada: str = "sim") -> Path:
    """Um `linha-base.csv` só com a tarefa a-1, no formato do da seção 12.3."""
    caminho = pasta / "linha-base.csv"
    with caminho.open("w", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["tarefa", "revisao_inicial", "versao_ruff", "formatacao_cobrada"])
        escritor.writerow(["a-1", "abc", versao, cobrada])
    return caminho


def rodar_script(
    cwd: Path, *args: str, condicao: str = "1", versao: str = VERSAO_INSTALADA, cobrada: str = "sim"
) -> subprocess.CompletedProcess:
    identificacao = ["--repo", "a", "--tarefa", "a-1", "--condicao", condicao, "--agente", "teste", "--execucao", "1"]
    linha_base = escrever_linha_base(cwd, versao, cobrada)
    # O script divide `--ruff` com `shlex`, que come as barras invertidas do Windows.
    ruff = ["--ruff", Path(RUFF[0]).as_posix(), "--linha-base", str(linha_base)]
    comando = [sys.executable, str(SCRIPT), *identificacao, *ruff, *args]
    return subprocess.run(comando, check=False, cwd=cwd, capture_output=True, text=True)


def test_regua_vem_da_linha_de_base_do_estudo() -> None:
    """As versões e a formatação das oito tarefas, como na tabela da seção 12.3."""
    assert va.regua_da_tarefa(LINHA_BASE_REAL, "a-1") == ("0.14.3", True)
    assert va.regua_da_tarefa(LINHA_BASE_REAL, "b-1") == ("0.15.20", True)
    assert va.regua_da_tarefa(LINHA_BASE_REAL, "b-2") == ("0.15.18", False)
    assert va.regua_da_tarefa(LINHA_BASE_REAL, "b-3") == ("0.15.19", True)
    assert va.regua_da_tarefa(LINHA_BASE_REAL, "b-4") == ("0.14.1", False)


def test_tarefa_fora_da_linha_de_base_falha(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="c-9"):
        va.regua_da_tarefa(escrever_linha_base(tmp_path), "c-9")


def test_ruff_de_outra_versao_falha_alto(copia: Path) -> None:
    with pytest.raises(RuntimeError, match="0.0.1"):
        va.medir(copia, "", RUFF, versao_esperada="0.0.1")


def test_linha_de_comando_recusa_ruff_de_outra_versao(tmp_path: Path, pasta_vazia: Path, config_extraida: Path) -> None:
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    (tmp_path / "mudancas.diff").write_text(diff_do_agente(pasta_vazia))
    processo = rodar_script(
        tmp_path,
        "--copia",
        str(pasta_vazia),
        "--diff",
        "mudancas.diff",
        "--config",
        str(config_extraida),
        versao="0.0.1",
    )
    assert processo.returncode != 0
    assert "0.0.1" in processo.stderr
    assert not (tmp_path / "dados").exists()  # nenhuma linha gravada com a régua errada


def test_linha_de_comando_tira_a_formatacao_da_linha_de_base(
    tmp_path: Path, pasta_vazia: Path, config_extraida: Path
) -> None:
    """Numa tarefa que não cobrava o formatador, a formatação vale `n/a` sem opção nenhuma."""
    acrescentar(pasta_vazia, "import sys\nw=4\n", "modulo.py")
    (tmp_path / "mudancas.diff").write_text(diff_do_agente(pasta_vazia))
    processo = rodar_script(
        tmp_path,
        "--copia",
        str(pasta_vazia),
        "--diff",
        "mudancas.diff",
        "--config",
        str(config_extraida),
        "--saida",
        "automatico.csv",
        cobrada="nao",
    )
    assert processo.returncode == 0, processo.stderr
    with (tmp_path / "automatico.csv").open() as arquivo:
        linha = next(csv.DictReader(arquivo))
    assert linha["formatacao"] == "n/a"
    assert linha["codigos"] == "F401"


def test_linha_de_comando_exige_config(tmp_path: Path, pasta_vazia: Path) -> None:
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    (tmp_path / "mudancas.diff").write_text(diff_do_agente(pasta_vazia))
    processo = rodar_script(tmp_path, "--copia", str(pasta_vazia), "--diff", "mudancas.diff")
    assert processo.returncode == 2
    assert "--config" in processo.stderr


def test_linha_de_comando_le_config_relativa_a_partir_de_quem_roda(
    tmp_path: Path, pasta_vazia: Path, config_extraida: Path
) -> None:
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    (tmp_path / "mudancas.diff").write_text(diff_do_agente(pasta_vazia))
    config_relativa = config_extraida.relative_to(tmp_path).as_posix()
    processo = rodar_script(
        tmp_path,
        "--copia",
        str(pasta_vazia),
        "--diff",
        "mudancas.diff",
        "--config",
        config_relativa,
        "--saida",
        "automatico.csv",
    )
    assert processo.returncode == 0, processo.stderr
    with (tmp_path / "automatico.csv").open() as arquivo:
        linha = next(csv.DictReader(arquivo))
    assert linha["condicao"] == "1"
    assert linha["codigos"] == "F401"
    assert linha["densidade"] == "100.00"


def test_linha_de_comando_refaz_a_copia_da_condicao_1(tmp_path: Path, pasta_vazia: Path, config_extraida: Path) -> None:
    acrescentar(pasta_vazia, "import sys\n", "modulo.py")
    diff_do_agente(pasta_vazia)
    gravar_diff(tmp_path, pasta_vazia)
    va.apagar(pasta_vazia)  # a cópia da execução não existe mais; só o diff
    processo = rodar_script(
        tmp_path, "--diff", "mudancas.diff", "--config", str(config_extraida), "--saida", "automatico.csv"
    )
    assert processo.returncode == 0, processo.stderr
    with (tmp_path / "automatico.csv").open() as arquivo:
        assert next(csv.DictReader(arquivo))["codigos"] == "F401"


def test_linha_de_comando_exige_origem_para_refazer_a_condicao_2(tmp_path: Path, config_extraida: Path) -> None:
    gravar_diff(tmp_path)
    processo = rodar_script(tmp_path, "--diff", "mudancas.diff", "--config", str(config_extraida), condicao="2")
    assert processo.returncode == 2
    assert "--origem" in processo.stderr


def test_gravar_linha_escreve_cabecalho_uma_vez(tmp_path: Path) -> None:
    saida = tmp_path / "processados" / "automatico.csv"
    linha = dict.fromkeys(va.COLUNAS, "x")
    va.gravar_linha(saida, linha)
    va.gravar_linha(saida, linha)
    with saida.open() as arquivo:
        linhas = list(csv.reader(arquivo))
    assert linhas[0] == va.COLUNAS
    assert len(linhas) == 3


def test_condicao_3_refeita_aplica_diff_que_edita_o_agents_md(tmp_path: Path, copia: Path) -> None:
    """O projeto tem `AGENTS.md` próprio, e o agente edita o `AGENTS.md` experimental."""
    import executar

    (copia / "AGENTS.md").write_text("regra do próprio projeto\n")
    git(copia, "add", "-A")
    git(copia, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "com AGENTS.md")
    revisao = git(copia, "rev-parse", "HEAD").strip()
    experimental = tmp_path / "experimental.md"
    experimental.write_text("# Convenções\n\n- Use pathlib.\n")
    sessao = tmp_path / "sessao" / "copia"
    sessao.parent.mkdir()
    executar.preparar_copia(str(copia), revisao, sessao)
    executar.limpar_arquivos_de_instrucao(sessao)
    executar.instalar_agents_md(sessao, experimental)
    commit = executar.commit_inicial(sessao)
    (sessao / "AGENTS.md").write_text(experimental.read_text() + "nota do agente\n")
    (sessao / "pkg" / "novo.py").write_text("x = 1\n")
    diff = tmp_path / "mudancas.diff"
    diff.write_bytes(executar.coletar_diff(sessao, commit))
    refeita = tmp_path / "refeita"
    va.reconstruir_copia(diff, refeita, str(copia), revisao, experimental)
    assert (refeita / "AGENTS.md").read_text() == (sessao / "AGENTS.md").read_text()
    assert (refeita / "pkg" / "novo.py").read_text() == "x = 1\n"
