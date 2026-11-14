"""Validade de uma tentativa e registro das tentativas inválidas (protocolo, Seção 19).

Toda célula termina a coleta com cinco execuções válidas. Uma tentativa é válida
quando cumpre as três condições da Seção 19:

1. A sessão terminou sozinha dentro do limite de tempo (`status` `concluida`).
2. O `mudancas.diff` acrescenta ou modifica ao menos um arquivo `.py` ou `.pyi`.
3. Todo arquivo Python acrescentado ou modificado passa no `ast.parse` do Python
   que roda o `scripts/executar.py`.

A conferência lê os arquivos inteiros da cópia, por isso o `executar.py` a chama
antes de apagar a pasta de trabalho. Um arquivo que o agente apagou não conta como
código Python da tentativa.

A tentativa inválida vai para
`dados/brutos/tentativas-invalidas/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/tentativa-<n>/`,
e a pasta da execução só nasce com a tentativa válida. Com três tentativas
inválidas, a execução para e espera a decisão do grupo.

Este módulo usa só a biblioteca padrão, e o `situacao_coleta.py` também o importa.
"""

import ast
import json
import platform
import re
import warnings
from pathlib import Path

PASTA_DAS_INVALIDAS = "tentativas-invalidas"
LIMITE_DE_INVALIDAS = 3
EXTENSOES_PYTHON = (".py", ".pyi")
# Motivos de uma tentativa inválida, na ordem em que a conferência os testa.
MOTIVOS = ("tempo_esgotado", "falha_da_sessao", "sem_codigo_python", "erro_de_sintaxe")
MOTIVO_DO_STATUS = {"timeout": "tempo_esgotado", "falha": "falha_da_sessao"}
PADRAO_DA_TENTATIVA = re.compile(r"tentativa-(\d+)")


def python_alterado(alterados: list[str]) -> list[str]:
    """Os arquivos `.py` e `.pyi` de uma lista de arquivos acrescentados ou modificados."""
    return sorted(arquivo for arquivo in alterados if arquivo.endswith(EXTENSOES_PYTHON))


def erro_de_sintaxe(arquivo: Path, nome: str) -> str | None:
    """O erro que o `ast.parse` acha no arquivo, ou `None` quando ele lê sem erro.

    Os avisos de sintaxe (uma sequência de escape inválida, por exemplo) não
    tornam o código ilegível e ficam calados.
    """
    try:
        fonte = arquivo.read_bytes()
    except OSError as erro:
        return f"{nome}: não foi possível ler ({erro.strerror or erro})"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(fonte, filename=nome)
    except SyntaxError as erro:
        return f"{nome}:{erro.lineno}: {erro.msg}"
    except ValueError as erro:
        return f"{nome}: {erro}"
    return None


def classificar(status: str, copia: Path, alterados: list[str]) -> dict:
    """Classifica a tentativa pela Seção 19 e devolve os campos dos metadados.

    `alterados` são os caminhos, relativos à cópia, que o diff acrescenta ou
    modifica. O primeiro motivo encontrado decide, na ordem de `MOTIVOS`.
    """
    arquivos = python_alterado(alterados)
    erros = [e for e in (erro_de_sintaxe(copia / nome, nome) for nome in arquivos) if e]
    if status != "concluida":
        motivo = MOTIVO_DO_STATUS.get(status, "falha_da_sessao")
    elif not arquivos:
        motivo = "sem_codigo_python"
    elif erros:
        motivo = "erro_de_sintaxe"
    else:
        motivo = None
    return {
        "valida": motivo is None,
        "motivo_invalida": motivo,
        "arquivos_python_alterados": arquivos,
        "erros_de_sintaxe": erros,
        "versao_python_conferencia": platform.python_version(),
    }


def linhas_do_contexto(conferencia: dict) -> list[str]:
    """O trecho do `contexto.txt` com o resultado da conferência."""
    linhas = ["", f"[validade] conferência da Seção 19, Python {conferencia['versao_python_conferencia']}:"]
    linhas += [f"  arquivo Python: {nome}" for nome in conferencia["arquivos_python_alterados"]]
    linhas += [f"  ERRO DE SINTAXE: {erro}" for erro in conferencia["erros_de_sintaxe"]]
    if conferencia["valida"]:
        return linhas + ["  tentativa válida"]
    return linhas + [f"  tentativa inválida: {conferencia['motivo_invalida']}"]


def pasta_das_invalidas(brutos: Path, repo: str, tarefa: str, condicao: str, agente: str, execucao: str) -> Path:
    """Pasta que guarda as tentativas inválidas de uma execução."""
    return brutos / PASTA_DAS_INVALIDAS / repo / tarefa / condicao / agente / execucao


def tentativas_registradas(pasta: Path) -> list[int]:
    """Números das tentativas inválidas já gravadas numa pasta de execução, em ordem."""
    if not pasta.is_dir():
        return []
    numeros = (PADRAO_DA_TENTATIVA.fullmatch(filho.name) for filho in pasta.iterdir() if filho.is_dir())
    return sorted(int(achado.group(1)) for achado in numeros if achado)


def proxima_tentativa(pasta: Path) -> int:
    """O próximo número livre, um acima da maior tentativa já gravada."""
    return max(tentativas_registradas(pasta), default=0) + 1


def celula_parada(pasta: Path) -> bool:
    """Se a execução já chegou ao limite de tentativas inválidas da Seção 19."""
    return len(tentativas_registradas(pasta)) >= LIMITE_DE_INVALIDAS


def motivo_gravado(pasta_da_tentativa: Path) -> str:
    """O `motivo_invalida` dos metadados de uma tentativa, ou `desconhecido`."""
    try:
        metadados = json.loads((pasta_da_tentativa / "metadados.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "desconhecido"
    return metadados.get("motivo_invalida") or "desconhecido"


def mensagem_final(metadados: dict, pasta: Path) -> str:
    """O aviso para quem executa, depois de gravar uma tentativa."""
    if metadados["valida"]:
        return f"tentativa válida, gravada em {pasta}"
    motivo = metadados["motivo_invalida"]
    detalhe = f" ({'; '.join(metadados['erros_de_sintaxe'])})" if metadados["erros_de_sintaxe"] else ""
    inicio = f"tentativa inválida: {motivo}{detalhe}. Os seis arquivos ficaram em {pasta}."
    if metadados["tentativa"] >= LIMITE_DE_INVALIDAS:
        return (
            f"{inicio} A execução chegou a {LIMITE_DE_INVALIDAS} tentativas inválidas, e a célula está parada "
            "para revisão do grupo (protocolo, Seção 19). Não rode de novo antes da decisão do grupo."
        )
    return f"{inicio} Rode de novo o mesmo comando."
