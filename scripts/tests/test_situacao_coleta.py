"""Testes de `scripts/situacao_coleta.py` sobre pastas de `dados/brutos/` montadas na hora."""

import csv
import io
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import situacao_coleta as sc

# Dois blocos de cada agente, com a ordem das condições como no `ordem-blocos.csv`, que
# foi sorteado com o Antigravity. O relatório ignora as linhas dele.
ORDEM = [
    ("claude-code", "a", "a-1", "1", ["3", "1", "2"]),
    ("claude-code", "a", "a-1", "2", ["2", "3", "1"]),
    ("antigravity", "a", "a-1", "1", ["1", "2", "3"]),
    ("antigravity", "a", "a-1", "2", ["3", "2", "1"]),
]


@pytest.fixture
def coleta(tmp_path: Path) -> dict:
    ordem = tmp_path / "ordem-blocos.csv"
    with ordem.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["agente", "repo", "tarefa", "execucao", "posicao", "condicao"])
        for agente, repo, tarefa, execucao, condicoes in ORDEM:
            for posicao, condicao in enumerate(condicoes, start=1):
                escritor.writerow([agente, repo, tarefa, execucao, posicao, condicao])
    brutos = tmp_path / "brutos"
    (brutos / "linha-base" / "a-1").mkdir(parents=True)  # pasta que não é execução
    return {"ordem": ordem, "brutos": brutos}


def valida(brutos: Path, condicao: str, agente: str, execucao: str) -> None:
    pasta = brutos / "a" / "a-1" / condicao / agente / execucao
    pasta.mkdir(parents=True)
    (pasta / "metadados.json").write_text(json.dumps({"valida": True}))


def invalida(brutos: Path, condicao: str, agente: str, execucao: str, tentativa: int, motivo: str) -> None:
    pasta = brutos / "tentativas-invalidas" / "a" / "a-1" / condicao / agente / execucao / f"tentativa-{tentativa}"
    pasta.mkdir(parents=True)
    (pasta / "metadados.json").write_text(json.dumps({"valida": False, "motivo_invalida": motivo}))


def relatorio(coleta: dict, *extra: str) -> str:
    """O relatório com cada sequência de espaços trocada por um espaço só."""
    texto = "\n".join(sc.main(["--brutos", str(coleta["brutos"]), "--ordem", str(coleta["ordem"]), *extra]))
    return re.sub(r" +", " ", texto)


def comando(condicao: str, agente: str, execucao: str) -> str:
    """Começo do comando da próxima execução, como o relatório o mostra."""
    return (
        f"python3 scripts/executar.py --repo a --tarefa a-1 --condicao {condicao} "
        f"--agente {agente} --execucao {execucao}"
    )


def test_coleta_vazia_comeca_pela_primeira_posicao(coleta: dict) -> None:
    texto = relatorio(coleta)
    secao = texto.split(" claude-code\n")[1]
    assert " Válidas 0 de 6\n Blocos completos 0 de 2\n Tentativas inválidas 0\n Células paradas 0" in secao
    assert " claude-code: a-1, condição 3, execução 1\n " + comando("3", "claude-code", "1") in texto
    assert "antigravity" not in texto
    assert "Tentativas inválidas gravadas: 0" in texto


def test_mostra_validas_e_invalidas_por_bloco(coleta: dict) -> None:
    brutos = coleta["brutos"]
    valida(brutos, "3", "claude-code", "1")
    invalida(brutos, "1", "claude-code", "1", 1, "sem_codigo_python")
    invalida(brutos, "1", "claude-code", "1", 2, "tempo_esgotado")
    texto = relatorio(coleta, "--agente", "claude-code")
    assert " a-1 execução 1 c3 válida c1 2 inválidas c2 pendente <- próxima\n" in texto
    assert " Válidas 1 de 6" in texto and " Tentativas inválidas 2" in texto
    # O bloco começado vem antes, e a próxima é a repetição da mesma execução.
    assert comando("1", "claude-code", "1") in texto
    assert "antigravity" not in texto.split("Tentativas")[0]


def test_bloco_comecado_vem_antes_do_primeiro_do_arquivo(coleta: dict) -> None:
    valida(coleta["brutos"], "2", "claude-code", "2")
    texto = relatorio(coleta, "--agente", "claude-code")
    assert comando("3", "claude-code", "2") in texto
    assert " a-1 execução 2 c2 válida c3 pendente c1 pendente <- próxima" in texto


def test_tres_invalidas_param_a_celula_e_o_bloco(coleta: dict) -> None:
    brutos = coleta["brutos"]
    for numero in (1, 2, 3):
        invalida(brutos, "3", "claude-code", "1", numero, "erro_de_sintaxe")
    texto = relatorio(coleta)
    assert " a-1 execução 1 c3 PARADA c1 pendente c2 pendente\n" in texto
    assert " Células paradas 1" in texto
    secao = texto.split("CÉLULAS PARADAS")[1].split("PRÓXIMA")[0]
    assert "--condicao 3 --agente claude-code --execucao 1" in secao
    # O bloco parado espera o grupo, e a coleta segue no bloco seguinte.
    assert comando("2", "claude-code", "2") in texto


def test_sem_execucao_que_possa_rodar(coleta: dict) -> None:
    brutos = coleta["brutos"]
    for execucao, condicao in (("1", "3"), ("2", "2")):
        for numero in (1, 2, 3):
            invalida(brutos, condicao, "claude-code", execucao, numero, "falha_da_sessao")
    assert "claude-code: nenhuma execução pode rodar" in relatorio(coleta)


def test_bloco_completo_conta_e_sai_da_fila(coleta: dict) -> None:
    for condicao in ("1", "2", "3"):
        valida(coleta["brutos"], condicao, "claude-code", "1")
    texto = relatorio(coleta, "--agente", "claude-code")
    assert " Válidas 3 de 6\n Blocos completos 1 de 2" in texto
    assert comando("2", "claude-code", "2") in texto


def test_csv_tem_uma_linha_por_tentativa_invalida(coleta: dict, tmp_path: Path) -> None:
    brutos = coleta["brutos"]
    invalida(brutos, "2", "claude-code", "2", 1, "tempo_esgotado")
    invalida(brutos, "2", "claude-code", "2", 2, "erro_de_sintaxe")
    invalida(brutos, "1", "claude-code", "1", 1, "sem_codigo_python")
    saida = tmp_path / "processados" / "tentativas-invalidas.csv"
    texto = relatorio(coleta, "--csv", str(saida))
    assert "Tentativas inválidas gravadas: 3" in texto
    with saida.open(newline="", encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert list(linhas[0]) == sc.COLUNAS_CSV
    assert [(linha["agente"], linha["condicao"], linha["tentativa"], linha["motivo"]) for linha in linhas] == [
        ("claude-code", "1", "1", "sem_codigo_python"),
        ("claude-code", "2", "1", "tempo_esgotado"),
        ("claude-code", "2", "2", "erro_de_sintaxe"),
    ]


def test_csv_sem_tentativas_tem_so_o_cabecalho(coleta: dict, tmp_path: Path) -> None:
    saida = tmp_path / "vazio.csv"
    relatorio(coleta, "--csv", str(saida))
    assert saida.read_text(encoding="utf-8") == ",".join(sc.COLUNAS_CSV) + "\n"


def test_agente_desconhecido_e_recusado(coleta: dict) -> None:
    with pytest.raises(SystemExit):
        relatorio(coleta, "--agente", "outro")


def test_comando_da_proxima_por_condicao() -> None:
    def posicao(condicao: str) -> sc.Posicao:
        return sc.Posicao("claude-code", "b", "b-2", "4", condicao, False, 0)

    primeira = "\n".join(sc.comando_da_proxima(posicao("1")))
    assert "--enunciado /var/tmp/vv-enunciados/b-2-condicao-1.txt" in primeira and "--origem" not in primeira
    terceira = "\n".join(sc.comando_da_proxima(posicao("3")))
    assert "--enunciado /var/tmp/vv-enunciados/b-2.txt" in terceira
    assert "--origem <clone do repositório b> --revisao-inicial <revisão da b-2>" in terceira
    assert terceira.endswith("--agents-md protocolo/agents-md/repositorio-b.md")
    assert all(linha.endswith(" \\") for linha in terceira.splitlines()[:-1])


def test_blocos_de_repositorios_diferentes_ficam_separados(tmp_path: Path) -> None:
    ordem = tmp_path / "ordem.csv"
    ordem.write_text(
        "agente,repo,tarefa,execucao,posicao,condicao\nclaude-code,a,a-4,5,1,1\nclaude-code,b,b-1,1,1,1\n",
        encoding="utf-8",
    )
    linhas = sc.main(["--brutos", str(tmp_path / "brutos"), "--ordem", str(ordem)])
    meio = linhas.index(next(linha for linha in linhas if linha.startswith(" b-1")))
    assert linhas[meio - 1] == "" and linhas[meio - 2].startswith(" a-4 execução 5")


def test_coleta_do_agente_conta_para_o_executar(coleta: dict) -> None:
    brutos = coleta["brutos"]
    valida(brutos, "3", "claude-code", "1")
    invalida(brutos, "1", "claude-code", "1", 1, "tempo_esgotado")
    numeros = sc.coleta_do_agente(brutos, "claude-code", coleta["ordem"])
    assert numeros == {
        "validas": 1,
        "total": 6,
        "completos": 0,
        "blocos": 2,
        "invalidas": 1,
        "paradas": 0,
        "proxima": "a-1, condição 1, execução 1",
    }
    assert sc.coleta_do_agente(brutos, "outro", coleta["ordem"]) is None
    assert sc.coleta_do_agente(brutos, "claude-code", coleta["ordem"].with_name("falta.csv")) is None


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_cores_por_situacao_no_terminal(coleta: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    brutos = coleta["brutos"]
    valida(brutos, "3", "claude-code", "1")
    invalida(brutos, "1", "claude-code", "1", 1, "tempo_esgotado")
    for numero in (1, 2, 3):
        invalida(brutos, "2", "claude-code", "2", numero, "erro_de_sintaxe")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(sys, "stdout", Terminal())
    texto = "\n".join(sc.main(["--brutos", str(brutos), "--ordem", str(coleta["ordem"])]))
    assert "\033[32mc3 válida" in texto
    assert "\033[36;1mc1 1 inválida" in texto  # a próxima do claude-code, destacada
    assert "\033[31;1mc2 PARADA" in texto
    assert "\033[90mc2 pendente" in texto
    assert "\033[36;1m<- próxima\033[0m" in texto


def test_invalida_que_nao_e_a_proxima_fica_amarela(coleta: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    valida(coleta["brutos"], "2", "claude-code", "2")
    invalida(coleta["brutos"], "1", "claude-code", "1", 1, "tempo_esgotado")
    linhas = sc.linhas_do_relatorio(
        sc.blocos(sc.ler_ordem(coleta["ordem"]), coleta["brutos"]), sc.terminal.Pintor(True)
    )
    assert any("\033[33mc1 1 inválida" in linha for linha in linhas)


@pytest.mark.parametrize("desligar", ["--sem-cor", "NO_COLOR"])
def test_sem_cor_e_no_color_tiram_os_codigos(coleta: dict, monkeypatch: pytest.MonkeyPatch, desligar: str) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    extra = ["--sem-cor"] if desligar == "--sem-cor" else []
    if desligar == "NO_COLOR":
        monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(sys, "stdout", Terminal())
    texto = relatorio(coleta, *extra)
    assert "pendente" in texto and "\033[" not in texto


def test_saida_redirecionada_fica_sem_cor(coleta: dict, capsys: pytest.CaptureFixture) -> None:
    relatorio(coleta)
    saida = capsys.readouterr().out
    assert saida.startswith("=" * 60 + "\n SITUAÇÃO DA COLETA") and "\033[" not in saida
