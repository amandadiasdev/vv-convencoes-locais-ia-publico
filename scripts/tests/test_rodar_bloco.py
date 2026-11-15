"""Testes de `scripts/rodar_bloco.py`, com o agente falso e a sessão rodando no próprio processo."""

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import executar as ex
import rodar_bloco as rb
import test_executar as te
import validade

projeto = te.projeto
raizes_falsas = te.raizes_falsas

TAREFA = """# Tarefa a-1

- **Revisão inicial usada nas execuções:** `{revisao}`

## Enunciado entregue ao agente

> Implemente a soma de dois números.

## Informações mínimas da condição 1

> Linguagem: Python 3.13.
>
> Não há código existente nesta pasta. Escreva a implementação completa em arquivos Python aqui.
"""


@pytest.fixture(autouse=True)
def terminal_limpo(monkeypatch: pytest.MonkeyPatch) -> None:
    for nome in ex.variaveis_do_terminal(dict(__import__("os").environ)):
        monkeypatch.delenv(nome)


@pytest.fixture
def estudo(projeto: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Ordem com um bloco do Claude Code e a sessão do `executar.py` chamada no próprio processo."""
    tarefas = tmp_path / "tarefas"
    tarefas.mkdir()
    (tarefas / "a-1.md").write_text(TAREFA.format(revisao=projeto["revisao"]), encoding="utf-8")
    ordem = tmp_path / "ordem.csv"
    linhas = [("claude-code", "a", "a-1", "1", str(i), c) for i, c in enumerate(("2", "1", "3"), start=1)]
    with ordem.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["agente", "repo", "tarefa", "execucao", "posicao", "condicao"])
        escritor.writerows(linhas)
    chamadas: list[list[str]] = []

    def no_processo(comando: list[str]) -> tuple[int, bool]:
        chamadas.append(comando)
        try:
            return (0 if ex.main(comando[2:])["valida"] else 1), False
        except SystemExit as saida:
            return int(saida.code or 0), False

    monkeypatch.setattr(rb, "rodar_sem_matar", no_processo)
    argv = ["--agente", "claude-code", "--executor", "P4", "--saida", str(projeto["saida"])]
    argv += ["--base", str(projeto["base"]), "--ordem", str(ordem), "--tarefas", str(tarefas)]
    argv += ["--enunciados", str(tmp_path / "enunciados"), "--origem-a", str(projeto["origem"])]
    argv += ["--config-claude", str(tmp_path / "config"), "--agente-falso"]
    return {"argv": argv, "chamadas": chamadas, "saida": projeto["saida"]}


def lotes(saida: Path) -> list[dict]:
    with (saida / "lotes.csv").open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def test_bloco_roda_as_tres_condicoes_na_ordem_sorteada(estudo: dict) -> None:
    assert rb.main(estudo["argv"]) == ""
    condicoes = [c[c.index("--condicao") + 1] for c in estudo["chamadas"]]
    assert condicoes == ["2", "1", "3"]
    for condicao in "123":
        assert (estudo["saida"] / "a" / "a-1" / condicao / "claude-code" / "1" / "metadados.json").is_file()
    registro = lotes(estudo["saida"])
    assert len(registro) == 1
    assert registro[0]["blocos"] == "a-1/1" and registro[0]["sessoes"] == "3" and registro[0]["parou_por"] == ""


def test_comando_monta_origem_revisao_enunciado_e_agents_md(estudo: dict) -> None:
    rb.main(estudo["argv"])
    terceira = estudo["chamadas"][2]
    assert terceira[terceira.index("--agents-md") + 1].endswith("protocolo/agents-md/repositorio-a.md")
    assert terceira[terceira.index("--modelo") + 1] == "claude-sonnet-5-5"
    primeira, segunda = estudo["chamadas"][0], estudo["chamadas"][1]
    assert primeira[primeira.index("--enunciado") + 1].endswith("a-1.txt")
    assert segunda[segunda.index("--enunciado") + 1].endswith("a-1-condicao-1.txt")
    assert "--origem" not in segunda


def test_condicao_ja_valida_nao_roda_de_novo(estudo: dict) -> None:
    rb.main(estudo["argv"])
    rb.main(estudo["argv"] + ["--tarefa", "a-1", "--execucao", "1"])
    assert len(estudo["chamadas"]) == 3


def test_ctrl_c_para_o_lote(estudo: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rb, "rodar_sem_matar", lambda comando: (estudo["chamadas"].append(comando) or 1, True))
    assert "Ctrl+C" in rb.main(estudo["argv"])
    assert len(estudo["chamadas"]) == 1


def test_tres_invalidas_param_o_lote(estudo: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    def invalida(comando: list[str]) -> tuple[int, bool]:
        estudo["chamadas"].append(comando)
        pasta = validade.pasta_das_invalidas(estudo["saida"], "a", "a-1", "2", "claude-code", "1")
        (pasta / f"tentativa-{validade.proxima_tentativa(pasta)}").mkdir(parents=True)
        return 1, False

    monkeypatch.setattr(rb, "rodar_sem_matar", invalida)
    assert "célula parada" in rb.main(estudo["argv"])
    assert len(estudo["chamadas"]) == validade.LIMITE_DE_INVALIDAS


def test_terminal_com_variavel_do_claude_recusa(estudo: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLAUDECODE", "1")
    with pytest.raises(SystemExit):
        rb.main([a for a in estudo["argv"] if a != "--agente-falso"])
    assert estudo["chamadas"] == []


def test_agente_falso_roda_de_qualquer_terminal(estudo: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLAUDECODE", "1")
    assert rb.main(estudo["argv"]) == ""


def test_resumo_do_lote_pega_a_cota_da_primeira_e_da_ultima_sessao() -> None:
    lote = [
        {"inicio": "1", "consumo": {"total": 10, "custo_usd_tabela": 0.5}, "cota": None},
        {
            "inicio": "2",
            "consumo": {"total": 20, "custo_usd_tabela": 0.25},
            "cota": {"primeira": {"cinco_horas": 0.77, "sete_dias": 0.18}, "ultima": {"cinco_horas": 0.77}},
        },
        {
            "inicio": "3",
            "consumo": None,
            "cota": {"primeira": {"cinco_horas": 0.78}, "ultima": {"cinco_horas": 0.79, "sete_dias": 0.19}},
        },
    ]
    assert rb.resumo_do_lote(lote) == {
        "sessoes": 3,
        "tokens_total": 30,
        "custo_usd_tabela": "0.7500",
        "cota_5h_primeira": 0.77,
        "cota_5h_ultima": 0.79,
        "cota_7d_primeira": 0.18,
        "cota_7d_ultima": 0.19,
    }


def test_lote_sem_cota_no_trace_deixa_colunas_vazias(estudo: dict) -> None:
    rb.main(estudo["argv"])
    linha = lotes(estudo["saida"])[0]
    assert linha["cota_5h_primeira"] == "" and linha["cota_anotada_antes"] == ""


def test_pasta_de_agents_md_pedida(estudo: dict, tmp_path: Path) -> None:
    pasta = tmp_path / "outros"
    pasta.mkdir()
    (pasta / "repositorio-a.md").write_text("# outro\n", encoding="utf-8")
    rb.main(estudo["argv"] + ["--agents-md", str(pasta)])
    terceira = estudo["chamadas"][2]
    assert terceira[terceira.index("--agents-md") + 1] == str(pasta / "repositorio-a.md")


def metadados_com_cota(saida: Path, usada: float, inicio: str) -> None:
    pasta = saida / "x" / "y"
    pasta.mkdir(parents=True, exist_ok=True)
    cota = {"primeira": {"cinco_horas": usada}, "ultima": {"cinco_horas": usada}}
    (pasta / "metadados.json").write_text(json.dumps({"inicio": inicio, "cota": cota}), encoding="utf-8")


def test_cota_alta_para_o_lote_antes_do_bloco(estudo: dict) -> None:
    agora = rb.datetime.now(rb.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    metadados_com_cota(estudo["saida"], 0.9, agora)
    assert "cota de 5 h em 90%" in rb.main(estudo["argv"])
    assert estudo["chamadas"] == []


def test_leitura_de_cota_antiga_ou_limite_desligado_nao_param(estudo: dict) -> None:
    metadados_com_cota(estudo["saida"], 0.9, "2026-01-01T00:00:00Z")
    assert rb.main(estudo["argv"]) == ""
    args = rb.construir_parser().parse_args(estudo["argv"] + ["--cota-maxima", "1"])
    assert rb.cota_esgotada(args) == ""
