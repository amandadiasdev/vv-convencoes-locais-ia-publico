"""Testes de `scripts/tabelas.py` sobre a saída da análise com dados sintéticos."""

import csv
import sys
from pathlib import Path

import pytest

for biblioteca in ("numpy", "scipy", "statsmodels", "pandas", "jinja2", "matplotlib"):
    pytest.importorskip(biblioteca)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analise  # noqa: E402
import dados_sinteticos  # noqa: E402
import tabelas  # noqa: E402


@pytest.fixture(scope="module")
def pastas(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("saidas")
    dados = dados_sinteticos.gravar(raiz / "dados")
    analise.main(["--dados", str(dados), "--saida", str(dados)])
    argumentos = ["--dados", str(dados), "--tabelas-csv", str(raiz / "csv"), "--tabelas-tex", str(raiz / "tex")]
    tabelas.main([*argumentos, "--figuras", str(raiz / "figuras")])
    return raiz


def test_cada_tabela_sai_em_csv_e_em_tex(pastas):
    nomes = {f"{tipo}-{agente}" for tipo in ("automaticas", "superficie", "humano") for agente in analise.AGENTES}
    nomes |= {"testes", "concordancia", "tentativas-invalidas"}
    assert {p.stem for p in (pastas / "csv").glob("*.csv")} == nomes
    assert {p.stem for p in (pastas / "tex").glob("*.tex")} == nomes


def test_tex_usa_booktabs_virgula_decimal_e_na(pastas):
    # No Claude Code nenhuma execução falha, e a condição 2 tem a menor densidade mediana (1,3).
    texto = (pastas / "tex" / "superficie-claude-code.tex").read_text(encoding="utf-8")
    assert "\\toprule" in texto and "\\midrule" in texto and "\\bottomrule" in texto
    linha_b2 = next(linha for linha in texto.splitlines() if linha.startswith("b-2 & 2"))
    # Formatação n/a, lint 1,00, nomenclatura 0,50, composta 0,75 de dois componentes, sinal f.
    assert linha_b2.split(" & ")[2:] == ["n/a", "1,00", "0,50", "0,75", "2", "f \\\\"]


def test_csv_guarda_os_numeros_sem_arredondar(pastas):
    with (pastas / "csv" / "automaticas-antigravity.csv").open(encoding="utf-8") as arquivo:
        linhas = {(linha["Tarefa"], linha["Condição"]): linha for linha in csv.DictReader(arquivo)}
    assert linhas[("a-1", "2")]["Execuções"] == "4"
    assert linhas[("a-1", "2")]["Sinal"] == "e"
    assert float(linhas[("a-2", "1")]["Densidade"]) == 4.5
    assert linhas[("b-4", "1")]["Formatação"] == "n/a"


def test_tabela_humana_tem_os_dois_valores_e_a_diferenca(pastas):
    with (pastas / "csv" / "humano-claude-code.csv").open(encoding="utf-8") as arquivo:
        linha = next(linha for linha in csv.DictReader(arquivo) if (linha["Tarefa"], linha["Condição"]) == ("a-1", "2"))
    assert [float(linha[c]) for c in ("Execução 1", "Execução 2", "Diferença", "Média")] == [0.5, 0.5, 0.0, 0.5]


def test_tabela_de_testes_mostra_p_bruto_e_corrigido(pastas):
    texto = (pastas / "tex" / "testes.tex").read_text(encoding="utf-8")
    assert "0,0078" in texto and "0,0312" in texto and "grande" in texto


def test_kappa_indefinido_aparece_escrito():
    tabela = tabelas.tabela_concordancia(
        [
            {"criterio": "Nomenclatura", "n_pares": "4", "kappa_linear": "indefinido", "leitura": "indefinido"}
            | {"taxa_divergencia": "0.0000", "n_na_divergente": "0"}
        ]
    )
    assert tabela.loc[0, "Kappa"] == "indefinido"


@pytest.mark.parametrize(("valor", "texto"), [(0.5, "0,50"), (None, "n/a"), (5, "5"), ("medio", "medio")])
def test_celula_tex(valor, texto):
    assert tabelas.celula_tex(valor, 2) == texto


def test_figura_e_pdf_e_se_repete(pastas, tmp_path):
    figura = pastas / "figuras" / "dispersao.pdf"
    assert figura.read_bytes()[:4] == b"%PDF"
    tabelas.figura_dispersao(analise.ler_csv(pastas / "dados" / "automatico.csv"), tmp_path / "de-novo.pdf")
    assert (tmp_path / "de-novo.pdf").read_bytes() == figura.read_bytes()


def test_tabela_de_tentativas_invalidas_tem_um_motivo_por_coluna(pastas):
    with (pastas / "csv" / "tentativas-invalidas.csv").open(encoding="utf-8") as arquivo:
        linhas = {(linha["Agente"], linha["Condição"]): linha for linha in csv.DictReader(arquivo)}
    assert len(linhas) == 6
    linha = linhas[("Antigravity CLI", "1")]
    assert list(linha)[2:] == [*tabelas.NOMES_DOS_MOTIVOS.values(), "Inválidas", "Válidas", "Taxa"]
    assert (linha["Tempo esgotado"], linha["Sem código Python"], linha["Inválidas"], linha["Válidas"]) == (
        "1",
        "1",
        "2",
        "40",
    )
    texto = (pastas / "tex" / "tentativas-invalidas.tex").read_text(encoding="utf-8")
    assert "Claude Code & 3 & 0 & 0 & 0 & 1 & 1 & 40 & 0,02" in texto
