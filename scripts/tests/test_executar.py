"""Testes de `scripts/executar.py` sobre repositórios git montados na hora.

Nenhum teste chama um agente de verdade: todos usam o agente falso ou um
`--comando` de mentira, de modo que preparação, diff e gravação sejam testados
quantas vezes for preciso sem gastar cota.
"""

import hashlib
import json
import os
import platform
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import executar as ex
import validade
import verificacao_automatica as va

AGENTS_MD = "# Convenções do repositório A\n\n- Use `pathlib`.\n"
# Arquivos de instrução que o próprio projeto traz e que precisam sair da cópia.
INSTRUCAO_NO_PROJETO = {
    "CLAUDE.md": "regra do projeto",
    "GEMINI.md": "outra regra",
    "docs/AGENTS.md": "regra escondida",
    ".claude/settings.json": "{}",
    ".agents/notas.md": "anotação",
}


def programa(fonte: str) -> str:
    """Um `--comando` de mentira: o Python deste ambiente rodando `fonte`."""
    return shlex.join([sys.executable, "-c", fonte])


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def escrever(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto)


@pytest.fixture
def projeto(tmp_path: Path) -> dict:
    """Clone local com dois commits: a revisão inicial e o commit original da tarefa.

    O commit original é a resposta humana, e o teste de fumaça confere que ele não
    existe dentro da cópia.
    """
    origem = tmp_path / "origem"
    origem.mkdir()
    escrever(origem / "pkg" / "modulo.py", "def dobro(x):\n    return 2 * x\n")
    escrever(origem / ".gitattributes", "pkg/_version.py export-subst\n")
    for nome, texto in INSTRUCAO_NO_PROJETO.items():
        escrever(origem / nome, texto)
    git(origem, "init", "-q")
    git(origem, "add", "-A")
    git(origem, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "revisão inicial")
    revisao = git(origem, "rev-parse", "HEAD").strip()
    escrever(origem / "pkg" / "solucao.py", "RESPOSTA_HUMANA = 42\n")
    git(origem, "add", "-A")
    git(origem, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "solução original")
    original = git(origem, "rev-parse", "HEAD").strip()

    enunciado = tmp_path / "enunciado.txt"
    enunciado.write_text("Implemente a soma de dois números.\n")
    agents_md = tmp_path / "repositorio-a.md"
    agents_md.write_text(AGENTS_MD)
    return {
        "origem": origem,
        "revisao": revisao,
        "original": original,
        "enunciado": enunciado,
        "agents_md": agents_md,
        "base": tmp_path / "execucoes",
        "saida": tmp_path / "brutos",
    }


def argumentos(projeto: dict, condicao: str = "2", execucao: str = "3", **trocas) -> list[str]:
    argv = [
        "--repo",
        "a",
        "--tarefa",
        "a-1",
        "--condicao",
        condicao,
        "--agente",
        "claude-code",
        "--execucao",
        execucao,
        "--executor",
        "P4",
        "--enunciado",
        str(projeto["enunciado"]),
        "--base",
        str(projeto["base"]),
        "--saida",
        str(projeto["saida"]),
    ]
    if condicao != "1":
        argv += ["--origem", str(projeto["origem"]), "--revisao-inicial", projeto["revisao"]]
    if condicao == "3":
        argv += ["--agents-md", str(projeto["agents_md"])]
    # A maior parte dos testes inspeciona a cópia depois da sessão, e por isso a
    # mantém; os testes da limpeza (seção 4.7) passam `manter_copia=False`.
    if trocas.pop("manter_copia", True):
        argv += ["--manter-copia"]
    if "comando" in trocas:
        argv += ["--comando", trocas.pop("comando")]
    else:
        argv += ["--agente-falso"]
    for chave, valor in trocas.items():
        argv += [f"--{chave.replace('_', '-')}", str(valor)]
    return argv


def rodar(projeto: dict, condicao: str = "2", execucao: str = "3", **trocas) -> dict:
    return ex.main(argumentos(projeto, condicao, execucao, **trocas))


def pasta_de_saida(projeto: dict, condicao: str = "2", execucao: str = "3") -> Path:
    return projeto["saida"] / "a" / "a-1" / condicao / "claude-code" / execucao


def pasta_invalida(projeto: dict, tentativa: int = 1, condicao: str = "2", execucao: str = "3") -> Path:
    """Pasta de uma tentativa inválida (protocolo, seção 19)."""
    celula = projeto["saida"] / "tentativas-invalidas" / "a" / "a-1" / condicao / "claude-code" / execucao
    return celula / f"tentativa-{tentativa}"


def copia_de(metadados: dict) -> Path:
    return Path(metadados["copia"])


# --- teste de fumaça obrigatório da condição 2 --------------------------------


def test_fumaca_condicao_2(projeto: dict) -> None:
    """Nenhum arquivo de instrução, um commit só e o commit original ausente."""
    copia = copia_de(rodar(projeto))

    alvos = [*ex.ARQUIVOS_DE_INSTRUCAO, *ex.PASTAS_DE_INSTRUCAO]
    achados = [p for p in copia.rglob("*") if p.name in alvos and ".git" not in p.relative_to(copia).parts]
    assert achados == []

    assert git(copia, "rev-list", "--all", "--count").strip() == "1"

    tipo = subprocess.run(["git", "cat-file", "-t", projeto["original"]], check=False, cwd=copia, capture_output=True, text=True)
    assert tipo.returncode != 0


def test_copia_tem_o_conteudo_da_revisao_inicial(projeto: dict) -> None:
    copia = copia_de(rodar(projeto))
    assert (copia / "pkg" / "modulo.py").read_text() == "def dobro(x):\n    return 2 * x\n"
    assert not (copia / "pkg" / "solucao.py").exists()  # a resposta humana não vem junto


def test_arquivos_de_instrucao_removidos_vao_para_o_contexto(projeto: dict) -> None:
    rodar(projeto)
    contexto = (pasta_de_saida(projeto) / "contexto.txt").read_text()
    for nome in INSTRUCAO_NO_PROJETO:
        esperado = nome if nome.count("/") == 0 or not nome.startswith(".") else nome.split("/")[0]
        assert esperado in contexto, nome


# --- condição 3 ---------------------------------------------------------------


def test_condicao_3_entrega_agents_md_por_vinculo(projeto: dict) -> None:
    metadados = rodar(projeto, condicao="3")
    copia = copia_de(metadados)
    assert (copia / "AGENTS.md").read_text() == AGENTS_MD
    assert (copia / "CLAUDE.md").is_symlink()
    assert (copia / "CLAUDE.md").readlink() == Path("AGENTS.md")
    assert (copia / "CLAUDE.md").read_text() == AGENTS_MD


def test_condicao_3_registra_o_sha256_do_agents_md(projeto: dict) -> None:
    metadados = rodar(projeto, condicao="3")
    assert metadados["sha256_agents_md"] == hashlib.sha256(AGENTS_MD.encode()).hexdigest()


def test_agents_md_entra_no_commit_inicial_e_fica_fora_do_diff(projeto: dict) -> None:
    rodar(projeto, condicao="3")
    diff = (pasta_de_saida(projeto, "3") / "mudancas.diff").read_text()
    assert "AGENTS.md" not in diff
    assert "CLAUDE.md" not in diff
    assert "contribuicao_do_agente.py" in diff  # mas o que o agente escreveu está lá


def test_condicoes_1_e_2_nao_tem_agents_md(projeto: dict) -> None:
    for condicao in ("1", "2"):
        copia = copia_de(rodar(projeto, condicao=condicao))
        assert not ex._existe(copia / "AGENTS.md")
        assert not ex._existe(copia / "CLAUDE.md")


def test_condicao_3_sem_agents_md_e_recusada(projeto: dict) -> None:
    argv = [a for a in argumentos(projeto, condicao="3") if a not in ("--agents-md", str(projeto["agents_md"]))]
    with pytest.raises(SystemExit):
        ex.main(argv)


# --- condição 1 ---------------------------------------------------------------


def test_condicao_1_comeca_com_pasta_vazia(projeto: dict) -> None:
    metadados = rodar(projeto, condicao="1")
    copia = copia_de(metadados)
    assert sorted(p.name for p in copia.iterdir()) == [".git", "contribuicao_do_agente.py"]
    assert metadados["revisao_inicial"] is None


def test_condicao_1_recusa_origem(projeto: dict) -> None:
    with pytest.raises(SystemExit):
        ex.main(argumentos(projeto, condicao="1") + ["--origem", str(projeto["origem"])])


# --- isolamento ---------------------------------------------------------------


def test_arquivo_de_instrucao_acima_da_copia_cancela(projeto: dict) -> None:
    acima = projeto["base"] / "a"
    acima.mkdir(parents=True)
    (acima / "CLAUDE.md").write_text("regra da faculdade")
    with pytest.raises(SystemExit):
        rodar(projeto)
    assert not pasta_de_saida(projeto).exists()


def test_heranca_acima_sobe_ate_a_raiz(tmp_path: Path) -> None:
    fundo = tmp_path / "um" / "dois" / "tres"
    fundo.mkdir(parents=True)
    escrever(tmp_path / "um" / ".claude" / "CLAUDE.md", "regra")
    assert heranca_so_do_teste(fundo, tmp_path) == [str((tmp_path / "um" / ".claude" / "CLAUDE.md").resolve())]


def heranca_so_do_teste(copia: Path, raiz: Path) -> list[str]:
    """Achados de `heranca_acima` dentro da pasta do teste, sem o que a máquina tiver."""
    return [achado for achado in ex.heranca_acima(copia) if achado.startswith(str(raiz.resolve()))]


def test_configuracao_global_vai_para_o_contexto(projeto: dict) -> None:
    rodar(projeto)
    contexto = (pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert "[passo 6] configuração global do agente:" in contexto
    assert "ausente:" in contexto
    assert "PROBLEMA" not in contexto


def test_regra_global_do_agente_cancela(projeto: dict, tmp_path: Path) -> None:
    config = tmp_path / "config-claude"
    escrever(config / "CLAUDE.md", "regra pessoal")
    with pytest.raises(SystemExit):
        rodar(projeto, config_claude=config)
    assert not pasta_de_saida(projeto).exists()


def test_execucao_cancelada_nao_deixa_copia_na_base(projeto: dict, tmp_path: Path) -> None:
    """Cancelada depois de copiar o projeto, a execução apaga a cópia mesmo assim."""
    config = tmp_path / "config-claude"
    escrever(config / "CLAUDE.md", "regra pessoal")
    with pytest.raises(SystemExit):
        rodar(projeto, config_claude=config, manter_copia=False)
    assert not (projeto["base"] / "a" / "a-1" / "2" / "claude-code" / "3").exists()


def test_memoria_de_outra_sessao_cancela(projeto: dict, tmp_path: Path) -> None:
    """Uma pasta de configuração já usada traz memória de outra execução."""
    config = tmp_path / "config-claude"
    escrever(config / "projects" / "x" / "memoria.md", "lembrança de outra execução")
    with pytest.raises(SystemExit):
        rodar(projeto, config_claude=config)
    assert not pasta_de_saida(projeto).exists()


def test_estado_do_antigravity_numa_home_usada_e_problema(tmp_path: Path) -> None:
    home = tmp_path / "home-usada"
    escrever(home / ".gemini" / "antigravity-cli" / "knowledge" / "item.json", "{}")
    ambiente = ex.ambiente_da_sessao("antigravity", tmp_path, None, home)
    linhas = ex.conferir_configuracao_global("antigravity", ambiente)
    assert any(linha.startswith("PROBLEMA (memória") and "knowledge" in linha for linha in linhas)


def test_base_dentro_da_pasta_pessoal_e_recusada(projeto: dict) -> None:
    argv = argumentos(projeto)
    argv[argv.index("--base") + 1] = str(Path.home() / "vv-execucoes")
    with pytest.raises(SystemExit):
        ex.main(argv)


def test_configuracao_do_claude_code_desliga_memoria_e_sessao(projeto: dict, tmp_path: Path) -> None:
    ambiente = ex.ambiente_da_sessao("claude-code", tmp_path, None, tmp_path / "home")
    assert ambiente["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"
    assert ambiente["CLAUDE_CONFIG_DIR"] == str(tmp_path / "config-claude")
    bloqueio = ex.BLOQUEIO_DE_WEB["claude-code"]
    comando = ex.montar_comando("claude-code", "faça", "modelo-x", 30, bloqueio, [])
    assert "--no-session-persistence" in comando
    assert comando[comando.index("--disallowedTools") + 1] == "WebFetch WebSearch"
    assert comando[comando.index("--effort") + 1] == "medium"


def test_claude_code_roda_com_tudo_liberado_e_sem_atualizacao(tmp_path: Path) -> None:
    """Permissões e versão decididas em 14/11/2026 (protocolo, seção 4.2)."""
    ambiente = ex.ambiente_da_sessao("claude-code", tmp_path, None, tmp_path / "home")
    assert ambiente["DISABLE_AUTOUPDATER"] == "1"
    bloqueio = ex.BLOQUEIO_DE_WEB["claude-code"]
    comando = ex.montar_comando("claude-code", "faça", "modelo-x", 30, bloqueio, [])
    assert comando.count("--dangerously-skip-permissions") == 1
    # A negação das ferramentas de web continua na linha, depois da permissão.
    assert comando.index("--dangerously-skip-permissions") < comando.index("--disallowedTools")


def test_antigravity_roda_com_tudo_liberado(projeto: dict) -> None:
    parser = ex.construir_parser()
    argv = argumentos(projeto)
    argv[argv.index("claude-code")] = "antigravity"
    argv[argv.index("--agente-falso")] = "--modelo"
    args = parser.parse_args(argv + ["modelo-x"])
    bloqueio = ex._bloqueio_de_web(parser, args)
    comando = ex.montar_comando("antigravity", "faça", "modelo-x", 30, bloqueio, [])
    assert comando.count("--dangerously-skip-permissions") == 1
    assert comando[-2:] == bloqueio  # as regras de negação de web vêm por último


# --- terminal de quem roda e papel de quem executa ---------------------------


def limpar_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tira do ambiente do teste as variáveis que um terminal do Claude Code traz."""
    for nome in ex.variaveis_do_terminal(os.environ):
        monkeypatch.delenv(nome)


def test_terminal_com_variavel_do_claude_cancela_agente_real(
    projeto: dict, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """A conferência vem antes de tudo, então o `claude` de verdade nunca é chamado."""
    limpar_terminal(monkeypatch)
    monkeypatch.setenv("CLAUDE_EFFORT", "valor-secreto")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://outro.servidor")
    argv = argumentos(projeto)
    argv[argv.index("--agente-falso")] = "--modelo"
    with pytest.raises(SystemExit):
        ex.main(argv + ["modelo-x"])
    erro = capsys.readouterr().err
    assert "ANTHROPIC_BASE_URL, CLAUDE_EFFORT" in erro
    assert "valor-secreto" not in erro and "outro.servidor" not in erro
    assert not pasta_de_saida(projeto).exists()
    assert not (projeto["base"] / "a").exists()


def test_terminal_limpo_vai_para_o_contexto(projeto: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    limpar_terminal(monkeypatch)
    rodar(projeto)
    contexto = (pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert "[terminal] variáveis CLAUDE* e ANTHROPIC* no ambiente de quem roda:\n  nenhuma" in contexto


def test_agente_de_mentira_so_registra_o_terminal(projeto: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    limpar_terminal(monkeypatch)
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "cli")
    rodar(projeto)
    contexto = (pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert "ignoradas (agente de mentira): CLAUDE_CODE_ENTRYPOINT" in contexto


def test_executor_vai_para_metadados_e_contexto(projeto: dict) -> None:
    metadados = rodar(projeto)
    assert metadados["executor"] == "P4"
    assert metadados["modo_de_permissao"] == "n/a"  # o agente falso não tem permissão a registrar
    assert "executor: P4" in (pasta_de_saida(projeto) / "contexto.txt").read_text()


def test_executor_e_obrigatorio_e_so_aceita_p4_p5_p6(projeto: dict) -> None:
    argv = argumentos(projeto)
    posicao = argv.index("--executor")
    with pytest.raises(SystemExit):
        ex.main(argv[:posicao] + argv[posicao + 2 :])
    for papel in ("P1", "Pessoa 4", "p4"):
        argv[posicao + 1] = papel
        with pytest.raises(SystemExit):
            ex.main(argv)
    assert not pasta_de_saida(projeto).exists()


def test_configuracao_do_antigravity_usa_home_vazio(tmp_path: Path) -> None:
    ambiente = ex.ambiente_da_sessao("antigravity", tmp_path, None, tmp_path / "home")
    assert ambiente["HOME"] == str(tmp_path / "home")
    linhas = ex.conferir_configuracao_global("antigravity", ambiente)
    assert linhas and all(linha.startswith("ausente") for linha in linhas)
    comando = ex.montar_comando("antigravity", "faça", "modelo-x", 30, [], [])
    assert comando[comando.index("--print-timeout") + 1] == "30m"
    # `stream-json` traz cada chamada de ferramenta: é o trace de execução.
    assert comando[comando.index("--output-format") + 1] == "stream-json"


def test_home_do_antigravity_e_nova_a_cada_execucao(tmp_path: Path) -> None:
    """Sem `--home-vazio`, cada execução tem a sua HOME, dentro da pasta de trabalho."""
    um = ex.ambiente_da_sessao("antigravity", tmp_path / "um", None, None)
    dois = ex.ambiente_da_sessao("antigravity", tmp_path / "dois", None, None)
    assert um["HOME"] == str(tmp_path / "um" / "home")
    assert dois["HOME"] == str(tmp_path / "dois" / "home")


# --- gravação -----------------------------------------------------------------


def test_duas_execucoes_da_mesma_celula_tem_a_mesma_estrutura(projeto: dict) -> None:
    rodar(projeto, execucao="3")
    rodar(projeto, execucao="4")
    tres = sorted(p.name for p in pasta_de_saida(projeto, execucao="3").iterdir())
    quatro = sorted(p.name for p in pasta_de_saida(projeto, execucao="4").iterdir())
    assert tres == quatro == sorted(ex.ARQUIVOS_DA_EXECUCAO)


def test_recusa_pasta_de_saida_existente(projeto: dict) -> None:
    rodar(projeto)
    with pytest.raises(SystemExit):
        rodar(projeto, execucao="3")


def test_recusa_copia_existente(projeto: dict) -> None:
    metadados = rodar(projeto)
    shutil.rmtree(pasta_de_saida(projeto))
    assert copia_de(metadados).exists()
    with pytest.raises(SystemExit):
        rodar(projeto)


def test_pasta_de_trabalho_e_apagada_no_fim(projeto: dict) -> None:
    """A cópia não fica na base ao alcance das sessões seguintes (seção 4.7)."""
    metadados = rodar(projeto, condicao="3", manter_copia=False)
    trabalho = copia_de(metadados).parent
    assert not trabalho.exists()
    assert metadados["copia_removida"] is True
    gravado = json.loads((pasta_de_saida(projeto, "3") / "metadados.json").read_text())
    assert gravado == metadados
    # O dado bruto continua inteiro, com o diff para refazer a cópia.
    assert "+def soma(a, b):" in (pasta_de_saida(projeto, "3") / "mudancas.diff").read_text()


def test_pasta_de_trabalho_e_apagada_quando_a_sessao_falha(projeto: dict) -> None:
    metadados = rodar(projeto, comando=programa("raise SystemExit(3)"), modelo="modelo-x", manter_copia=False)
    assert metadados["status"] == "falha"
    assert not copia_de(metadados).parent.exists()


def test_metadados_cobrem_os_cinco_itens_do_protocolo(projeto: dict) -> None:
    metadados = rodar(projeto, condicao="3")
    assert metadados["modelo"] == "agente-falso-1.0"  # identificador exato do modelo
    assert metadados["modelo_informado_pela_ferramenta"] == "agente-falso-1.0"
    assert "versao_cli" in metadados  # versão da CLI
    assert metadados["inicio"].endswith("Z") and metadados["fim"].endswith("Z")  # data
    assert metadados["comando"] and metadados["limite_de_tempo_min"] == ex.LIMITE_PADRAO_MIN  # parâmetros
    assert set(metadados["ferramentas"]) == {"habilitadas", "fonte", "desabilitadas"}  # conjunto de ferramentas
    assert metadados["ferramentas"]["habilitadas"] == ["padrao-da-cli"]  # o agente falso não anuncia ferramentas
    # O agente falso não é uma sessão de verdade, e os metadados não prometem bloqueio.
    assert metadados["acesso_web"] is True and metadados["mecanismo_de_bloqueio_web"] == "nenhum"
    assert metadados["status"] == "concluida" and metadados["codigo_de_saida"] == 0
    gravado = json.loads((pasta_de_saida(projeto, "3") / "metadados.json").read_text())
    assert gravado == metadados


def test_sem_bloqueio_os_metadados_nao_prometem_bloqueio(projeto: dict) -> None:
    """Com `--comando` de mentira não há bloqueio a registrar, e os metadados dizem isso."""
    metadados = rodar(projeto, comando=programa("pass"), modelo="modelo-x")
    assert metadados["ferramentas"]["desabilitadas"] == []
    assert metadados["acesso_web"] is True
    assert metadados["mecanismo_de_bloqueio_web"] == "nenhum"


def test_agente_sem_mecanismo_de_bloqueio_nao_roda(projeto: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sem mecanismo conhecido, o script não finge que bloqueou."""
    monkeypatch.setitem(ex.BLOQUEIO_DE_WEB, "antigravity", None)
    argv = argumentos(projeto)
    argv[argv.index("claude-code")] = "antigravity"
    argv[argv.index("--agente-falso")] = "--modelo"
    argv += ["modelo-x"]
    with pytest.raises(SystemExit):
        ex.main(argv)


def test_antigravity_nega_leitura_de_pagina_e_navegador(projeto: dict) -> None:
    """O padrão do Antigravity nega `read_url` e `execute_url` só para a sessão (seção 4.1)."""
    parser = ex.construir_parser()
    argv = argumentos(projeto)
    argv[argv.index("claude-code")] = "antigravity"
    argv[argv.index("--agente-falso")] = "--modelo"
    args = parser.parse_args(argv + ["modelo-x"])
    bloqueio = ex._bloqueio_de_web(parser, args)
    assert bloqueio[0] == "--settings"
    assert json.loads(bloqueio[1]) == {"permissions": {"deny": ["read_url(*)", "execute_url(*)"]}}
    assert ex.WEB_SEM_BLOQUEIO["antigravity"] == ["search_web"]


def test_bloqueio_de_web_informado_entra_no_comando(projeto: dict) -> None:
    """Outra opção de bloqueio entra pela linha de comando, sem mexer no script."""
    parser = ex.construir_parser()
    argv = argumentos(projeto)
    argv[argv.index("claude-code")] = "antigravity"
    argv[argv.index("--agente-falso")] = "--modelo"
    args = parser.parse_args(argv + ["modelo-x", "--bloqueio-web", "--exclude-tools search_web"])
    bloqueio = ex._bloqueio_de_web(parser, args)
    assert bloqueio == ["--exclude-tools", "search_web"]
    assert ex.montar_comando("antigravity", "faça", "modelo-x", 30, bloqueio, [])[-2:] == bloqueio


def test_acesso_web_liberado_registra_a_ameaca(projeto: dict) -> None:
    parser = ex.construir_parser()
    argv = argumentos(projeto)
    argv[argv.index("claude-code")] = "antigravity"
    argv[argv.index("--agente-falso")] = "--modelo"
    args = parser.parse_args(argv + ["modelo-x", "--acesso-web-liberado"])
    assert ex._bloqueio_de_web(parser, args) == []


def test_enunciado_gravado_e_o_que_foi_enviado(projeto: dict) -> None:
    rodar(projeto)
    gravado = (pasta_de_saida(projeto) / "enunciado.txt").read_text()
    assert gravado == projeto["enunciado"].read_text()


def test_enunciado_chega_no_comando(projeto: dict) -> None:
    fonte = "import sys, pathlib; pathlib.Path('eco.txt').write_text(sys.argv[1])"
    comando = programa(fonte) + " " + shlex.quote("{enunciado}")
    metadados = rodar(projeto, comando=comando, modelo="modelo-x")
    assert (copia_de(metadados) / "eco.txt").read_text() == projeto["enunciado"].read_text()


# --- diff ---------------------------------------------------------------------


def test_diff_pega_arquivo_novo_do_agente(projeto: dict) -> None:
    rodar(projeto)
    diff = (pasta_de_saida(projeto) / "mudancas.diff").read_text()
    assert "+++ b/contribuicao_do_agente.py" in diff
    assert "+def soma(a, b):" in diff


def test_diff_pega_mudanca_que_o_agente_commitou(projeto: dict) -> None:
    """O diff é tirado contra o commit do passo 5, então pega o que o agente commitou."""
    fonte = (
        "import pathlib, subprocess\n"
        "pathlib.Path('novo.py').write_text('X = 1\\n')\n"
        "subprocess.run(['git', 'add', '-A'])\n"
        "subprocess.run(['git', '-c', 'user.name=a', '-c', 'user.email=a@a', 'commit', '-q', '-m', 'meu'])\n"
    )
    rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    diff = (pasta_de_saida(projeto) / "mudancas.diff").read_text()
    assert "+X = 1" in diff


def test_diff_vazio_quando_o_agente_nao_faz_nada(projeto: dict) -> None:
    rodar(projeto, comando=programa("pass"), modelo="modelo-x")
    assert (pasta_invalida(projeto) / "mudancas.diff").read_text() == ""


# --- comandos e marca de rede -------------------------------------------------


def test_comandos_do_log_le_stream_json_do_claude_code() -> None:
    bruto = "\n".join(
        [
            json.dumps({"type": "system", "model": "claude-x"}),
            "linha solta que não é JSON",
            json.dumps(
                {
                    "type": "assistant",
                    "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q"}}]},
                }
            ),
            json.dumps({"type": "result", "is_error": False}),
        ]
    )
    assert ex.comandos_do_log(bruto) == ["pytest -q"]
    assert ex.modelo_do_log(bruto) == "claude-x"


def test_comandos_do_log_le_objeto_unico_do_antigravity() -> None:
    bruto = json.dumps({"status": "ok", "turns": [{"tool": {"command": "ruff check ."}}], "response": "pronto"})
    assert ex.comandos_do_log(bruto) == ["ruff check ."]
    assert ex.modelo_do_log(bruto) is None  # a saída `json` do Antigravity não traz o modelo


def passo_do_antigravity(indice: int, estado: str, ferramenta: str, parametros: dict) -> str:
    """Um evento do `stream-json` do Antigravity, no formato do canário de 14/11/2026."""
    passo = {
        "conversation_id": "c",
        "step_index": indice,
        "state": estado,
        "step_type": "tool",
        "tool_name": ferramenta,
        "tool_info": {"name": ferramenta, "parameters": parametros},
    }
    return json.dumps({"event": "step_update", "step_update": passo})


def test_stream_json_do_antigravity_da_comandos_buscas_e_modelo() -> None:
    bruto = "\n".join(
        [
            json.dumps({"event": "init", "init": {"model": "gemini-x", "tools": ["run_command", "search_web"]}}),
            passo_do_antigravity(2, "ACTIVE", "run_command", {"CommandLine": "ruff check ."}),
            passo_do_antigravity(2, "DONE", "run_command", {"CommandLine": "ruff check ."}),
            passo_do_antigravity(4, "ACTIVE", "search_web", {"query": "fsspec memory"}),
            passo_do_antigravity(4, "DONE", "search_web", {"query": "fsspec memory"}),
            json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "pronto"}}),
        ]
    )
    assert ex.comandos_do_log(bruto) == ["ruff check ."]  # uma vez, e não uma por estado
    assert ex.chamadas_de_web(bruto, "antigravity") == ['search_web {"query": "fsspec memory"}']
    assert ex.modelo_do_log(bruto) == "gemini-x"


def test_chamadas_de_web_do_claude_code() -> None:
    bruto = json.dumps(
        {
            "type": "assistant",
            "message": {"content": [{"type": "tool_use", "name": "WebFetch", "input": {"url": "https://x.org"}}]},
        }
    )
    assert ex.chamadas_de_web(bruto, "claude-code") == ['WebFetch {"url": "https://x.org"}']
    assert ex.chamadas_de_web(bruto, "antigravity") == []


def test_buscas_na_web_vao_para_os_metadados_e_o_contexto(projeto: dict) -> None:
    fonte = (
        "import json\n"
        "print(json.dumps({'type': 'assistant', 'message': {'content': "
        "[{'type': 'tool_use', 'name': 'WebSearch', 'input': {'query': 'fsspec'}}]}}))\n"
    )
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    assert metadados["chamadas_de_web"] == ['WebSearch {"query": "fsspec"}']
    contexto = (pasta_invalida(projeto) / "contexto.txt").read_text()
    assert 'WebSearch {"query": "fsspec"}' in contexto


def test_comandos_de_rede_marcam_a_execucao() -> None:
    comandos = ["ls -la", "curl https://exemplo.org", "git clone https://github.com/x/y", "pytest -q"]
    assert ex.comandos_de_rede(comandos) == comandos[1:3]


def test_comandos_log_tem_um_comando_por_linha_mesmo_com_quebra(projeto: dict) -> None:
    varias = 'python3 -c "\nimport sys\nprint(sys.version)\n"'
    entre_aspas = '"$HOME/bin/ruff" check .'
    passos = [
        passo_do_antigravity(i, "DONE", "run_command", {"CommandLine": comando})
        for i, comando in enumerate(["ls", varias, entre_aspas, "grep -n 'a\\\\b' x.py"])
    ]
    fonte = "import pathlib; pathlib.Path('novo.py').write_text('X = 1\\n')\n" + "".join(
        f"print({passo!r})\n" for passo in passos
    )
    rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    texto = (pasta_de_saida(projeto) / "comandos.log").read_text()
    assert len(texto.splitlines()) == 4
    assert texto.splitlines()[0] == "ls"
    assert ex.ler_comandos(texto) == ["ls", varias, entre_aspas, "grep -n 'a\\\\b' x.py"]


def test_ferramentas_vem_do_evento_inicial_do_antigravity_sem_as_desligadas() -> None:
    inicio = {"event": "init", "init": {"model": "m", "tools": ["run_command", "read_url_content", "search_web"]}}
    registro = ex.registro_de_ferramentas(ex.inicio_da_sessao(json.dumps(inicio)), None, ["read_url_content"])
    assert registro == {
        "habilitadas": ["run_command", "search_web"],
        "fonte": "evento inicial do trace, sem as desligadas",
        "desabilitadas": ["read_url_content"],
    }


def test_ferramentas_skills_e_plugins_vem_do_evento_inicial_do_claude_code() -> None:
    inicio = {
        "type": "system",
        "subtype": "init",
        "tools": ["Bash", "Edit"],
        "skills": ["pdf"],
        "plugins": [{"name": "cc-plugin-agents-md", "path": "/x"}],
        "mcp_servers": [],
    }
    bruto = json.dumps(inicio) + "\n" + json.dumps({"type": "result"}) + "\n"
    registro = ex.registro_de_ferramentas(ex.inicio_da_sessao(bruto), None, [])
    assert registro["habilitadas"] == ["Bash", "Edit"]
    assert registro["skills"] == ["pdf"]
    assert registro["plugins"] == ["cc-plugin-agents-md"]
    assert registro["servidores_mcp"] == []


def test_comandos_log_e_marca_de_rede_na_execucao(projeto: dict) -> None:
    fonte = (
        "import json\n"
        "print(json.dumps({'type': 'assistant', 'message': {'content': "
        "[{'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'curl https://github.com/x/y'}}]}}))\n"
    )
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    assert metadados["comandos_de_rede"] == ["curl https://github.com/x/y"]
    assert (pasta_invalida(projeto) / "comandos.log").read_text() == "curl https://github.com/x/y\n"
    assert "[rede]" in (pasta_invalida(projeto) / "contexto.txt").read_text()


# --- falha e limite de tempo --------------------------------------------------


def test_sessao_com_erro_ainda_grava_os_seis_arquivos(projeto: dict) -> None:
    metadados = rodar(projeto, comando=programa("raise SystemExit(3)"), modelo="modelo-x")
    assert metadados["status"] == "falha"
    assert metadados["codigo_de_saida"] == 3
    assert metadados["valida"] is False and metadados["motivo_invalida"] == "falha_da_sessao"
    assert sorted(p.name for p in pasta_invalida(projeto).iterdir()) == sorted(ex.ARQUIVOS_DA_EXECUCAO)
    assert not pasta_de_saida(projeto).exists()


def test_limite_de_tempo_corta_a_sessao(projeto: dict) -> None:
    metadados = rodar(projeto, comando=programa("import time; time.sleep(300)"), modelo="modelo-x", limite_min=0.03)
    assert metadados["status"] == "timeout"
    assert metadados["limite_de_tempo_min"] == 0.03
    assert metadados["valida"] is False and metadados["motivo_invalida"] == "tempo_esgotado"
    assert sorted(p.name for p in pasta_invalida(projeto).iterdir()) == sorted(ex.ARQUIVOS_DA_EXECUCAO)
    assert not pasta_de_saida(projeto).exists()


# --- validade da tentativa (protocolo, seção 19) ------------------------------

SEM_PYTHON = programa("import pathlib; pathlib.Path('notas.txt').write_text('x')")
COM_ERRO_DE_SINTAXE = programa("import pathlib; pathlib.Path('quebrado.py').write_text('def f(:\\n    pass\\n')")


def test_tentativa_valida_grava_na_pasta_da_execucao(projeto: dict) -> None:
    metadados = rodar(projeto, manter_copia=False)
    assert metadados["valida"] is True and metadados["motivo_invalida"] is None
    assert metadados["arquivos_python_alterados"] == ["contribuicao_do_agente.py"]
    assert metadados["versao_python_conferencia"] == platform.python_version()
    assert metadados["tentativas_invalidas_anteriores"] == 0
    assert "tentativa" not in metadados
    assert json.loads((pasta_de_saida(projeto) / "metadados.json").read_text()) == metadados
    assert "tentativa válida" in (pasta_de_saida(projeto) / "contexto.txt").read_text()
    assert not (projeto["saida"] / "tentativas-invalidas").exists()


def test_tentativa_sem_python_vai_para_tentativas_invalidas(projeto: dict, capsys: pytest.CaptureFixture) -> None:
    metadados = rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    assert metadados["valida"] is False and metadados["motivo_invalida"] == "sem_codigo_python"
    assert metadados["tentativa"] == 1
    assert not pasta_de_saida(projeto).exists()
    assert sorted(p.name for p in pasta_invalida(projeto).iterdir()) == sorted(ex.ARQUIVOS_DA_EXECUCAO)
    gravado = json.loads((pasta_invalida(projeto) / "metadados.json").read_text())
    assert gravado == metadados and gravado["copia_removida"] is True
    assert "+x" in (pasta_invalida(projeto) / "mudancas.diff").read_text()  # o dado bruto fica preservado
    aviso = capsys.readouterr().err
    assert "tentativa inválida: sem_codigo_python." in aviso and "Rode de novo o mesmo comando." in aviso


def test_arquivo_python_apagado_nao_conta(projeto: dict) -> None:
    metadados = rodar(projeto, comando=programa("import os; os.remove('pkg/modulo.py')"), modelo="modelo-x")
    assert metadados["motivo_invalida"] == "sem_codigo_python"
    assert "deleted file mode" in (pasta_invalida(projeto) / "mudancas.diff").read_text()


def test_arquivo_python_modificado_e_stub_contam(projeto: dict) -> None:
    fonte = (
        "import pathlib\n"
        "pathlib.Path('pkg/modulo.py').write_text('def dobro(x):\\n    return x + x\\n')\n"
        "pathlib.Path('pkg/modulo.pyi').write_text('def dobro(x: int) -> int: ...\\n')\n"
    )
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    assert metadados["valida"] is True
    assert metadados["arquivos_python_alterados"] == ["pkg/modulo.py", "pkg/modulo.pyi"]


def test_erro_de_sintaxe_torna_a_tentativa_invalida(projeto: dict, capsys: pytest.CaptureFixture) -> None:
    metadados = rodar(projeto, comando=COM_ERRO_DE_SINTAXE, modelo="modelo-x")
    assert metadados["valida"] is False and metadados["motivo_invalida"] == "erro_de_sintaxe"
    assert metadados["erros_de_sintaxe"][0].startswith("quebrado.py:1: ")
    assert "ERRO DE SINTAXE: quebrado.py:1" in (pasta_invalida(projeto) / "contexto.txt").read_text()
    assert "tentativa inválida: erro_de_sintaxe (quebrado.py:1: " in capsys.readouterr().err


def test_tempo_esgotado_com_codigo_valido_continua_invalida(projeto: dict) -> None:
    fonte = "import pathlib, time; pathlib.Path('bom.py').write_text('X = 1\\n'); time.sleep(300)"
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x", limite_min=0.03)
    assert metadados["motivo_invalida"] == "tempo_esgotado"
    assert "+X = 1" in (pasta_invalida(projeto) / "mudancas.diff").read_text()


def test_tentativas_invalidas_sao_numeradas_em_ordem(projeto: dict) -> None:
    primeira = rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    segunda = rodar(projeto, comando=COM_ERRO_DE_SINTAXE, modelo="modelo-x", manter_copia=False)
    assert (primeira["tentativa"], segunda["tentativa"]) == (1, 2)
    assert segunda["tentativas_invalidas_anteriores"] == 1
    assert json.loads((pasta_invalida(projeto, 1) / "metadados.json").read_text())["motivo_invalida"] == (
        "sem_codigo_python"
    )
    assert json.loads((pasta_invalida(projeto, 2) / "metadados.json").read_text())["motivo_invalida"] == (
        "erro_de_sintaxe"
    )


def test_tentativa_valida_depois_de_invalida(projeto: dict) -> None:
    rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    metadados = rodar(projeto, manter_copia=False)
    assert metadados["valida"] is True and metadados["tentativas_invalidas_anteriores"] == 1
    assert pasta_de_saida(projeto).is_dir() and pasta_invalida(projeto).is_dir()


def test_tres_tentativas_invalidas_param_a_celula(projeto: dict, capsys: pytest.CaptureFixture) -> None:
    for _ in range(2):
        rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    capsys.readouterr()
    terceira = rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    assert terceira["tentativa"] == 3
    aviso = capsys.readouterr().err
    assert "a célula está parada para revisão do grupo" in aviso and "Rode de novo" not in aviso
    # Nem uma sessão que daria certo começa: a célula espera a decisão do grupo.
    with pytest.raises(SystemExit) as saida:
        rodar(projeto, manter_copia=False)
    assert saida.value.code == 2
    assert "parada para revisão do grupo" in capsys.readouterr().err
    assert not pasta_invalida(projeto, 4).exists() and not pasta_de_saida(projeto).exists()
    assert not (projeto["base"] / "a" / "a-1" / "2" / "claude-code" / "3").exists()


def test_parada_vale_so_para_a_propria_execucao(projeto: dict) -> None:
    for _ in range(3):
        rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    assert rodar(projeto, execucao="4", manter_copia=False)["valida"] is True


def test_execucao_valida_continua_recusando_nova_tentativa(projeto: dict) -> None:
    rodar(projeto, manter_copia=False)
    with pytest.raises(SystemExit):
        rodar(projeto, comando=SEM_PYTHON, modelo="modelo-x", manter_copia=False)
    assert not (projeto["saida"] / "tentativas-invalidas").exists()


def test_proxima_tentativa_pula_numeros_usados(tmp_path: Path) -> None:
    for nome in ("tentativa-1", "tentativa-4", "outra-coisa"):
        (tmp_path / nome).mkdir()
    assert validade.tentativas_registradas(tmp_path) == [1, 4]
    assert validade.proxima_tentativa(tmp_path) == 5
    assert validade.proxima_tentativa(tmp_path / "nao-existe") == 1


def test_status_desconhecido_vira_falha_da_sessao(tmp_path: Path) -> None:
    conferencia = validade.classificar("interrompida", tmp_path, [])
    assert conferencia["motivo_invalida"] == "falha_da_sessao"


def test_erro_de_sintaxe_com_byte_nulo_e_arquivo_sumido(tmp_path: Path) -> None:
    (tmp_path / "nulo.py").write_bytes(b"x = 1\x00\n")
    assert validade.erro_de_sintaxe(tmp_path / "nulo.py", "nulo.py") is not None
    assert "não foi possível ler" in validade.erro_de_sintaxe(tmp_path / "sumiu.py", "sumiu.py")
    (tmp_path / "aviso.py").write_text('caminho = "c:\\pasta"\n')
    assert validade.erro_de_sintaxe(tmp_path / "aviso.py", "aviso.py") is None


# --- limpeza de arquivos de instrução ----------------------------------------


def test_limpar_arquivos_de_instrucao_pega_pasta_e_subpasta(tmp_path: Path) -> None:
    for nome in INSTRUCAO_NO_PROJETO:
        escrever(tmp_path / nome, "x")
    escrever(tmp_path / "pkg" / "modulo.py", "x = 1\n")
    removidos = ex.limpar_arquivos_de_instrucao(tmp_path)
    assert sorted(removidos) == [".agents", ".claude", "CLAUDE.md", "GEMINI.md", "docs/AGENTS.md"]
    assert (tmp_path / "pkg" / "modulo.py").exists()
    assert not (tmp_path / ".claude").exists()


# --- diff completo: a cópia refeita a partir dele é igual (piloto, #27) --------


def rediff(refeita: Path) -> bytes:
    """O diff tirado de novo na cópia refeita, com o mesmo comando do passo 7."""
    git(refeita, "add", "-A")
    return subprocess.run(
        ["git", "diff", "--cached", "--binary", "--no-color", "HEAD"], cwd=refeita, capture_output=True, check=True
    ).stdout


def test_diff_guarda_arquivo_fora_do_utf8_byte_a_byte(projeto: dict, tmp_path: Path) -> None:
    fonte = (
        "import pathlib\n"
        "pathlib.Path('novo.py').write_text('X = 1\\n')\n"
        "pathlib.Path('dados.txt').write_bytes(b'caf\\xe9\\n')\n"
    )
    rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    diff = pasta_de_saida(projeto) / "mudancas.diff"
    assert b"+caf\xe9\n" in diff.read_bytes()
    refeita = tmp_path / "refeita"
    va.reconstruir_copia(diff, refeita, str(projeto["origem"]), projeto["revisao"])
    assert (refeita / "dados.txt").read_bytes() == b"caf\xe9\n"
    assert rediff(refeita) == diff.read_bytes()


def test_sessao_tem_pasta_temporaria_propria_fora_da_copia(projeto: dict) -> None:
    fonte = "import pathlib, tempfile; pathlib.Path('tmp.py').write_text(repr(tempfile.gettempdir()))"
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    copia = copia_de(metadados)
    assert (copia / "tmp.py").read_text() == repr(str(copia.parent / "tmp"))


def test_processo_em_segundo_plano_nao_sobrevive_a_sessao(projeto: dict) -> None:
    fonte = (
        "import pathlib, subprocess, sys\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        "pathlib.Path('pid.py').write_text(f'PID = {p.pid}\\n')\n"
    )
    metadados = rodar(projeto, comando=programa(fonte), modelo="modelo-x")
    pid = int((copia_de(metadados) / "pid.py").read_text().split("=")[1])
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        subprocess.run(["sleep", "0.1"], check=False)
    pytest.fail(f"o processo {pid}, aberto em segundo plano pelo agente, continua vivo")


@pytest.mark.parametrize("sinal", ["SIGTERM", "SIGHUP"])
def test_sinal_de_termino_encerra_o_agente_e_apaga_a_copia(projeto: dict, tmp_path: Path, sinal: str) -> None:
    arquivo_pid = tmp_path / "pid-do-agente"
    fonte = f"import os, pathlib, time; pathlib.Path({str(arquivo_pid)!r}).write_text(str(os.getpid())); time.sleep(60)"
    argv = argumentos(projeto, comando=programa(fonte), modelo="modelo-x", manter_copia=False)
    script = Path(__file__).resolve().parents[1] / "executar.py"
    processo = subprocess.Popen([sys.executable, str(script), *argv], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for _ in range(300):
        if arquivo_pid.exists() and arquivo_pid.read_text():
            break
        subprocess.run(["sleep", "0.1"], check=False)
    pid = int(arquivo_pid.read_text())
    processo.send_signal(getattr(signal, sinal))
    processo.wait(timeout=60)
    with pytest.raises(ProcessLookupError):
        for _ in range(50):
            os.kill(pid, 0)
            subprocess.run(["sleep", "0.1"], check=False)
    trabalho = projeto["base"] / "a" / "a-1" / "2" / "claude-code" / "3"
    assert not trabalho.exists()


def test_home_do_antigravity_recebe_so_o_arquivo_do_login(tmp_path: Path) -> None:
    pessoal = tmp_path / "pessoal" / ".gemini"
    escrever(pessoal / "antigravity-cli" / "antigravity-oauth-token", "segredo")
    escrever(pessoal / "GEMINI.md", "regra global")
    escrever(pessoal / "antigravity-cli" / "brain" / "nota.md", "memória")
    credencial = pessoal / "antigravity-cli" / "antigravity-oauth-token"
    ambiente = ex.ambiente_da_sessao("antigravity", tmp_path / "trabalho", None, None, credencial)
    home = Path(ambiente["HOME"])
    arquivos = sorted(p.relative_to(home).as_posix() for p in home.rglob("*") if p.is_file())
    assert arquivos == [".gemini/antigravity-cli/antigravity-oauth-token"]
    assert (home / ex.CREDENCIAL_ANTIGRAVITY).read_text() == "segredo"
    assert not any(linha.startswith("PROBLEMA") for linha in ex.conferir_configuracao_global("antigravity", ambiente))


def test_limpar_sobras_apaga_so_o_citado_e_os_caches(tmp_path: Path) -> None:
    temporaria = tmp_path / "tmp"
    (temporaria / "antiga").mkdir(parents=True)
    antes = ex.entradas_temporarias((temporaria,))
    for nome in ("v", "vv", "__pycache__", "base"):
        (temporaria / nome).mkdir()
    (temporaria / "t.py").write_text("x = 1\n")
    comandos = [f"python -m venv {temporaria}/v", f"pytest {temporaria}/t.py"]
    apagadas, mantidas = ex.limpar_sobras(antes, comandos, temporaria / "base", (temporaria,))
    assert sorted(Path(p).name for p in apagadas) == ["__pycache__", "t.py", "v"]
    assert [Path(p).name for p in mantidas] == ["vv"]
    assert sorted(p.name for p in temporaria.iterdir()) == ["antiga", "base", "vv"]


def test_copia_refeita_aplica_diff_que_mexe_no_agents_md(projeto: dict, tmp_path: Path) -> None:
    fonte = (
        "import pathlib\n"
        "p = pathlib.Path('AGENTS.md')\n"
        "p.write_text(p.read_text() + '- Nova regra.\\n')\n"
        "pathlib.Path('novo.py').write_text('X = 1\\n')\n"
    )
    rodar(projeto, condicao="3", comando=programa(fonte), modelo="modelo-x")
    diff = pasta_de_saida(projeto, "3") / "mudancas.diff"
    refeita = tmp_path / "refeita"
    va.reconstruir_copia(diff, refeita, str(projeto["origem"]), projeto["revisao"], projeto["agents_md"])
    assert (refeita / "AGENTS.md").read_text() == AGENTS_MD + "- Nova regra.\n"
    assert not (refeita / "GEMINI.md").exists()
    assert rediff(refeita) == diff.read_bytes()
