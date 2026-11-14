"""Testes de `scripts/concordancia.py` e `scripts/analise.py` com valores calculados à mão e dados sintéticos.

Sem as bibliotecas científicas no ambiente, o módulo inteiro é pulado. O comando que roda
tudo está no README.
"""

import csv
import math
import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy")
pytest.importorskip("scipy")
pytest.importorskip("statsmodels")
pytest.importorskip("sklearn")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analise  # noqa: E402
import concordancia  # noqa: E402
import dados_sinteticos  # noqa: E402

TAREFAS = [f"t{i}" for i in range(1, 9)]


# Wilcoxon e Holm


def test_menor_p_bilateral_exato_com_oito_tarefas_sem_empate():
    resultado = analise.comparar(dict.fromkeys(TAREFAS, 0.0), {t: float(i) for i, t in enumerate(TAREFAS, 1)})
    assert resultado["n_sem_empate"] == 8
    assert resultado["p_bruto"] == pytest.approx(2 * 0.5**8)
    assert round(resultado["p_bruto"], 4) == 0.0078


def test_um_empate_sai_do_teste_e_sobe_o_p_minimo():
    depois = {t: float(i) for i, t in enumerate(TAREFAS, 1)} | {"t8": 0.0}
    resultado = analise.comparar(dict.fromkeys(TAREFAS, 0.0), depois)
    assert resultado["n_tarefas"] == 8
    assert resultado["n_sem_empate"] == 7
    assert resultado["p_bruto"] == pytest.approx(0.015625)


def test_empate_de_ponto_flutuante_conta_como_empate():
    resultado = analise.comparar({"t1": 0.1 + 0.2}, {"t1": 0.3})
    assert resultado["n_sem_empate"] == 0
    assert resultado["p_bruto"] is None


def test_so_entram_as_tarefas_com_valor_nas_duas_condicoes():
    resultado = analise.comparar({"t1": 0.0, "t2": 0.0}, {"t2": 1.0, "t3": 1.0})
    assert resultado["n_tarefas"] == 1
    assert resultado["tarefas"] == "t2"


def test_holm_em_quatro_p_valores_conhecidos():
    # Em ordem, `0,005 x 4 = 0,02`, `0,01 x 3 = 0,03` e `0,03 x 2 = 0,06`.
    # O `0,04 x 1` sobe para 0,06 pelo máximo acumulado.
    corrigidos, rejeita = analise.holm([0.01, 0.04, 0.03, 0.005])
    assert corrigidos == pytest.approx([0.03, 0.06, 0.06, 0.02])
    # 0,005 <= 0,0125 e 0,01 <= 0,0167 passam. 0,03 > 0,025 para a sequência.
    assert rejeita == [True, False, False, True]


def test_holm_mantem_quatro_testes_quando_um_nao_tem_p():
    corrigidos, rejeita = analise.holm([0.01, None, 0.02, 0.04])
    assert corrigidos[1] is None and rejeita[1] is None
    assert [corrigidos[0], corrigidos[2], corrigidos[3]] == pytest.approx([0.04, 0.06, 0.08])


# Delta de Cliff


def test_delta_de_cliff_calculado_a_mao():
    # 9 pares. x > y em (3, 2) e (3, 2). x < y em (1, 2), (1, 2), (1, 4), (2, 4) e (3, 4). Delta `(2 - 5) / 9 = -1/3`.
    delta = analise.delta_de_cliff([1, 2, 3], [2, 2, 4])
    assert delta == pytest.approx(-1 / 3)
    assert analise.magnitude_de_romano(delta) == "medio"


@pytest.mark.parametrize(
    ("delta", "leitura"),
    [
        (0.0, "desprezivel"),
        (0.146, "desprezivel"),
        (0.147, "pequeno"),
        (0.329, "pequeno"),
        (0.33, "medio"),
        (-0.473, "medio"),
        (0.474, "grande"),
        (-1.0, "grande"),
    ],
)
def test_faixas_de_romano(delta, leitura):
    assert analise.magnitude_de_romano(delta) == leitura


# Mediana, IQR e S_sup


def test_iqr_por_interpolacao_linear():
    resumo = analise.mediana_e_iqr([1, 2, 3, 4, 5])
    assert (resumo["mediana"], resumo["q1"], resumo["q3"], resumo["iqr"]) == (3, 2, 4, 2)
    # Com quatro execuções válidas: Q1 = 1 + 0,75 x 1 = 1,75 e Q3 = 3 + 0,25 x 7 = 4,75.
    resumo = analise.mediana_e_iqr([1, 2, 3, 10])
    assert (resumo["q1"], resumo["q3"], resumo["iqr"]) == pytest.approx((1.75, 4.75, 3.0))


def test_iqr_sem_execucao_valida_e_na():
    assert analise.mediana_e_iqr([]) == {"mediana": None, "q1": None, "q3": None, "iqr": None}


def test_lint_normalizado_pela_faixa():
    lint = analise.lint_normalizado({"c1": 0.0, "c2": 2.0, "c3": 4.0, "c4": None})
    assert lint == {"c1": 1.0, "c2": 0.5, "c3": 0.0, "c4": None}


def test_lint_normalizado_com_minimo_igual_ao_maximo_vale_1():
    assert analise.lint_normalizado({"c1": 3.0, "c2": 3.0, "c3": None}) == {"c1": 1.0, "c2": 1.0, "c3": None}


def test_s_sup_com_tres_componentes():
    assert analise.pontuacao_de_superficie(1.0, 0.5, 0.0) == (0.5, 3)


def test_s_sup_com_formatacao_na_usa_dois_componentes():
    assert analise.pontuacao_de_superficie(None, 0.5, 1.0) == (0.75, 2)


def test_s_sup_sem_execucao_valida_e_na():
    assert analise.pontuacao_de_superficie(1.0, None, 1.0) == (None, 0)


# Camada humana e regras de n/a


def test_condicao_1_usa_so_a_nomenclatura():
    notas = {"nomenclatura": 1.0, "tratamento de erros": 0.0}
    assert analise.pontuacao_humana(notas, "1") == 0.5
    assert analise.pontuacao_humana(notas, "2") == 0.25


def test_na_sai_da_soma_maxima():
    assert analise.pontuacao_humana({"a": 2.0, "b": None, "c": 1.0}, "2") == 0.75


def test_execucao_com_falha_sai_das_medidas_automaticas():
    base = {"repo": "a", "tarefa": "a-1", "condicao": "2", "agente": "claude-code"}
    linhas = [
        base | {"execucao": "1", "densidade": "2.00", "formatacao": "conforme", "status": "concluida"},
        base | {"execucao": "2", "densidade": "9.00", "formatacao": "erro_de_sintaxe", "status": "concluida"},
        base | {"execucao": "3", "densidade": "9.00", "formatacao": "conforme", "status": "timeout"},
        base | {"execucao": "4", "densidade": "n/a", "formatacao": "n/a", "status": "concluida"},
    ]
    celula = analise.celulas_automaticas(linhas, {"a-1": True})[("a", "a-1", "2", "claude-code")]
    assert celula == {"densidades": [2.0], "conformes": [True]}


def test_formatacao_medida_em_tarefa_que_nao_a_cobrava_falha():
    linha = {"repo": "b", "tarefa": "b-2", "condicao": "2", "agente": "antigravity", "execucao": "1"}
    with pytest.raises(ValueError, match="12.3"):
        analise.celulas_automaticas([linha | {"densidade": "1.00", "formatacao": "conforme"}], {"b-2": False})


# Kappa


def test_kappa_linear_calculado_a_mao():
    # Discordância observada: 2 pares a meia distância em 4, ou 0,25.
    # A esperada pelo acaso, com marginais 1/4, 1/4 e 1/2 nas duas, é 0,4375. Kappa `1 - 0,25 / 0,4375 = 3/7`.
    assert concordancia.kappa_linear([(0, 0), (1, 2), (2, 2), (2, 1)]) == pytest.approx(3 / 7)


def test_kappa_com_a_mesma_nota_em_tudo_e_indefinido():
    kappa = concordancia.kappa_linear([(2, 2)] * 5)
    assert math.isnan(kappa)
    assert concordancia.leitura_do_kappa(kappa, 5) == (
        "indefinido",
        "as duas avaliações deram a mesma nota a todos os pares",
    )


@pytest.mark.parametrize(
    ("kappa", "leitura"),
    [(0.5, "descartado"), (0.666, "descartado"), (0.667, "provisorio"), (0.8, "provisorio"), (0.81, "confiavel")],
)
def test_limiares_do_kappa_da_secao_16(kappa, leitura):
    assert concordancia.leitura_do_kappa(kappa, 10)[0] == leitura


def escrever_notas(caminho: Path, notas: list[tuple[str, str, str]]) -> Path:
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["identificador", "criterio", "nota", "justificativa"])
        escritor.writerows([*linha, ""] for linha in notas)
    return caminho


def test_concordancia_por_criterio_e_geral(tmp_path):
    x = escrever_notas(
        tmp_path / "x.csv",
        [("i1", "Nomenclatura", "0"), ("i2", "Nomenclatura", "1"), ("i3", "Nomenclatura", "2")]
        + [("i4", "Nomenclatura", "2"), ("i1", "Práticas de teste", "2"), ("i2", "Práticas de teste", "n/a")]
        + [("i3", "Práticas de teste", "n/a")],
    )
    y = escrever_notas(
        tmp_path / "y.csv",
        [("i1", "Nomenclatura", "0"), ("i2", "Nomenclatura", "2"), ("i3", "Nomenclatura", "2")]
        + [("i4", "Nomenclatura", "1"), ("i1", "Práticas de teste", "2"), ("i2", "Práticas de teste", "1")]
        + [("i3", "Práticas de teste", "n/a")],
    )
    saida = tmp_path / "concordancia.csv"
    concordancia.main(["--avaliadora-x", str(x), "--avaliadora-y", str(y), "--saida", str(saida)])
    linhas = {linha["criterio"]: linha for linha in csv.DictReader(saida.open(encoding="utf-8"))}
    assert float(linhas["Nomenclatura"]["kappa_linear"]) == pytest.approx(3 / 7, abs=1e-4)
    assert linhas["Nomenclatura"]["taxa_divergencia"] == "0.5000"
    assert linhas["Nomenclatura"]["leitura"] == "descartado"
    # Um par n/a contra nota sai do kappa e é contado à parte. O par n/a nas duas não conta.
    assert linhas["Práticas de teste"]["n_pares"] == "1"
    assert linhas["Práticas de teste"]["n_na_divergente"] == "1"
    assert linhas["Práticas de teste"]["kappa_linear"] == "indefinido"
    assert linhas["geral"]["n_pares"] == "5"
    assert linhas["geral"]["n_na_divergente"] == "1"


def test_concordancia_recusa_pares_diferentes(tmp_path):
    x = escrever_notas(tmp_path / "x.csv", [("i1", "Nomenclatura", "2")])
    y = escrever_notas(tmp_path / "y.csv", [("i2", "Nomenclatura", "2")])
    with pytest.raises(ValueError, match="mesmos pares"):
        concordancia.concordancia(concordancia.ler_notas(x), concordancia.ler_notas(y))


# Análise completa sobre os dados sintéticos


@pytest.fixture(scope="module")
def saida(tmp_path_factory):
    pasta = dados_sinteticos.gravar(tmp_path_factory.mktemp("dados"))
    analise.main(["--dados", str(pasta), "--saida", str(pasta)])
    return pasta


def ler(caminho: Path) -> list[dict]:
    return list(csv.DictReader(caminho.open(encoding="utf-8")))


def resultado(saida: Path, agente: str, tarefa: str, condicao: str, medida: str) -> dict:
    for linha in ler(saida / "resultados.csv"):
        if (linha["agente"], linha["tarefa"], linha["condicao"], linha["medida"]) == (agente, tarefa, condicao, medida):
            return linha
    raise KeyError((agente, tarefa, condicao, medida))


def test_quatro_testes_com_o_menor_p_e_holm_sobre_quatro(saida):
    testes = ler(saida / "testes.csv")
    assert [t["teste"] for t in testes] == ["T1", "T2", "T3", "T4"]
    assert [(t["questao"], t["condicao_a"], t["condicao_b"], t["variavel"]) for t in testes[:2]] == [
        ("QP1", "1", "2", "s_sup"),
        ("QP2", "2", "3", "humano"),
    ]
    for teste in testes:
        assert teste["n_tarefas"] == "8" and teste["n_sem_empate"] == "8"
        assert float(teste["p_bruto"]) == pytest.approx(0.0078125)
        # Com quatro p iguais a 0,0078, o corrigido é `4 x 0,0078 = 0,03125` em todos, abaixo de 0,05.
        # É o mesmo que comparar 0,0078 com 0,05 / 4 = 0,0125 (Seção 8.9), e os quatro passam.
        assert float(teste["p_holm"]) == pytest.approx(0.03125)
        assert teste["rejeita_holm"] == "sim"
        assert float(teste["delta_cliff"]) == 1.0 and teste["magnitude_delta"] == "grande"


def test_mediana_e_iqr_das_cinco_execucoes(saida):
    densidade = resultado(saida, "antigravity", "a-2", "1", "densidade")
    # 3,5 4,0 4,5 5,0 5,5
    assert densidade["n"] == "5"
    assert [float(densidade[c]) for c in ("mediana", "q1", "q3", "iqr")] == [4.5, 4.0, 5.0, 1.0]
    assert densidade["sinalizacao"] == ""


def test_execucao_que_falhou_reduz_a_celula_e_a_sinaliza(saida):
    densidade = resultado(saida, "antigravity", "a-1", "2", "densidade")
    assert densidade["n"] == "4"
    assert densidade["sinalizacao"] == "execucoes_faltantes"


def test_celula_humana_mostra_os_dois_valores_e_a_diferenca(saida):
    humano = resultado(saida, "claude-code", "a-3", "2", "humano")
    assert humano["n"] == "2"
    assert [float(humano[c]) for c in ("valor_1", "valor_2", "diferenca_abs", "valor")] == [0.5, 0.5, 0.0, 0.5]
    assert humano["mediana"] == "n/a" and humano["iqr"] == "n/a"


def test_criterio_descartado_pelo_kappa_sai_da_pontuacao(saida):
    assert resultado(saida, "claude-code", "a-3", "3", "humano")["valor"] == "1.0000000000"


def test_condicao_1_pontua_so_a_nomenclatura(saida):
    assert resultado(saida, "antigravity", "a-1", "1", "humano")["valor"] == "0.0000000000"


def test_s_sup_sem_formatacao_cobrada_tem_dois_componentes_e_sinal(saida):
    s_sup = resultado(saida, "antigravity", "b-2", "2", "s_sup")
    assert s_sup["n_componentes"] == "2"
    assert "formatacao_nao_cobrada" in s_sup["sinalizacao"]
    assert resultado(saida, "antigravity", "b-2", "2", "formatacao")["valor"] == "n/a"
    assert resultado(saida, "antigravity", "a-2", "2", "s_sup")["n_componentes"] == "3"


def test_faixa_do_lint_e_por_agente_nas_condicoes_1_e_2(saida):
    # V vai de 1,3 (condição 2) a 4,5 (condição 1). A condição 3 fica fora da faixa e de S_sup.
    assert resultado(saida, "claude-code", "a-1", "1", "lint_norm")["valor"] == "0.0000000000"
    assert resultado(saida, "claude-code", "a-1", "2", "lint_norm")["valor"] == "1.0000000000"
    with pytest.raises(KeyError):
        resultado(saida, "claude-code", "a-1", "3", "s_sup")


def test_analise_separada_das_tarefas_anteriores_ao_corte(saida):
    corte = ler(saida / "corte.csv")
    grupos = {(c["agente"], c["grupo"], c["condicao"], c["medida"]): c for c in corte}
    assert grupos[("claude-code", "antes_do_corte", "1", "humano")]["tarefas"] == "b-2 b-3 b-4"
    assert grupos[("antigravity", "antes_do_corte", "1", "humano")]["tarefas"] == "b-4"
    assert grupos[("antigravity", "demais", "1", "humano")]["n_tarefas"] == "7"
    # Na b-4 a formatação vale n/a, e a comparação fica sem essa medida.
    assert grupos[("antigravity", "antes_do_corte", "2", "formatacao")]["n_tarefas"] == "0"


def test_agregado_entre_agentes_e_so_descritivo(saida):
    agregado = ler(saida / "agregado.csv")
    linha = next(a for a in agregado if (a["tarefa"], a["condicao"], a["medida"]) == ("a-2", "3", "humano"))
    assert linha["n_agentes"] == "2" and float(linha["mediana"]) == 1.0


def test_tentativas_invalidas_por_agente_condicao_e_motivo(saida):
    linhas = {
        (linha["agente"], linha["condicao"], linha["motivo"]): linha
        for linha in ler(saida / "invalidas-por-condicao.csv")
    }
    assert len(linhas) == 2 * 3 * (len(analise.validade.MOTIVOS) + 1)
    todos = linhas[("antigravity", "1", "todos")]
    # Duas tentativas inválidas da mesma execução, ao lado das 40 válidas da condição.
    assert (todos["tentativas_invalidas"], todos["execucoes_afetadas"], todos["tentativas_validas"]) == ("2", "1", "40")
    assert math.isclose(float(todos["taxa_invalidas"]), 2 / 42)
    assert linhas[("antigravity", "1", "tempo_esgotado")]["tentativas_invalidas"] == "1"
    assert linhas[("antigravity", "1", "erro_de_sintaxe")]["tentativas_invalidas"] == "0"
    assert math.isclose(float(linhas[("claude-code", "3", "erro_de_sintaxe")]["taxa_invalidas"]), 1 / 41)
    # A execução que falhou por tempo (Seção 8.6) não conta como válida.
    assert linhas[("antigravity", "2", "todos")]["tentativas_validas"] == "39"
    assert float(linhas[("antigravity", "2", "todos")]["taxa_invalidas"]) == 0.0


def test_motivo_fora_da_lista_ganha_linha_propria():
    tentativas = [{"agente": "claude-code", "repo": "a", "tarefa": "a-1", "condicao": "2", "execucao": "1"}]
    tentativas[0] |= {"tentativa": "1", "motivo": "desconhecido"}
    linhas = analise.invalidas_por_condicao(tentativas, [])
    linha = next(x for x in linhas if (x["agente"], x["condicao"], x["motivo"]) == ("claude-code", "2", "desconhecido"))
    assert linha["tentativas_invalidas"] == 1 and linha["taxa_invalidas"] == 1.0
    vazia = next(x for x in linhas if (x["agente"], x["condicao"], x["motivo"]) == ("antigravity", "1", "todos"))
    assert vazia["taxa_invalidas"] is None


def test_analise_pede_o_csv_de_tentativas_invalidas(tmp_path):
    pasta = dados_sinteticos.gravar(tmp_path / "dados")
    (pasta / "tentativas-invalidas.csv").unlink()
    with pytest.raises(FileNotFoundError, match="situacao_coleta.py --csv"):
        analise.analisar(pasta)
