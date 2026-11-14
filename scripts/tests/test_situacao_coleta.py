"""Testes de `scripts/situacao_coleta.py` sobre pastas de `dados/brutos/` montadas na hora."""

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import situacao_coleta as sc  # noqa: E402

# Dois blocos de cada agente, com a ordem das condições como no `ordem-blocos.csv`.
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
    return "\n".join(sc.main(["--brutos", str(coleta["brutos"]), "--ordem", str(coleta["ordem"]), *extra]))


def test_coleta_vazia_comeca_pela_primeira_posicao(coleta: dict) -> None:
    texto = relatorio(coleta)
    assert "== claude-code: 0 de 6 execuções válidas, 0 de 2 blocos" in texto
    assert "claude-code: --repo a --tarefa a-1 --condicao 3 --agente claude-code --execucao 1" in texto
    assert "antigravity: --repo a --tarefa a-1 --condicao 1 --agente antigravity --execucao 1" in texto
    assert "Tentativas inválidas gravadas: 0" in texto


def test_mostra_validas_e_invalidas_por_bloco(coleta: dict) -> None:
    brutos = coleta["brutos"]
    valida(brutos, "3", "claude-code", "1")
    invalida(brutos, "1", "claude-code", "1", 1, "sem_codigo_python")
    invalida(brutos, "1", "claude-code", "1", 2, "tempo_esgotado")
    texto = relatorio(coleta, "--agente", "claude-code")
    assert "c3 válida | c1 2 inválida(s) | c2 pendente" in texto
    # O bloco começado vem antes, e a próxima é a repetição da mesma execução.
    assert "claude-code: --repo a --tarefa a-1 --condicao 1 --agente claude-code --execucao 1" in texto
    assert "antigravity" not in texto.split("Tentativas")[0]


def test_bloco_comecado_vem_antes_do_primeiro_do_arquivo(coleta: dict) -> None:
    valida(coleta["brutos"], "2", "claude-code", "2")
    texto = relatorio(coleta, "--agente", "claude-code")
    assert "claude-code: --repo a --tarefa a-1 --condicao 3 --agente claude-code --execucao 2" in texto


def test_tres_invalidas_param_a_celula_e_o_bloco(coleta: dict) -> None:
    brutos = coleta["brutos"]
    for numero in (1, 2, 3):
        invalida(brutos, "1", "antigravity", "1", numero, "erro_de_sintaxe")
    texto = relatorio(coleta)
    assert "c1 PARADA | c2 pendente | c3 pendente" in texto
    secao = texto.split("Células paradas")[1].split("Próxima")[0]
    assert "--condicao 1 --agente antigravity --execucao 1" in secao
    # O bloco parado espera o grupo, e a coleta segue no bloco seguinte.
    assert "antigravity: --repo a --tarefa a-1 --condicao 3 --agente antigravity --execucao 2" in texto


def test_sem_execucao_que_possa_rodar(coleta: dict) -> None:
    brutos = coleta["brutos"]
    for execucao, condicao in (("1", "1"), ("2", "3")):
        for numero in (1, 2, 3):
            invalida(brutos, condicao, "antigravity", execucao, numero, "falha_da_sessao")
    assert "antigravity: nenhuma execução pode rodar" in relatorio(coleta)


def test_bloco_completo_conta_e_sai_da_fila(coleta: dict) -> None:
    for condicao in ("1", "2", "3"):
        valida(coleta["brutos"], condicao, "antigravity", "1")
    texto = relatorio(coleta, "--agente", "antigravity")
    assert "== antigravity: 3 de 6 execuções válidas, 1 de 2 blocos" in texto
    assert "antigravity: --repo a --tarefa a-1 --condicao 3 --agente antigravity --execucao 2" in texto


def test_csv_tem_uma_linha_por_tentativa_invalida(coleta: dict, tmp_path: Path) -> None:
    brutos = coleta["brutos"]
    invalida(brutos, "2", "claude-code", "2", 1, "tempo_esgotado")
    invalida(brutos, "2", "claude-code", "2", 2, "erro_de_sintaxe")
    invalida(brutos, "1", "antigravity", "1", 1, "sem_codigo_python")
    saida = tmp_path / "processados" / "tentativas-invalidas.csv"
    texto = relatorio(coleta, "--csv", str(saida))
    assert "Tentativas inválidas gravadas: 3" in texto
    with saida.open(newline="", encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert list(linhas[0]) == sc.COLUNAS_CSV
    assert [(linha["agente"], linha["condicao"], linha["tentativa"], linha["motivo"]) for linha in linhas] == [
        ("antigravity", "1", "1", "sem_codigo_python"),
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
