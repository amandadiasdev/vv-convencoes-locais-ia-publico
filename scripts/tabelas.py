# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "numpy==2.3.5",
#     "scipy==1.16.3",
#     "statsmodels==0.14.6",
#     "pandas==2.3.3",
#     "jinja2==3.1.6",
#     "matplotlib==3.10.7",
# ]
# ///
"""Tabelas e figura de resultados para o artigo (issue #22).

Uso:
    uv run scripts/tabelas.py [--dados dados/processados] \\
        [--tabelas-csv dados/processados/tabelas] [--tabelas-tex dados/processados/tabelas-tex] \\
        [--figuras dados/processados/figuras]

Lê `resultados.csv`, `testes.csv` e `invalidas-por-condicao.csv` (#21),
`concordancia.csv` (#20) e `automatico.csv` (#14). Cada tabela sai duas vezes, com o mesmo nome. O CSV guarda
os números sem arredondar, e o `.tex` guarda só o miolo (`tabular`, no padrão
`booktabs`), com vírgula decimal, para entrar no artigo com `\\input`. Legenda e
rótulo ficam escritos à mão no `sigconf.tex`.

Tabelas, uma por agente quando são por célula:

- `automaticas-<agente>`, densidade de violações (mediana, IQR e execuções
  válidas) e proporção de conformidade de formatação, nas três condições.
- `superficie-<agente>`, os três componentes de S_sup separados e a composta, nas
  condições 1 e 2 (Seção 13.1).
- `humano-<agente>`, as duas pontuações humanas da célula, a diferença absoluta e
  a média (Seções 10 e 13.2).
- `testes`, os dois testes com valor p bruto e corrigido lado a lado e o delta
  de Cliff.
- `concordancia`, o kappa por critério, a leitura da Seção 16 e a taxa de
  divergências.
- `tentativas-invalidas`, uma linha por agente e condição, com as tentativas
  inválidas de cada motivo, o total, as válidas e a taxa (Seção 19).

A coluna `Sinal` marca a célula com `f` (formatação não cobrada, Seção 12.3), `e`
(execuções automáticas faltantes, Seção 8.6) e `a` (avaliação humana faltante).

A figura `dispersao.pdf` mostra a densidade de violações de cada execução, uma
coluna por célula, com um traço na mediana, em um painel por agente.

A tabela de correção funcional espera o formato do `funcional.csv` (#15) e não é
gerada aqui.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import analise
import matplotlib.pyplot as plt
import pandas as pd

SINAIS = {"formatacao_nao_cobrada": "f", "execucoes_faltantes": "e", "avaliacoes_faltantes": "a"}
NOMES_DOS_AGENTES = {"claude-code": "Claude Code"}
# Paleta categórica validada para daltonismo. O marcador de cada condição repete a cor.
ESTILO_DA_CONDICAO = {"1": ("#2a78d6", "o"), "2": ("#eb6834", "s"), "3": ("#1baf7a", "^")}
CASAS_DECIMAIS = {"p bruto": 4, "p Holm": 4}
# Nome de cada motivo de tentativa inválida (Seção 19) na tabela do artigo.
NOMES_DOS_MOTIVOS = {
    "tempo_esgotado": "Tempo esgotado",
    "falha_da_sessao": "Falha da sessão",
    "sem_codigo_python": "Sem código Python",
    "erro_de_sintaxe": "Erro de sintaxe",
}

Indice = dict[tuple[str, str, str], dict[str, dict]]


def sinal(texto: str) -> str:
    return "".join(SINAIS[marca] for marca in texto.split("+") if marca)


def indexar(resultados: list[dict]) -> Indice:
    """Linhas do `resultados.csv` por (agente, tarefa, condição) e medida."""
    indice: Indice = {}
    for linha in resultados:
        chave = (linha["agente"], linha["tarefa"], linha["condicao"])
        indice.setdefault(chave, {})[linha["medida"]] = linha
    return indice


def celulas_do_agente(indice: Indice, agente: str, condicoes: tuple[str, ...]) -> list[tuple[str, str, dict]]:
    return [(t, c, indice[(a, t, c)]) for a, t, c in sorted(indice) if a == agente and c in condicoes]


def quadro(linhas: list[dict]) -> pd.DataFrame:
    """Tabela com os valores como vieram, sem converter contagens em número de ponto flutuante."""
    return pd.DataFrame(linhas, dtype=object)


def inteiro(texto: str) -> int | None:
    return None if texto in ("", analise.NA) else int(texto)


def tabela_automaticas(indice: Indice, agente: str) -> pd.DataFrame:
    linhas = []
    for tarefa, condicao, medidas in celulas_do_agente(indice, agente, analise.CONDICOES):
        densidade, formatacao = medidas["densidade"], medidas["formatacao"]
        linhas.append(
            {"Tarefa": tarefa, "Condição": condicao}
            | {"Densidade": analise.numero(densidade["mediana"]), "IQR": analise.numero(densidade["iqr"])}
            | {"Execuções": inteiro(densidade["n"]), "Formatação": analise.numero(formatacao["valor"])}
            | {"Sinal": sinal(densidade["sinalizacao"])}
        )
    return quadro(linhas)


def tabela_superficie(indice: Indice, agente: str) -> pd.DataFrame:
    linhas = []
    for tarefa, condicao, medidas in celulas_do_agente(indice, agente, ("1", "2")):
        linhas.append(
            {"Tarefa": tarefa, "Condição": condicao, "Formatação": analise.numero(medidas["formatacao"]["valor"])}
            | {"Lint": analise.numero(medidas["lint_norm"]["valor"])}
            | {"Nomenclatura": analise.numero(medidas["nomenclatura_norm"]["valor"])}
            | {"Composta": analise.numero(medidas["s_sup"]["valor"])}
            | {"Componentes": inteiro(medidas["s_sup"]["n_componentes"])}
            | {"Sinal": sinal(medidas["s_sup"]["sinalizacao"])}
        )
    return quadro(linhas)


def tabela_humano(indice: Indice, agente: str) -> pd.DataFrame:
    linhas = []
    for tarefa, condicao, medidas in celulas_do_agente(indice, agente, analise.CONDICOES):
        humano = medidas["humano"]
        linhas.append(
            {"Tarefa": tarefa, "Condição": condicao}
            | {"Execução 1": analise.numero(humano["valor_1"]), "Execução 2": analise.numero(humano["valor_2"])}
            | {"Diferença": analise.numero(humano["diferenca_abs"]), "Média": analise.numero(humano["valor"])}
            | {"Sinal": sinal(humano["sinalizacao"])}
        )
    return quadro(linhas)


def tabela_testes(testes: list[dict]) -> pd.DataFrame:
    linhas = []
    for teste in testes:
        linhas.append(
            {"Teste": teste["teste"], "Questão": teste["questao"], "Agente": NOMES_DOS_AGENTES[teste["agente"]]}
            | {"Condições": f"{teste['condicao_a']} e {teste['condicao_b']}", "Tarefas": inteiro(teste["n_tarefas"])}
            | {"Sem empate": inteiro(teste["n_sem_empate"]), "W": analise.numero(teste["estatistica"])}
            | {"p bruto": analise.numero(teste["p_bruto"]), "p Holm": analise.numero(teste["p_holm"])}
            | {"Delta de Cliff": analise.numero(teste["delta_cliff"]), "Magnitude": teste["magnitude_delta"]}
        )
    return quadro(linhas)


def tabela_concordancia(concordancia: list[dict]) -> pd.DataFrame:
    linhas = []
    for linha in concordancia:
        kappa = linha["kappa_linear"]
        linhas.append(
            {"Critério": linha["criterio"], "Pares": inteiro(linha["n_pares"])}
            | {"Kappa": kappa if kappa == "indefinido" else float(kappa), "Leitura": linha["leitura"]}
            | {"Divergência": analise.numero(linha["taxa_divergencia"])}
            | {"n/a divergente": inteiro(linha["n_na_divergente"])}
        )
    return quadro(linhas)


def tabela_invalidas(invalidas: list[dict]) -> pd.DataFrame:
    """Tentativas inválidas por agente e condição, com uma coluna por motivo (Seção 19)."""
    grupos: dict[tuple[str, str], dict] = {}
    for linha in invalidas:
        grupo = grupos.setdefault((linha["agente"], linha["condicao"]), {})
        if linha["motivo"] == analise.TODOS_OS_MOTIVOS:
            grupo |= {"Inválidas": inteiro(linha["tentativas_invalidas"])}
            grupo |= {"Válidas": inteiro(linha["tentativas_validas"]), "Taxa": analise.numero(linha["taxa_invalidas"])}
        else:
            grupo[NOMES_DOS_MOTIVOS.get(linha["motivo"], linha["motivo"])] = inteiro(linha["tentativas_invalidas"])
    linhas = [
        {"Agente": NOMES_DOS_AGENTES[agente], "Condição": condicao} | grupos[(agente, condicao)]
        for agente, condicao in sorted(grupos)
    ]
    return quadro(linhas)


def celula_tex(valor, casas: int) -> str:
    """Texto de uma célula no `.tex`, com vírgula decimal e `n/a` no lugar de vazio."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return analise.NA
    if isinstance(valor, float):
        return f"{valor:.{casas}f}".replace(".", ",")
    return str(valor)


def gravar_tabela(tabela: pd.DataFrame, nome: str, pasta_csv: Path, pasta_tex: Path) -> None:
    pasta_csv.mkdir(parents=True, exist_ok=True)
    pasta_tex.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(pasta_csv / f"{nome}.csv", index=False, na_rep=analise.NA)
    texto = pd.DataFrame(
        {coluna: [celula_tex(v, CASAS_DECIMAIS.get(coluna, 2)) for v in tabela[coluna]] for coluna in tabela.columns}
    )
    texto.to_latex(pasta_tex / f"{nome}.tex", index=False, escape=True)


def densidades_por_celula(automatico: list[dict], agente: str) -> dict[tuple[str, str], list[float]]:
    """Densidade de cada execução válida, por (tarefa, condição), com as regras do `analise.py`."""
    celulas: dict[tuple[str, str], list[float]] = {}
    for linha in automatico:
        if linha["agente"] != agente:
            continue
        valores = celulas.setdefault((linha["tarefa"], linha["condicao"]), [])
        densidade = analise.numero(linha["densidade"])
        if densidade is not None and not analise.execucao_falhou(linha):
            valores.append(densidade)
    return celulas


def desenhar_painel(eixo, celulas: dict[tuple[str, str], list[float]], titulo: str) -> None:
    rotulos = []
    for posicao, ((tarefa, condicao), valores) in enumerate(sorted(celulas.items())):
        cor, marcador = ESTILO_DA_CONDICAO[condicao]
        # Deslocamento fixo e pequeno de cada execução, para que execuções com o mesmo valor não se escondam.
        xs = [posicao + 0.08 * (k - (len(valores) - 1) / 2) for k in range(len(valores))]
        eixo.scatter(xs, valores, s=14, color=cor, marker=marcador, zorder=3)
        if valores:
            mediana = analise.mediana_e_iqr(valores)["mediana"]
            eixo.hlines(mediana, posicao - 0.3, posicao + 0.3, color="#1f2433", linewidth=1.5, zorder=4)
        rotulos.append(f"{tarefa} c{condicao}")
    eixo.set_xticks(range(len(rotulos)), labels=rotulos, rotation=90, fontsize=6)
    eixo.set_title(titulo, fontsize=9)
    eixo.set_ylabel("violações por 100 linhas", fontsize=8)
    eixo.grid(axis="y", color="#d9d9d9", linewidth=0.5)
    eixo.set_axisbelow(True)


def figura_dispersao(automatico: list[dict], caminho: Path) -> None:
    """Uma coluna por célula, um ponto por execução e um traço na mediana, um painel por agente."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura, eixos = plt.subplots(
        len(analise.AGENTES), 1, figsize=(7, 5.5), sharey=True, squeeze=False, layout="constrained"
    )
    for eixo, agente in zip(eixos[:, 0], analise.AGENTES, strict=True):
        desenhar_painel(eixo, densidades_por_celula(automatico, agente), NOMES_DOS_AGENTES[agente])
    marcas = [
        plt.Line2D([], [], color=cor, marker=marcador, linestyle="", label=f"condição {condicao}")
        for condicao, (cor, marcador) in ESTILO_DA_CONDICAO.items()
    ]
    figura.legend(handles=marcas, fontsize=7, loc="outside upper center", ncols=3, frameon=False)
    # Sem data de criação, o PDF sai igual a cada rodada, e o `git status` mostra só mudança de dado.
    figura.savefig(caminho, metadata={"CreationDate": None})
    plt.close(figura)


def gerar(dados: Path, pasta_csv: Path, pasta_tex: Path, pasta_figuras: Path) -> list[str]:
    """Grava todas as tabelas e a figura, e devolve os nomes das tabelas."""
    indice = indexar(analise.ler_csv(dados / "resultados.csv"))
    tabelas = {}
    for agente in analise.AGENTES:
        tabelas[f"automaticas-{agente}"] = tabela_automaticas(indice, agente)
        tabelas[f"superficie-{agente}"] = tabela_superficie(indice, agente)
        tabelas[f"humano-{agente}"] = tabela_humano(indice, agente)
    tabelas["testes"] = tabela_testes(analise.ler_csv(dados / "testes.csv"))
    tabelas["concordancia"] = tabela_concordancia(analise.ler_csv(dados / "concordancia.csv"))
    tabelas["tentativas-invalidas"] = tabela_invalidas(analise.ler_csv(dados / "invalidas-por-condicao.csv"))
    for nome, tabela in tabelas.items():
        gravar_tabela(tabela, nome, pasta_csv, pasta_tex)
    figura_dispersao(analise.ler_csv(dados / "automatico.csv"), pasta_figuras / "dispersao.pdf")
    return list(tabelas)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dados", type=Path, default=Path("dados/processados"))
    parser.add_argument("--tabelas-csv", type=Path, default=Path("dados/processados/tabelas"))
    parser.add_argument("--tabelas-tex", type=Path, default=Path("dados/processados/tabelas-tex"))
    parser.add_argument("--figuras", type=Path, default=Path("dados/processados/figuras"))
    args = parser.parse_args(argv)
    nomes = gerar(args.dados, args.tabelas_csv, args.tabelas_tex, args.figuras)
    print(f"pandas {pd.__version__}, matplotlib {matplotlib.__version__}: {len(nomes)} tabelas e dispersao.pdf")


if __name__ == "__main__":
    main()
