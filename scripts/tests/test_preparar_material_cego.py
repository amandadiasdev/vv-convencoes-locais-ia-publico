"""Testes de `scripts/preparar_material_cego.py` com dados brutos falsos.

Cada teste monta, dentro de `tmp_path`, um `subamostra.csv`, as pastas de
`dados/brutos/` no formato do `executar.py`, um clone pequeno de cada projeto e um
protocolo com as tarefas e a ficha. Nada do repositório de verdade é tocado.
"""

import csv
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import preparar_material_cego as pmc

RAIZ = Path(__file__).resolve().parents[2]
TODAS_AS_TAREFAS = {"a": ["a-1", "a-2", "a-3", "a-4"], "b": ["b-1", "b-2", "b-3", "b-4"]}
UMA_TAREFA = {"a": ["a-1"], "b": ["b-1"]}
CONDICOES = ("1", "2", "3")
# O `subamostra.csv` real foi sorteado com dois agentes, e a coleta rodou só o Claude Code.
AGENTES_DO_SORTEIO = ("antigravity", "claude-code")
AGENTES = ("claude-code",)
EXECUCOES = ("1", "2", "3", "4", "5")
SEMENTE = 1234
# Textos que só existem fora do material. Nenhum deles pode aparecer no pacote.
SEGREDOS = ("ENUNCIADO-SECRETO", "CONTEXTO-SECRETO", "LOG-SECRETO", "REGRA-SECRETA", "COMANDO-SECRETO")
CRITERIOS_EXERCITADOS = "organização estrutural, práticas de\n  teste, nomenclatura"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def novo_arquivo(caminho: str, linhas: list[str]) -> str:
    corpo = "".join(f"+{linha}\n" for linha in linhas)
    return (
        f"diff --git a/{caminho} b/{caminho}\nnew file mode 100644\n--- /dev/null\n+++ b/{caminho}\n"
        f"@@ -0,0 +1,{len(linhas)} @@\n{corpo}"
    )


def muda_arquivo(caminho: str, antes: str, depois: str) -> str:
    return (
        f"diff --git a/{caminho} b/{caminho}\n--- a/{caminho}\n+++ b/{caminho}\n"
        f"@@ -1 +1,2 @@\n {antes}\n+{depois}\n"
    )


def diff_do_agente(condicao: str, agente: str, numero: int) -> str:
    """O diff de uma execução. Na condição 3 o agente também mexe no que denuncia."""
    codigo = [f"VALOR = {numero}", "", "", "def dobro(x):", "    return 2 * x"]
    if condicao == "1":
        return novo_arquivo("novo.py", codigo)
    if agente == "claude-code":
        codigo = ["# Generated with Claude Code", *codigo]
    diff = muda_arquivo("pacote/base.py", "X = 1", "Y = 2") + novo_arquivo("pacote/novo.py", codigo)
    if condicao == "3":
        diff += muda_arquivo("AGENTS.md", "# Regras", "- REGRA-SECRETA do agente")
        diff += novo_arquivo(".claude/settings.json", ["{}"])
    return diff


def gravar_execucao(pasta: Path, status: str, diff: str, revisao: str | None) -> None:
    pasta.mkdir(parents=True)
    metadados = {"status": status, "revisao_inicial": revisao, "comando": "COMANDO-SECRETO"}
    (pasta / "metadados.json").write_text(json.dumps(metadados))
    (pasta / "enunciado.txt").write_text("ENUNCIADO-SECRETO\n")
    (pasta / "contexto.txt").write_text("CONTEXTO-SECRETO\n")
    (pasta / "saida-agente.log").write_text("LOG-SECRETO claude\n")
    (pasta / "mudancas.diff").write_text(diff)
    (pasta / "comandos.log").write_text("ls\n")


def montar_origem(pasta: Path) -> str:
    (pasta / "pacote").mkdir(parents=True)
    (pasta / "pacote" / "base.py").write_text("X = 1\n")
    (pasta / "README.md").write_text("Projeto de teste.\n")
    git(pasta, "init", "-q")
    git(pasta, "add", "-A")
    git(pasta, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "revisão inicial")
    return git(pasta, "rev-parse", "HEAD").strip()


def montar_protocolo(pasta: Path, tarefas: dict[str, list[str]], revisoes: dict[str, str]) -> None:
    (pasta / "avaliacao").mkdir(parents=True)
    shutil.copyfile(RAIZ / "protocolo" / "avaliacao" / "ficha-avaliacao.md", pasta / "avaliacao" / "ficha-avaliacao.md")
    (pasta / "tarefas").mkdir()
    for repo, lista in tarefas.items():
        for tarefa in lista:
            (pasta / "tarefas" / f"{tarefa}.md").write_text(
                f"# Tarefa {tarefa}\n\n- **Revisão inicial usada nas execuções:** `{revisoes[repo]}`\n"
                f"- **Critérios de referência exercitados:** {CRITERIOS_EXERCITADOS}\n\n## Enunciado\n"
            )


def linhas_da_subamostra(tarefas: dict[str, list[str]]) -> list[dict]:
    """Uma ordem sorteada das 5 execuções por célula, como no script da #11."""
    rng = random.Random(20261001)
    linhas = []
    for repo, lista in tarefas.items():
        for tarefa in lista:
            for condicao in CONDICOES:
                for agente in AGENTES_DO_SORTEIO:
                    for posicao, execucao in enumerate(rng.sample(EXECUCOES, k=5), start=1):
                        linhas.append(
                            {
                                "repo": repo,
                                "tarefa": tarefa,
                                "condicao": condicao,
                                "agente": agente,
                                "execucao": execucao,
                                "ordem_sorteio": str(posicao),
                                "subamostra": str(int(posicao <= 2)),
                            }
                        )
    return linhas


def montar_estudo(raiz: Path, tarefas: dict[str, list[str]], falhas: dict | None = None) -> dict:
    """Monta tudo o que o script lê. `falhas` troca o status e o diff de execuções escolhidas."""
    falhas = falhas or {}
    revisoes = {repo: montar_origem(raiz / f"origem-{repo}") for repo in tarefas}
    montar_protocolo(raiz / "protocolo", tarefas, revisoes)
    linhas = linhas_da_subamostra(tarefas)
    subamostra = raiz / "subamostra.csv"
    with subamostra.open("w", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)
    for numero, linha in enumerate(linhas):
        if linha["agente"] not in AGENTES:
            continue
        chave = tuple(linha[c] for c in ("repo", "tarefa", "condicao", "agente", "execucao"))
        status, diff = falhas.get(chave, ("concluida", diff_do_agente(linha["condicao"], linha["agente"], numero)))
        revisao = None if linha["condicao"] == "1" else revisoes[linha["repo"]]
        gravar_execucao(raiz / "brutos" / Path(*chave), status, diff, revisao)
    return {"raiz": raiz, "linhas": linhas, "tarefas": tarefas}


def rodar(estudo: dict, nome: str, semente: int = SEMENTE) -> tuple[Path, Path, dict]:
    raiz = estudo["raiz"]
    saida, chave = raiz / f"material-{nome}", raiz / f"chave-{nome}"
    argv = [
        "--subamostra",
        str(raiz / "subamostra.csv"),
        "--brutos",
        str(raiz / "brutos"),
        "--protocolo",
        str(raiz / "protocolo"),
        "--saida",
        str(saida),
        "--chave",
        str(chave),
        "--semente",
        str(semente),
        "--base",
        str(raiz / "trabalho"),
    ]
    for repo in estudo["tarefas"]:
        argv += ["--origem", f"{repo}={raiz / f'origem-{repo}'}"]
    return saida, chave, pmc.main(argv)


def ler_csv(caminho: Path) -> list[dict]:
    with caminho.open(newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def celula(linha: dict) -> tuple:
    return tuple(linha[c] for c in ("repo", "tarefa", "condicao", "agente", "execucao"))


def arvore(pasta: Path) -> dict[str, bytes]:
    return {str(p.relative_to(pasta)): p.read_bytes() for p in sorted(pasta.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def estudo_completo(tmp_path_factory) -> dict:
    """As 120 execuções, todas com código, e o material preparado uma vez para vários testes."""
    estudo = montar_estudo(tmp_path_factory.mktemp("completo"), TODAS_AS_TAREFAS)
    saida, chave, resumo = rodar(estudo, "1")
    return {**estudo, "saida": saida, "chave": chave, "resumo": resumo}


def test_48_avaliadas_e_6_de_treino_quando_tudo_deu_certo(estudo_completo):
    saida, chave = estudo_completo["saida"], estudo_completo["chave"]
    pastas = sorted(p.name for p in (saida / "pacote-cego").iterdir() if p.is_dir())
    ordem = (saida / "pacote-cego" / "ordem.txt").read_text().split()
    assert len(pastas) == 48 and sorted(ordem) == pastas
    treino_pastas = sorted(p.name for p in (saida / "pacote-treino").iterdir() if p.is_dir())
    assert sorted((saida / "pacote-treino" / "ordem-treino.txt").read_text().split()) == treino_pastas
    assert len(treino_pastas) == 6
    mapeamento = ler_csv(chave / "mapeamento-cego.csv")
    assert {m["identificador"] for m in mapeamento if m["treino"]} == set(treino_pastas)
    # A chave fica fora do pacote.
    assert not list(saida.rglob("mapeamento-cego.csv")) and not list(saida.rglob("preparo.json"))


def test_mapeamento_confere_com_a_subamostra(estudo_completo):
    mapeamento = ler_csv(estudo_completo["chave"] / "mapeamento-cego.csv")
    assert list(mapeamento[0]) == pmc.COLUNAS_MAPEAMENTO
    avaliadas = {celula(m) for m in mapeamento if not m["treino"]}
    sorteadas = {
        celula(linha)
        for linha in estudo_completo["linhas"]
        if linha["subamostra"] == "1" and linha["agente"] in AGENTES
    }
    assert avaliadas == sorteadas
    treino = [m for m in mapeamento if m["treino"]]
    assert not {celula(m) for m in treino} & sorteadas
    for repo in ("a", "b"):
        do_repo = [m for m in treino if m["repo"] == repo]
        assert sorted(m["condicao"] for m in do_repo) == ["1", "2", "3"]
        assert {m["agente"] for m in do_repo} == set(AGENTES)
    assert estudo_completo["resumo"]["substituicoes"] == []


def test_material_nao_revela_condicao_agente_nem_execucao(estudo_completo):
    saida = estudo_completo["saida"]
    proibidos = re.compile(r"claude|anthropic|gemini", re.IGNORECASE)
    for pacote in ("pacote-cego", "pacote-treino"):
        for item in (p for p in (saida / pacote).iterdir() if p.is_dir()):
            assert {p.name for p in item.iterdir()} == {
                "tarefa.txt",
                "revisao.txt",
                "mudancas.diff",
                "arquivos",
                "ficha.md",
            }
            assert re.fullmatch(r"[0-9a-f]{8}", item.name)
    for caminho in saida.rglob("*"):
        partes = caminho.relative_to(saida).parts
        assert not set(partes) & {*CONDICOES, *EXECUCOES, *AGENTES, "AGENTS.md", "CLAUDE.md", ".claude", ".gemini"}
        assert not any(proibidos.search(parte) for parte in partes)
        if caminho.is_file():
            texto = caminho.read_text()
            assert not proibidos.search(texto), caminho
            assert not any(segredo in texto for segredo in SEGREDOS), caminho
            # A data de gravação mostraria a ordem de preparo.
            assert caminho.stat().st_mtime == pmc.DATA_FIXA


def test_limpeza_fica_registrada_na_chave(estudo_completo):
    registro = ler_csv(estudo_completo["chave"] / "registro-limpeza.csv")
    acoes = {linha["acao"] for linha in registro}
    assert acoes <= {"trecho do diff removido", "linha removida"}
    removidas = [linha for linha in registro if linha["acao"] == "linha removida"]
    assert removidas and all(linha["texto"] == "# Generated with Claude Code" for linha in removidas)
    trechos = " ".join(linha["texto"] for linha in registro if linha["acao"] == "trecho do diff removido")
    assert "AGENTS.md" in trechos and ".claude/settings.json" in trechos
    assert estudo_completo["resumo"]["linhas_para_revisar"] == 0


def test_conteudo_de_cada_item(estudo_completo):
    saida, chave = estudo_completo["saida"], estudo_completo["chave"]
    mapeamento = {m["identificador"]: m for m in ler_csv(chave / "mapeamento-cego.csv")}
    identificador = (saida / "pacote-cego" / "ordem.txt").read_text().split()[0]
    item, origem = saida / "pacote-cego" / identificador, mapeamento[identificador]
    assert (item / "tarefa.txt").read_text() == f"{origem['tarefa']}\n"
    assert (item / "revisao.txt").read_text().startswith(pmc.REPOSITORIOS[origem["repo"]] + "/tree/")
    novo = "novo.py" if origem["condicao"] == "1" else "pacote/novo.py"
    assert (item / "arquivos" / novo).read_text().startswith("VALOR = ")
    assert f"+++ b/{novo}" in (item / "mudancas.diff").read_text()
    ficha = (item / "ficha.md").read_text()
    assert f"{pmc.CAMPO_IDENTIFICADOR} {identificador}\n" in ficha
    for criterio in ("Uso de abstrações existentes", "Tratamento de erros", "Padrão arquitetural"):
        assert re.search(rf"\| {criterio} +\| n/a +\|", ficha)
    for criterio in ("Nomenclatura", "Organização estrutural", "Práticas de teste"):
        assert re.search(rf"\| {criterio} +\| +\|", ficha)


def test_mesma_semente_reproduz_o_material(tmp_path):
    estudo = montar_estudo(tmp_path, UMA_TAREFA)
    saida_1, chave_1, _ = rodar(estudo, "1")
    saida_2, chave_2, _ = rodar(estudo, "2")
    assert arvore(saida_1) == arvore(saida_2)
    for nome in ("mapeamento-cego.csv", "registro-limpeza.csv"):
        assert (chave_1 / nome).read_bytes() == (chave_2 / nome).read_bytes()
    _, chave_3, _ = rodar(estudo, "3", semente=SEMENTE + 1)
    assert (chave_3 / "mapeamento-cego.csv").read_bytes() != (chave_1 / "mapeamento-cego.csv").read_bytes()
    assert json.loads((chave_1 / "preparo.json").read_text())["semente"] == SEMENTE


def test_tentativas_invalidas_nao_mudam_o_material(tmp_path):
    """A pasta `tentativas-invalidas/` dentro de `dados/brutos/` não entra no material (Seção 19)."""
    estudo = montar_estudo(tmp_path, UMA_TAREFA)
    saida_1, chave_1, _ = rodar(estudo, "1")
    linha = estudo["linhas"][0]
    tentativa = tmp_path / "brutos" / "tentativas-invalidas" / Path(*celula(linha)) / "tentativa-1"
    gravar_execucao(tentativa, "timeout", diff_do_agente(linha["condicao"], linha["agente"], 999), None)
    saida_2, chave_2, _ = rodar(estudo, "2")
    assert arvore(saida_1) == arvore(saida_2)
    assert (chave_1 / "mapeamento-cego.csv").read_bytes() == (chave_2 / "mapeamento-cego.csv").read_bytes()


def test_execucao_sorteada_que_falhou_da_lugar_a_proxima_que_produziu_codigo(tmp_path):
    linhas = linhas_da_subamostra(UMA_TAREFA)
    alvo = [
        linha for linha in linhas if (linha["repo"], linha["condicao"], linha["agente"]) == ("a", "2", "claude-code")
    ]
    por_posicao = {int(linha["ordem_sorteio"]): celula(linha) for linha in alvo}
    so_o_que_denuncia = muda_arquivo("AGENTS.md", "# Regras", "- nova") + novo_arquivo(".claude/x.json", ["{}"])
    falhas = {
        por_posicao[1]: ("timeout", diff_do_agente("2", "claude-code", 0)),
        por_posicao[3]: ("concluida", so_o_que_denuncia),
    }
    estudo = montar_estudo(tmp_path, UMA_TAREFA, falhas)
    _, chave, resumo = rodar(estudo, "falha")

    mapeamento = ler_csv(chave / "mapeamento-cego.csv")
    da_celula = {celula(m) for m in mapeamento if not m["treino"] and celula(m)[:4] == por_posicao[1][:4]}
    assert da_celula == {por_posicao[2], por_posicao[4]}
    assert len([m for m in mapeamento if not m["treino"]]) == 12
    assert not {celula(m) for m in mapeamento if m["treino"]} & {por_posicao[1], por_posicao[3]}
    assert resumo["substituicoes"] == [
        {"celula": "a/a-1/2/claude-code", "saiu": [por_posicao[1][4]], "entrou": [por_posicao[4][4]]}
    ]
    assert resumo["celulas_incompletas"] == []


def test_coleta_incompleta_e_destino_no_repositorio(tmp_path):
    estudo = montar_estudo(tmp_path, UMA_TAREFA)
    shutil.rmtree(tmp_path / "brutos" / "b" / "b-1" / "3" / "claude-code" / "5")
    with pytest.raises(SystemExit, match="sem metadados.json"):
        rodar(estudo, "incompleta")
    assert not (tmp_path / "material-incompleta").exists()

    dentro = RAIZ / "pacote-de-teste-que-nao-pode-existir"
    with pytest.raises(SystemExit, match="dentro do repositório"):
        pmc.main(["--saida", str(dentro), "--chave", str(tmp_path / "chave")])
    assert not dentro.exists()
    with pytest.raises(SystemExit, match="fora da pasta do pacote"):
        pmc.main(["--saida", str(tmp_path / "m"), "--chave", str(tmp_path / "m" / "chave")])


def test_separar_diff_tira_instrucoes_e_pastas_de_agente():
    diff = (
        novo_arquivo("pkg/ok.py", ["A = 1"])
        + muda_arquivo("docs/CLAUDE.md", "a", "b")
        + novo_arquivo(".agents/x.md", ["y"])
        + novo_arquivo("pkg/.gemini/z.md", ["w"])
    )
    mantido, removidos = pmc.separar_diff(diff)
    assert mantido == novo_arquivo("pkg/ok.py", ["A = 1"])
    assert len(removidos) == 3


def test_achados_listam_o_que_precisa_de_revisao_a_mao():
    diff = novo_arquivo("pkg/claude_util.py", ['NOME = "gemini"', "OK = 1"])
    encontrados = pmc.achados(diff, ["pkg/claude_util.py"])
    assert ("pkg/claude_util.py", "", "pkg/claude_util.py") in encontrados
    assert any(texto == 'NOME = "gemini"' for _, _, texto in encontrados)
    assert len(encontrados) == 2


def test_ficha_pre_marca_na_pelas_tarefas_reais():
    _, exercitados = pmc.ler_tarefa(RAIZ / "protocolo" / "tarefas" / "a-3.md")
    ficha = pmc.preencher_ficha(
        (RAIZ / "protocolo" / "avaliacao" / "ficha-avaliacao.md").read_text(), "0a1b2c3d", exercitados
    )
    marcados = {c for c in pmc.CRITERIOS if re.search(rf"\| {c} +\| n/a +\|", ficha)}
    assert marcados == {"Uso de abstrações existentes", "Padrão arquitetural"}
    for tarefa in (RAIZ / "protocolo" / "tarefas").glob("[ab]-*.md"):
        assert pmc.ler_tarefa(tarefa)[1]


def test_comentario_com_nome_do_agente_sai_e_o_codigo_fica(tmp_path):
    copia = tmp_path / "copia"
    commit = pmc.refazer(novo_arquivo("m.py", ["# Generated with Claude", 'x = "claude"', "y = 2"]), copia, None, None)
    assert pmc.tirar_assinaturas(copia, commit, "m.py") == [(1, "# Generated with Claude")]
    assert (copia / "m.py").read_text() == 'x = "claude"\ny = 2\n'
