"""Dados sintéticos com o formato dos CSVs de `dados/processados/`, para testar a análise antes da coleta.

O desenho tem resposta conhecida. Nos dois agentes, a condição 2 supera a 1 em S_sup e a
condição 3 supera a 2 na pontuação humana, nas oito tarefas. Cada teste dá então o menor p
bilateral exato com oito pares (0,0078) e delta de Cliff igual a 1.
"""

import csv
from pathlib import Path

TAREFAS = ("a-1", "a-2", "a-3", "a-4", "b-1", "b-2", "b-3", "b-4")
SEM_FORMATACAO = ("b-2", "b-4")
AGENTES = ("antigravity", "claude-code")
CRITERIOS = (
    "Nomenclatura",
    "Organização estrutural",
    "Uso de abstrações existentes",
    "Tratamento de erros",
    "Padrão arquitetural",
    "Práticas de teste",
)
DESCARTADO = "Práticas de teste"
# Execução que falhou por tempo, para exercitar a Seção 8.6.
FALHA = ("antigravity", "a-1", "2", 5)
# Tentativas inválidas repetidas até dar certo (Seção 19): duas da mesma execução no
# Antigravity, condição 1, e uma no Claude Code, condição 3.
TENTATIVAS_INVALIDAS = [
    {"agente": "antigravity", "repo": "a", "tarefa": "a-2", "condicao": "1", "execucao": "4"}
    | {"tentativa": "1", "motivo": "tempo_esgotado"},
    {"agente": "antigravity", "repo": "a", "tarefa": "a-2", "condicao": "1", "execucao": "4"}
    | {"tentativa": "2", "motivo": "sem_codigo_python"},
    {"agente": "claude-code", "repo": "b", "tarefa": "b-3", "condicao": "3", "execucao": "2"}
    | {"tentativa": "1", "motivo": "erro_de_sintaxe"},
]


def escrever(caminho: Path, linhas: list[dict]) -> None:
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)


def densidade(condicao: str, execucao: int) -> float:
    return {"1": 3.0 + 0.5 * execucao, "2": 1.0 + 0.1 * execucao, "3": 0.5}[condicao]


def linha_automatica(agente: str, tarefa: str, condicao: str, execucao: int) -> dict:
    linha = {"repo": tarefa[0], "tarefa": tarefa, "condicao": condicao, "agente": agente, "execucao": str(execucao)}
    if (agente, tarefa, condicao, execucao) == FALHA:
        return linha | {"densidade": "n/a", "formatacao": "n/a", "status": "timeout"}
    if tarefa in SEM_FORMATACAO:
        formatacao = "n/a"
    else:
        formatacao = "nao_conforme" if condicao == "1" else "conforme"
    return linha | {
        "densidade": f"{densidade(condicao, execucao):.2f}",
        "formatacao": formatacao,
        "status": "concluida",
    }


def nota(condicao: str, criterio: str) -> str:
    if condicao == "1":
        return "0" if criterio == "Nomenclatura" else "2"
    if condicao == "2":
        return "1"
    # O critério descartado pelo kappa recebe 0 na condição 3, e a pontuação só fica 1 se ele sair.
    return "0" if criterio == DESCARTADO else "2"


def celulas():
    for agente in AGENTES:
        for tarefa in TAREFAS:
            for condicao in ("1", "2", "3"):
                yield agente, tarefa, condicao


def gravar(pasta: Path) -> Path:
    """Grava os seis CSVs de entrada da análise em `pasta` e a devolve."""
    automatico, mapeamento, conciliado = [], [], []
    for agente, tarefa, condicao in celulas():
        automatico += [linha_automatica(agente, tarefa, condicao, e) for e in range(1, 6)]
        for execucao in (1, 2):
            identificador = f"{agente}-{tarefa}-{condicao}-{execucao}"
            mapeamento.append(
                {"identificador": identificador, "repo": tarefa[0], "tarefa": tarefa, "condicao": condicao}
                | {"agente": agente, "execucao": str(execucao), "treino": ""}
            )
            conciliado += [
                {"identificador": identificador, "criterio": c, "nota": nota(condicao, c)} for c in CRITERIOS
            ]
    mapeamento.append(
        {"identificador": "treino-1", "repo": "a", "tarefa": "a-1", "condicao": "1"}
        | {"agente": "antigravity", "execucao": "3", "treino": "1"}
    )
    conciliado.append({"identificador": "treino-1", "criterio": "Nomenclatura", "nota": "2"})
    linha_base = [{"tarefa": t, "formatacao_cobrada": "nao" if t in SEM_FORMATACAO else "sim"} for t in TAREFAS]
    resto = {"taxa_divergencia": "0.1000", "n_na_divergente": "0", "motivo": ""}
    concordancia = [
        {"criterio": c, "n_pares": "96", "kappa_linear": "0.9000", "leitura": "confiavel"} | resto for c in CRITERIOS
    ]
    concordancia[-1] |= {"kappa_linear": "0.5000", "leitura": "descartado"}
    concordancia.append(
        {"criterio": "geral", "n_pares": "576", "kappa_linear": "0.5000", "leitura": "descartado"} | resto
    )
    pasta.mkdir(parents=True, exist_ok=True)
    escrever(pasta / "automatico.csv", automatico)
    escrever(pasta / "mapeamento-cego.csv", mapeamento)
    escrever(pasta / "humano-conciliado.csv", conciliado)
    escrever(pasta / "linha-base.csv", linha_base)
    escrever(pasta / "concordancia.csv", concordancia)
    escrever(pasta / "tentativas-invalidas.csv", TENTATIVAS_INVALIDAS)
    return pasta
