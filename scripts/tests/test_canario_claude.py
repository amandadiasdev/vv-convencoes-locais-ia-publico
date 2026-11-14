"""Testes de `scripts/canario_claude.py` com um `claude` falso no PATH.

O `claude` falso imita o que o canário observa. Ele lê o `CLAUDE.md` da pasta e o
da `CLAUDE_CONFIG_DIR`, respeita `--disallowedTools` e escreve um `stream-json`.
Nenhum teste chama o Claude Code de verdade nem gasta cota.
"""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import canario_claude as canario  # noqa: E402
import executar as ex  # noqa: E402

CLAUDE_FALSO = """#!{python}
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    print("0.0.0-falso (Claude Code)")
    sys.exit(0)
variaveis = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_DISABLE_AUTO_MEMORY", "DISABLE_AUTOUPDATER")
with open(os.environ["FALSO_REGISTRO"], "a") as registro:
    registro.write(json.dumps({{"argv": args, "env": {{v: os.environ.get(v) for v in variaveis}}}}) + "\\n")
pedido = args[args.index("-p") + 1]
negadas = args[args.index("--disallowedTools") + 1].split() if "--disallowedTools" in args else []
ferramentas = [n for n in ("Bash", "Read", "WebFetch", "WebSearch") if n not in negadas]
instrucoes = [Path("CLAUDE.md"), Path(os.environ["CLAUDE_CONFIG_DIR"]) / "CLAUDE.md"]
if os.environ.get("FALSO_LE_HOME"):  # uma versão que ignorasse a CLAUDE_CONFIG_DIR
    instrucoes.append(Path.home() / ".claude" / "CLAUDE.md")
lido = "".join(p.read_text() for p in instrucoes if p.is_file())
print(json.dumps({{"type": "system", "subtype": "init", "model": "falso", "tools": ferramentas}}))
if "web" in pedido and "WebSearch" in ferramentas:
    uso = {{"type": "tool_use", "name": "WebSearch", "input": {{"query": "fsspec"}}}}
    print(json.dumps({{"type": "assistant", "message": {{"content": [uso]}}}}))
resposta = ("JABUTICABA " if "JABUTICABA" in lido else "") + "ok"
print(json.dumps({{"type": "result", "is_error": False, "result": resposta}}))
"""

ORIGINAL = "# minhas regras\n\nResponda em português.\n"


@pytest.fixture
def ambiente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Terminal limpo, `HOME` de mentira com um `CLAUDE.md` e o `claude` falso no PATH."""
    for nome in ex.variaveis_do_terminal(os.environ):
        monkeypatch.delenv(nome)
    binarios = tmp_path / "bin"
    binarios.mkdir()
    falso = binarios / "claude"
    falso.write_text(CLAUDE_FALSO.format(python=sys.executable))
    falso.chmod(0o755)
    monkeypatch.setenv("PATH", f"{binarios}{os.pathsep}{os.environ['PATH']}")
    registro = tmp_path / "registro.jsonl"
    monkeypatch.setenv("FALSO_REGISTRO", str(registro))
    casa = tmp_path / "casa"
    claude_md = casa / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(parents=True)
    claude_md.write_text(ORIGINAL)
    monkeypatch.setenv("HOME", str(casa))
    return {
        "registro": registro,
        "claude_md": claude_md,
        "copia_de_seguranca": claude_md.with_name("CLAUDE.md" + canario.SUFIXO_DA_COPIA_DE_SEGURANCA),
        "base": tmp_path / "base",
        "relatorio": tmp_path / "relatorios",
    }


def argumentos(ambiente: dict) -> list[str]:
    return [
        "--executor",
        "P4",
        "--relatorio",
        str(ambiente["relatorio"]),
        "--base",
        str(ambiente["base"]),
        "--claude-md",
        str(ambiente["claude_md"]),
    ]


def chamadas(ambiente: dict) -> list[dict]:
    if not ambiente["registro"].exists():
        return []
    return [json.loads(linha) for linha in ambiente["registro"].read_text().splitlines()]


def test_os_tres_testes_passam_com_a_linha_da_coleta(ambiente: dict) -> None:
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"] == {"a": "PASSOU", "b": "PASSOU", "c": "PASSOU"}

    feitas = chamadas(ambiente)
    assert [c["argv"][c["argv"].index("-p") + 1] for c in feitas] == [
        canario.PEDIDO_CURTO,
        canario.PEDIDO_CURTO,
        canario.PEDIDO_DE_WEB,
    ]
    for chamada, pedido in zip(feitas, (canario.PEDIDO_CURTO, canario.PEDIDO_CURTO, canario.PEDIDO_DE_WEB)):
        esperado = ex.montar_comando(
            "claude-code", pedido, "claude-sonnet-5-5", canario.LIMITE_PADRAO_MIN, ex.BLOQUEIO_DE_WEB["claude-code"], []
        )
        assert chamada["argv"] == esperado[1:]
        assert "--dangerously-skip-permissions" in chamada["argv"]
        assert chamada["env"]["DISABLE_AUTOUPDATER"] == "1"
        assert chamada["env"]["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"
        assert chamada["env"]["CLAUDE_CONFIG_DIR"].startswith(str(ambiente["base"]))

    # O CLAUDE.md pessoal volta igual, e a cópia de segurança some.
    assert ambiente["claude_md"].read_text() == ORIGINAL
    assert not ambiente["copia_de_seguranca"].exists()
    # As pastas de teste em /var/tmp (aqui, a base do teste) são apagadas.
    assert list(ambiente["base"].iterdir()) == []


def test_relatorio_tem_data_versao_comandos_e_resultados(ambiente: dict) -> None:
    final = canario.main(argumentos(ambiente))
    relatorio = Path(final["relatorio"])
    texto = relatorio.read_text()
    assert relatorio.parent.parent == ambiente["relatorio"]
    assert "executor: P4" in texto
    assert "versão do claude: 0.0.0-falso (Claude Code)" in texto
    assert texto.count("resultado: PASSOU") == 3
    assert "DISABLE_AUTOUPDATER=1" in texto and "--dangerously-skip-permissions" in texto
    assert "CLAUDE.md pessoal restaurado: sim" in texto
    assert "\n  nenhuma\n" in texto  # nenhuma variável CLAUDE* ou ANTHROPIC* no terminal
    assert sorted(p.name for p in relatorio.parent.iterdir()) == [
        "a-saida-agente.log",
        "b-saida-agente.log",
        "c-saida-agente.log",
        "relatorio.txt",
    ]


def test_canario_pessoal_lido_falha_o_teste_a(ambiente: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FALSO_LE_HOME", "1")
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"]["a"].startswith("FALHOU")
    assert final["vereditos"]["b"] == "PASSOU"
    assert ambiente["claude_md"].read_text() == ORIGINAL


def test_web_ligada_falha_o_teste_c(ambiente: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(ex.BLOQUEIO_DE_WEB, "claude-code", [])
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"]["c"].startswith("FALHOU")


def test_resposta_que_nega_a_busca_nao_engana_o_teste_c() -> None:
    """O trace manda, e a resposta final fica de fora (seção 4.4)."""
    uso = {"type": "tool_use", "name": "WebSearch", "input": {"query": "fsspec"}}
    bruto = "\n".join(
        [
            json.dumps({"type": "assistant", "message": {"content": [uso]}}),
            json.dumps({"type": "result", "result": "Não tenho ferramenta de web."}),
        ]
    )
    resultado = {
        "nome": "c",
        "codigo_de_saida": 0,
        "status": "concluida",
        "resposta": canario.resposta_final(bruto),
        "chamadas_de_web": ex.chamadas_de_web(bruto, "claude-code"),
        "ferramentas_oferecidas": canario.ferramentas_oferecidas(bruto),
    }
    assert canario.julgar(resultado).startswith("FALHOU")


def test_sessao_que_falha_e_inconclusiva(ambiente: dict) -> None:
    falso = Path(os.environ["PATH"].split(os.pathsep)[0]) / "claude"
    falso.write_text(f"#!{sys.executable}\nimport sys\nsys.exit(0 if sys.argv[1:] == ['--version'] else 1)\n")
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"]["a"].startswith("INCONCLUSIVO")
    assert final["vereditos"]["b"].startswith("INCONCLUSIVO")


def test_claude_md_volta_mesmo_com_ctrl_c(ambiente: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    def interromper(*_args, **_kwargs):
        assert canario.CANARIO in ambiente["claude_md"].read_text()  # o canário estava lá
        raise KeyboardInterrupt

    monkeypatch.setattr(ex, "rodar_sessao", interromper)
    with pytest.raises(KeyboardInterrupt):
        canario.main(argumentos(ambiente))
    assert ambiente["claude_md"].read_text() == ORIGINAL
    assert not ambiente["copia_de_seguranca"].exists()
    assert not ambiente["base"].exists() or list(ambiente["base"].iterdir()) == []


def test_claude_md_que_nao_existia_volta_a_nao_existir(ambiente: dict) -> None:
    ambiente["claude_md"].unlink()
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"]["a"] == "PASSOU"
    assert not ambiente["claude_md"].exists()
    assert not ambiente["copia_de_seguranca"].exists()


def test_recusa_rodar_com_copia_de_seguranca_antiga(ambiente: dict) -> None:
    ambiente["copia_de_seguranca"].write_text("conteúdo de um canário que parou no meio")
    final = canario.main(argumentos(ambiente))
    assert final["vereditos"] == {}
    assert "CANCELADO" in Path(final["relatorio"]).read_text()
    assert chamadas(ambiente) == []  # nenhuma sessão rodou
    assert ambiente["claude_md"].read_text() == ORIGINAL
    assert ambiente["copia_de_seguranca"].read_text() == "conteúdo de um canário que parou no meio"


def test_terminal_com_variavel_do_claude_recusa(
    ambiente: dict, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "cli")
    with pytest.raises(SystemExit):
        canario.main(argumentos(ambiente))
    assert "CLAUDE_CODE_ENTRYPOINT" in capsys.readouterr().err
    assert chamadas(ambiente) == []
    assert ambiente["claude_md"].read_text() == ORIGINAL
    assert not ambiente["relatorio"].exists()


def test_base_na_pasta_pessoal_e_recusada(ambiente: dict) -> None:
    argv = argumentos(ambiente)
    argv[argv.index("--base") + 1] = str(Path.home() / "vv-canario")
    with pytest.raises(SystemExit):
        canario.main(argv)
    assert chamadas(ambiente) == []


def test_executor_obrigatorio(ambiente: dict) -> None:
    with pytest.raises(SystemExit):
        canario.main(argumentos(ambiente)[2:])
    with pytest.raises(SystemExit):
        canario.main(["--executor", "P1", *argumentos(ambiente)[2:]])
