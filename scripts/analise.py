# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "numpy==2.3.5",
#     "scipy==1.16.3",
#     "statsmodels==0.14.6",
# ]
# ///
"""Comparação das condições por agente, com Wilcoxon, Holm e delta de Cliff (issue #21).

Uso:
    uv run scripts/analise.py [--dados dados/processados] [--saida dados/processados]

Lê de `--dados` os arquivos `automatico.csv` (#14), `humano-conciliado.csv` (#19),
`mapeamento-cego.csv` (#16), `linha-base.csv` (#25), `concordancia.csv` (#20) e
`tentativas-invalidas.csv` (gravado por `scripts/situacao_coleta.py --csv`), e
grava em `--saida`:

- `resultados.csv`, uma linha por célula e medida.
- `testes.csv`, uma linha por teste (T1 a T4 da Seção 8.8).
- `corte.csv`, a análise descritiva das tarefas anteriores à data de corte (Seção 14).
- `agregado.csv`, a mediana entre os dois agentes por tarefa e condição, só descritiva (Seção 8.7).
- `invalidas-por-condicao.csv`, as tentativas inválidas por agente, condição e motivo,
  com a taxa sobre todas as tentativas (Seção 19).

Regras do protocolo aplicadas aqui:

- Execução com `status` de falha ou com `erro_de_sintaxe` é uma execução com falha
  e sai das duas medidas automáticas (Seções 8.6 e 12.2). `n/a` nunca vira 0.
- Mediana e amplitude interquartil por interpolação linear, só nas cinco execuções
  automáticas (Seções 8.11 e 10). A célula humana mostra os dois valores, a
  diferença absoluta e a média (Seções 10 e 13.2).
- QP1 compara as condições 1 e 2 pela pontuação de superfície S_sup, a média de
  P_form, D_lint_norm e N_nom_norm (Seções 8.1 e 13.1). Nas tarefas sem formatação
  cobrada (`formatacao_cobrada = nao` no `linha-base.csv`), S_sup é a média dos
  dois componentes restantes (Seção 12.3).
- QP2 compara as condições 2 e 3 pela pontuação humana composta, a média das duas
  execuções avaliadas (Seções 8.2 e 13.2). Na condição 1 só a nomenclatura conta
  (Seção 8.5).
- Critério com leitura `descartado` no `concordancia.csv` sai da pontuação humana
  (Seção 16).
- Wilcoxon pareado sobre as tarefas, com `zero_method="wilcox"` (Seção 8.9),
  correção de Holm sobre os quatro testes (Seção 8.8) e delta de Cliff lido pelos
  limiares de Romano (Seções 11 e 15).

A correção funcional (`funcional.csv`, #15) fica fora dos testes estatísticos
(Seção 5), e este script não a lê.
"""

import argparse
import csv
import itertools
import math
import statistics
import unicodedata
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy
import statsmodels
import validade
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests

NA = "n/a"
CONDICOES = ("1", "2", "3")
AGENTES = ("antigravity", "claude-code")
EXECUCOES_AUTOMATICAS = 5
EXECUCOES_HUMANAS = 2
STATUS_DE_FALHA = frozenset({"falha", "timeout"})
ALFA = 0.05
CASAS = 10  # arredonda as diferenças antes do teste, para que ruído de ponto flutuante não desfaça um empate
# Seção 8.8: (teste, questão, agente, condição a, condição b, variável dependente).
TESTES = (
    ("T1", "QP1", "antigravity", "1", "2", "s_sup"),
    ("T2", "QP2", "antigravity", "2", "3", "humano"),
    ("T3", "QP1", "claude-code", "1", "2", "s_sup"),
    ("T4", "QP2", "claude-code", "2", "3", "humano"),
)
# Seção 14: tarefas com commit de origem anterior à data de corte do modelo de cada agente.
ANTES_DO_CORTE = {"antigravity": frozenset({"b-4"}), "claude-code": frozenset({"b-2", "b-3", "b-4"})}
# Seção 8.5: dos critérios humanos, só a nomenclatura é de superfície.
CRITERIOS_DE_SUPERFICIE = frozenset({"nomenclatura"})
# Seção 15: limites superiores, em módulo, de cada faixa de Romano et al. (2006).
FAIXAS_DE_ROMANO = ((0.147, "desprezivel"), (0.33, "pequeno"), (0.474, "medio"))
METODO = "wilcoxon(zero_method='wilcox', method='auto'), bilateral, Holm sobre 4 testes"

COLUNAS_RESULTADOS = [
    "repo",
    "tarefa",
    "condicao",
    "agente",
    "medida",
    "n",
    "valor",
    "mediana",
    "q1",
    "q3",
    "iqr",
    "valor_1",
    "valor_2",
    "diferenca_abs",
    "n_componentes",
    "sinalizacao",
]
COLUNAS_TESTES = [
    "teste",
    "questao",
    "agente",
    "condicao_a",
    "condicao_b",
    "variavel",
    "n_tarefas",
    "tarefas",
    "n_sem_empate",
    "estatistica",
    "p_bruto",
    "p_holm",
    "rejeita_holm",
    "delta_cliff",
    "magnitude_delta",
    "mediana_a",
    "mediana_b",
    "metodo",
    "versao_scipy",
    "versao_statsmodels",
]
COLUNAS_CORTE = ["agente", "grupo", "condicao", "medida", "n_tarefas", "mediana", "tarefas"]
COLUNAS_AGREGADO = ["tarefa", "condicao", "medida", "n_agentes", "mediana"]
COLUNAS_INVALIDAS = [
    "agente",
    "condicao",
    "motivo",
    "tentativas_invalidas",
    "execucoes_afetadas",
    "tentativas_validas",
    "taxa_invalidas",
]
# Linha de cada agente e condição que soma os motivos.
TODOS_OS_MOTIVOS = "todos"

Celula = tuple[str, str, str, str]  # (repo, tarefa, condicao, agente)
Valores = dict[Celula, float | None]


# Leitura


def ler_csv(caminho: Path) -> list[dict]:
    with Path(caminho).open(newline="", encoding="utf-8") as arquivo:
        return [{chave: (valor or "").strip() for chave, valor in linha.items()} for linha in csv.DictReader(arquivo)]


def normalizar(nome: str) -> str:
    """Nome de critério sem acento, em minúsculas, para casar `Nomenclatura` e `nomenclatura`."""
    sem_acento = unicodedata.normalize("NFKD", nome)
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).strip().lower()


def numero(texto: str) -> float | None:
    """Número do CSV, ou `None` para `n/a` e campo vazio."""
    return None if texto in ("", NA) else float(texto)


def celula_da_linha(linha: dict) -> Celula:
    return (linha["repo"], linha["tarefa"], linha["condicao"], linha["agente"])


def formatacao_cobrada(linha_base: list[dict]) -> dict[str, bool]:
    """Se cada tarefa cobrava o formatador na revisão inicial (Seção 12.3)."""
    return {linha["tarefa"]: linha["formatacao_cobrada"] == "sim" for linha in linha_base}


def criterios_descartados(concordancia: list[dict]) -> frozenset[str]:
    """Critérios com kappa abaixo de 0,667, que saem da análise (Seção 16)."""
    return frozenset(
        normalizar(linha["criterio"])
        for linha in concordancia
        if linha["leitura"] == "descartado" and linha["criterio"] != "geral"
    )


# Estatísticas


def mediana_e_iqr(valores: list[float]) -> dict:
    """Mediana, quartis e amplitude interquartil por interpolação linear (Seção 8.11)."""
    if not valores:
        return {"mediana": None, "q1": None, "q3": None, "iqr": None}
    q1, mediana, q3 = (float(q) for q in np.quantile(valores, [0.25, 0.5, 0.75], method="linear"))
    return {"mediana": mediana, "q1": q1, "q3": q3, "iqr": q3 - q1}


def delta_de_cliff(x: list[float], y: list[float]) -> float:
    """P(x > y) - P(x < y) sobre todos os pares entre os dois grupos."""
    maiores = sum(a > b for a in x for b in y)
    menores = sum(a < b for a in x for b in y)
    return (maiores - menores) / (len(x) * len(y))


def magnitude_de_romano(delta: float) -> str:
    """Leitura do delta de Cliff, em módulo, pelos limiares da Seção 15."""
    for limite, leitura in FAIXAS_DE_ROMANO:
        if abs(delta) < limite:
            return leitura
    return "grande"


def holm(pvalores: list[float | None]) -> tuple[list[float | None], list[bool | None]]:
    """Valores p corrigidos por Holm-Bonferroni e a decisão a 5%, com o número de testes fixo.

    Um teste sem valor p (todas as tarefas empatadas) entra como p = 1. Ele fica por
    último na ordem e não muda a correção dos outros, e o número de testes continua 4.
    """
    preenchidos = [1.0 if p is None else p for p in pvalores]
    rejeita, corrigidos, _, _ = multipletests(preenchidos, alpha=ALFA, method="holm")
    return (
        [None if p is None else float(c) for p, c in zip(pvalores, corrigidos, strict=True)],
        [None if p is None else bool(r) for p, r in zip(pvalores, rejeita, strict=True)],
    )


def comparar(valores_a: dict[str, float], valores_b: dict[str, float]) -> dict:
    """Wilcoxon pareado e delta de Cliff sobre as tarefas com valor nas duas condições.

    O delta vai da condição b para a condição a. Um delta positivo quer dizer valores
    maiores na condição b (2 na QP1, 3 na QP2).
    """
    tarefas = sorted(set(valores_a) & set(valores_b))
    a = [valores_a[t] for t in tarefas]
    b = [valores_b[t] for t in tarefas]
    diferencas = [round(y - x, CASAS) for x, y in zip(a, b, strict=True)]
    n_sem_empate = sum(d != 0 for d in diferencas)
    estatistica = p_bruto = None
    if n_sem_empate:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)  # aviso de amostra pequena, já assumida na Seção 8.9
            resultado = wilcoxon(diferencas, zero_method="wilcox")
        estatistica, p_bruto = float(resultado.statistic), float(resultado.pvalue)
    delta = delta_de_cliff(b, a) if tarefas else None
    return {
        "n_tarefas": len(tarefas),
        "tarefas": " ".join(tarefas),
        "n_sem_empate": n_sem_empate,
        "estatistica": estatistica,
        "p_bruto": p_bruto,
        "delta_cliff": delta,
        "magnitude_delta": None if delta is None else magnitude_de_romano(delta),
        "mediana_a": statistics.median(a) if a else None,
        "mediana_b": statistics.median(b) if b else None,
    }


# Camada automática


def execucao_falhou(linha: dict) -> bool:
    """Falha da Seção 8.6: sessão que não terminou ou código que o formatador não lê (Seção 12.2)."""
    return linha.get("status", "") in STATUS_DE_FALHA or linha["formatacao"] == "erro_de_sintaxe"


def conformidade(linha: dict, cobrada: bool) -> bool | None:
    """Se a execução é conforme, ou `None` quando não há o que medir."""
    valor = linha["formatacao"]
    if valor == NA:
        return None
    if not cobrada:
        raise ValueError(f"{celula_da_linha(linha)}: formatação {valor!r} numa tarefa que não a cobrava (Seção 12.3)")
    if valor not in ("conforme", "nao_conforme"):
        raise ValueError(f"{celula_da_linha(linha)}: formatação {valor!r} fora dos valores da Seção 12.2")
    return valor == "conforme"


def celulas_automaticas(automatico: list[dict], cobrada: dict[str, bool]) -> dict[Celula, dict]:
    """Densidades e conformidades válidas de cada célula."""
    celulas: dict[Celula, dict] = defaultdict(lambda: {"densidades": [], "conformes": []})
    for linha in automatico:
        if linha["tarefa"] not in cobrada:
            raise ValueError(f"tarefa {linha['tarefa']!r} fora do linha-base.csv")
        dados = celulas[celula_da_linha(linha)]
        if execucao_falhou(linha):
            continue
        densidade = numero(linha["densidade"])
        if densidade is not None:
            dados["densidades"].append(densidade)
        conforme = conformidade(linha, cobrada[linha["tarefa"]])
        if conforme is not None:
            dados["conformes"].append(conforme)
    return dict(celulas)


def proporcao_conforme(conformes: list[bool], cobrada: bool) -> float | None:
    """P_form da Seção 8.3, ou `None` sem formatação cobrada ou sem execução válida."""
    if not cobrada or not conformes:
        return None
    return sum(conformes) / len(conformes)


# Camada humana


def ler_mapeamento(mapeamento: list[dict]) -> tuple[dict[str, tuple[Celula, int]], frozenset[str]]:
    """Célula e execução de cada identificador cego, e os identificadores de treino."""
    celulas, treino = {}, set()
    for linha in mapeamento:
        if linha.get("treino", ""):
            treino.add(linha["identificador"])
        else:
            celulas[linha["identificador"]] = (celula_da_linha(linha), int(linha["execucao"]))
    return celulas, frozenset(treino)


def notas_por_execucao(conciliado: list[dict], mapeamento: list[dict], descartados: frozenset[str]) -> dict:
    """Notas de cada execução avaliada, por célula: {célula: {execução: {critério: nota ou None}}}."""
    celulas, treino = ler_mapeamento(mapeamento)
    coluna = "nota_final" if conciliado and "nota_final" in conciliado[0] else "nota"
    notas: dict = defaultdict(lambda: defaultdict(dict))
    for linha in conciliado:
        identificador = linha["identificador"]
        if identificador in treino:
            continue
        if identificador not in celulas:
            raise ValueError(f"identificador {identificador!r} fora do mapeamento-cego.csv")
        criterio = normalizar(linha["criterio"])
        if criterio in descartados:
            continue
        celula, execucao = celulas[identificador]
        notas[celula][execucao][criterio] = numero(linha[coluna])
    return notas


def pontuacao_humana(notas: dict[str, float | None], condicao: str) -> float | None:
    """Soma obtida / soma máxima dos critérios aplicáveis. Na condição 1, só os de superfície."""
    aplicaveis = [n for c, n in notas.items() if n is not None and (condicao != "1" or c in CRITERIOS_DE_SUPERFICIE)]
    return sum(aplicaveis) / (2 * len(aplicaveis)) if aplicaveis else None


def resumo_das_duas(valores: list[float]) -> dict:
    """Os dois valores da célula humana, a diferença absoluta e a média (Seções 10 e 13.2)."""
    resumo = {"n": len(valores), "valor": statistics.fmean(valores) if valores else None}
    resumo["valor_1"] = valores[0] if valores else None
    resumo["valor_2"] = valores[1] if len(valores) > 1 else None
    resumo["diferenca_abs"] = abs(valores[0] - valores[1]) if len(valores) > 1 else None
    return resumo


def resumo_humano(celula: Celula, por_execucao: dict) -> dict[str, dict]:
    """Pontuação composta e nota de nomenclatura da célula, em ordem de execução."""
    execucoes = [por_execucao[e] for e in sorted(por_execucao)]
    pontuacoes = [p for p in (pontuacao_humana(n, celula[2]) for n in execucoes) if p is not None]
    nomenclatura = [n["nomenclatura"] for n in execucoes if n.get("nomenclatura") is not None]
    return {"humano": resumo_das_duas(pontuacoes), "nomenclatura": resumo_das_duas(nomenclatura)}


# Superfície (QP1)


def lint_normalizado(medianas: dict[Celula, float | None]) -> Valores:
    """D_lint_norm da Seção 13.1 sobre as células de um agente nas condições 1 e 2."""
    observadas = [v for v in medianas.values() if v is not None]
    if not observadas:
        return dict.fromkeys(medianas)
    v_min, v_max = min(observadas), max(observadas)
    if v_min == v_max:
        return {c: None if v is None else 1.0 for c, v in medianas.items()}
    return {c: None if v is None else 1 - (v - v_min) / (v_max - v_min) for c, v in medianas.items()}


def pontuacao_de_superficie(p_form: float | None, d_lint: float | None, n_nom: float | None) -> tuple:
    """S_sup e o número de componentes. Sem lint, a célula não tem execução válida (Seção 8.6)."""
    if d_lint is None:
        return None, 0
    componentes = [c for c in (p_form, d_lint, n_nom) if c is not None]
    return statistics.fmean(componentes), len(componentes)


# Montagem


def sinalizacao(celula: Celula, automaticas: dict, humanos: dict, cobrada: dict[str, bool]) -> str:
    """Marcas da célula para as tabelas (Seções 8.1, 8.6 e 12.3)."""
    marcas = []
    if not cobrada[celula[1]]:
        marcas.append("formatacao_nao_cobrada")
    if len(automaticas.get("densidades", [])) < EXECUCOES_AUTOMATICAS:
        marcas.append("execucoes_faltantes")
    if humanos["humano"]["n"] < EXECUCOES_HUMANAS:
        marcas.append("avaliacoes_faltantes")
    return "+".join(marcas)


def linha_de_resultado(celula: Celula, medida: str, sinal: str, **campos) -> dict:
    repo, tarefa, condicao, agente = celula
    linha = {"repo": repo, "tarefa": tarefa, "condicao": condicao, "agente": agente, "medida": medida}
    return linha | campos | {"sinalizacao": sinal}


def linhas_da_celula(celula: Celula, automaticas: dict, humanos: dict, cobrada: dict, sinal: str) -> list[dict]:
    densidades = automaticas.get("densidades", [])
    conformes = automaticas.get("conformes", [])
    p_form = proporcao_conforme(conformes, cobrada[celula[1]])
    resumo = mediana_e_iqr(densidades)
    return [
        linha_de_resultado(celula, "densidade", sinal, n=len(densidades), valor=resumo["mediana"], **resumo),
        linha_de_resultado(celula, "formatacao", sinal, n=len(conformes) if p_form is not None else 0, valor=p_form),
        linha_de_resultado(celula, "humano", sinal, **humanos["humano"]),
        linha_de_resultado(celula, "nomenclatura", sinal, **humanos["nomenclatura"]),
    ]


def linhas_de_superficie(agente: str, por_celula: dict[Celula, dict]) -> list[dict]:
    """Componentes de S_sup e a composta, nas condições 1 e 2 de um agente."""
    celulas = sorted(c for c in por_celula if c[3] == agente and c[2] in ("1", "2"))
    medianas = {c: por_celula[c]["densidade"]["valor"] for c in celulas}
    lint = lint_normalizado(medianas)
    linhas = []
    for celula in celulas:
        dados = por_celula[celula]
        nomenclatura = dados["nomenclatura"]["valor"]
        n_nom = None if nomenclatura is None else nomenclatura / 2
        s_sup, n_componentes = pontuacao_de_superficie(dados["formatacao"]["valor"], lint[celula], n_nom)
        sinal = dados["densidade"]["sinalizacao"]
        linhas += [
            linha_de_resultado(celula, "lint_norm", sinal, valor=lint[celula]),
            linha_de_resultado(celula, "nomenclatura_norm", sinal, valor=n_nom),
            linha_de_resultado(celula, "s_sup", sinal, valor=s_sup, n_componentes=n_componentes),
        ]
    return linhas


def resultados(automatico: list[dict], notas: dict, cobrada: dict[str, bool]) -> list[dict]:
    """Linhas do `resultados.csv`: medidas de cada célula e, nas condições 1 e 2, S_sup."""
    automaticas = celulas_automaticas(automatico, cobrada)
    linhas = []
    for celula in sorted(set(automaticas) | set(notas)):
        humanos = resumo_humano(celula, notas.get(celula, {}))
        sinal = sinalizacao(celula, automaticas.get(celula, {}), humanos, cobrada)
        linhas += linhas_da_celula(celula, automaticas.get(celula, {}), humanos, cobrada, sinal)
    por_celula: dict[Celula, dict] = defaultdict(dict)
    for linha in linhas:
        por_celula[celula_da_linha(linha)][linha["medida"]] = linha
    for agente in AGENTES:
        linhas += linhas_de_superficie(agente, por_celula)
    return linhas


def valores_da_medida(linhas: list[dict], medida: str) -> Valores:
    return {celula_da_linha(linha): linha["valor"] for linha in linhas if linha["medida"] == medida}


def valores_por_tarefa(valores: Valores, agente: str, condicao: str) -> dict[str, float]:
    return {c[1]: v for c, v in valores.items() if c[3] == agente and c[2] == condicao and v is not None}


def testes(linhas: list[dict]) -> list[dict]:
    """Os quatro testes da Seção 8.8, com o valor p bruto e o corrigido lado a lado."""
    saida = []
    for teste, questao, agente, cond_a, cond_b, variavel in TESTES:
        valores = valores_da_medida(linhas, variavel)
        resultado = comparar(valores_por_tarefa(valores, agente, cond_a), valores_por_tarefa(valores, agente, cond_b))
        saida.append(
            {"teste": teste, "questao": questao, "agente": agente, "condicao_a": cond_a, "condicao_b": cond_b}
            | {"variavel": variavel, "metodo": METODO}
            | {"versao_scipy": scipy.__version__, "versao_statsmodels": statsmodels.__version__}
            | resultado
        )
    corrigidos, rejeita = holm([linha["p_bruto"] for linha in saida])
    for linha, p_holm, decisao in zip(saida, corrigidos, rejeita, strict=True):
        linha["p_holm"] = p_holm
        linha["rejeita_holm"] = None if decisao is None else ("sim" if decisao else "nao")
    return saida


def analise_do_corte(linhas: list[dict]) -> list[dict]:
    """Seção 14: tarefas anteriores ao corte contra as demais, por agente e condição."""
    saida = []
    for medida, agente, condicao, grupo in itertools.product(
        ("densidade", "formatacao", "humano"), AGENTES, CONDICOES, ("antes_do_corte", "demais")
    ):
        por_tarefa = valores_por_tarefa(valores_da_medida(linhas, medida), agente, condicao)
        tarefas = sorted(t for t in por_tarefa if (t in ANTES_DO_CORTE[agente]) == (grupo == "antes_do_corte"))
        valores = [por_tarefa[t] for t in tarefas]
        saida.append(
            {"agente": agente, "grupo": grupo, "condicao": condicao, "medida": medida}
            | {"n_tarefas": len(tarefas), "tarefas": " ".join(tarefas)}
            | {"mediana": statistics.median(valores) if valores else None}
        )
    return saida


def agregado(linhas: list[dict]) -> list[dict]:
    """Seção 8.7: mediana entre os agentes por tarefa e condição, só descritiva."""
    grupos: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for linha in linhas:
        if linha["medida"] in ("densidade", "formatacao", "humano", "s_sup") and linha["valor"] is not None:
            grupos[(linha["tarefa"], linha["condicao"], linha["medida"])].append(linha["valor"])
    return [
        {"tarefa": t, "condicao": c, "medida": m, "n_agentes": len(v), "mediana": statistics.median(v)}
        for (t, c, m), v in sorted(grupos.items())
    ]


def invalidas_por_condicao(tentativas: list[dict], automatico: list[dict]) -> list[dict]:
    """Seção 19: tentativas inválidas por agente, condição e motivo, com a taxa.

    As válidas são as execuções do `automatico.csv` que não falharam. A taxa divide
    as inválidas do motivo por todas as tentativas do agente na condição, válidas
    e inválidas, e na linha `todos` ela é a taxa de tentativas inválidas da Seção 19.
    """
    motivos = list(validade.MOTIVOS) + sorted({t["motivo"] for t in tentativas} - set(validade.MOTIVOS))
    saida = []
    for agente, condicao in itertools.product(AGENTES, CONDICOES):
        do_grupo = [t for t in tentativas if (t["agente"], t["condicao"]) == (agente, condicao)]
        validas = sum(
            1
            for linha in automatico
            if (linha["agente"], linha["condicao"]) == (agente, condicao) and not execucao_falhou(linha)
        )
        total = validas + len(do_grupo)
        for motivo in [*motivos, TODOS_OS_MOTIVOS]:
            escolhidas = [t for t in do_grupo if motivo in (TODOS_OS_MOTIVOS, t["motivo"])]
            execucoes = {(t["repo"], t["tarefa"], t["execucao"]) for t in escolhidas}
            saida.append(
                {"agente": agente, "condicao": condicao, "motivo": motivo}
                | {"tentativas_invalidas": len(escolhidas), "execucoes_afetadas": len(execucoes)}
                | {"tentativas_validas": validas, "taxa_invalidas": len(escolhidas) / total if total else None}
            )
    return saida


def ler_tentativas_invalidas(caminho: Path) -> list[dict]:
    """O CSV do `situacao_coleta.py`, que precisa existir mesmo sem nenhuma tentativa inválida."""
    if not caminho.is_file():
        raise FileNotFoundError(
            f"falta {caminho}. Grave-o com `python3 scripts/situacao_coleta.py --csv` antes da análise (Seção 19)."
        )
    return ler_csv(caminho)


def analisar(dados: Path) -> dict[str, list[dict]]:
    """Todas as saídas a partir dos CSVs de `dados`."""
    cobrada = formatacao_cobrada(ler_csv(dados / "linha-base.csv"))
    descartados = criterios_descartados(ler_csv(dados / "concordancia.csv"))
    notas = notas_por_execucao(
        ler_csv(dados / "humano-conciliado.csv"), ler_csv(dados / "mapeamento-cego.csv"), descartados
    )
    automatico = ler_csv(dados / "automatico.csv")
    linhas = resultados(automatico, notas, cobrada)
    tentativas = ler_tentativas_invalidas(dados / "tentativas-invalidas.csv")
    return {
        "resultados": linhas,
        "testes": testes(linhas),
        "corte": analise_do_corte(linhas),
        "agregado": agregado(linhas),
        "invalidas-por-condicao": invalidas_por_condicao(tentativas, automatico),
    }


# Gravação


def formatar(valor) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return NA
    if isinstance(valor, float):
        return f"{valor:.10f}"
    return str(valor)


def gravar_csv(caminho: Path, colunas: list[str], linhas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({coluna: formatar(linha.get(coluna)) for coluna in colunas})


SAIDAS = {
    "resultados": COLUNAS_RESULTADOS,
    "testes": COLUNAS_TESTES,
    "corte": COLUNAS_CORTE,
    "agregado": COLUNAS_AGREGADO,
    "invalidas-por-condicao": COLUNAS_INVALIDAS,
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dados", type=Path, default=Path("dados/processados"))
    parser.add_argument("--saida", type=Path, default=Path("dados/processados"))
    args = parser.parse_args(argv)
    saidas = analisar(args.dados)
    for nome, colunas in SAIDAS.items():
        gravar_csv(args.saida / f"{nome}.csv", colunas, saidas[nome])
    print(f"numpy {np.__version__}, scipy {scipy.__version__}, statsmodels {statsmodels.__version__}")
    for linha in saidas["testes"]:
        print(*(formatar(linha[c]) for c in ("teste", "agente", "n_sem_empate", "p_bruto", "p_holm", "delta_cliff")))


if __name__ == "__main__":
    main()
