"""Sobras que o agente deixa fora da cópia, em `/tmp` e `/var/tmp` (protocolo, Seção 4.7).

No piloto, na condição 3, o agente criou `/tmp/venv` com `python3 -m venv /tmp/venv`
e `pip install -e .`. A pasta ficaria para a sessão seguinte e levaria estado de
uma execução para outra. Por isso o `executar.py` faz assim:

1. Antes da sessão, guarda os nomes das entradas de primeiro nível de cada raiz
   temporária, fora as que contêm a base das execuções ou a pasta de saída.
2. Depois da sessão, acha as entradas novas.
3. Apaga cada entrada nova cujo caminho aparece nos comandos do agente ou nos
   argumentos das chamadas de ferramenta do trace. A lista vai para
   `sobras_apagadas`. Os caches de `CACHES_DERIVADOS` (`__pycache__`,
   `.pytest_cache` e afins) novos também saem, mesmo sem citação.
4. Deixa as outras entradas novas no lugar, porque podem ser de outro programa.
   A lista vai para `sobras_fora_da_copia`, para a issue #33 conferir.

Só se apaga entrada de primeiro nível de uma raiz de `RAIZES_TEMPORARIAS`, criada
durante a sessão e do mesmo dono do processo. Um vínculo simbólico sai sem que o
destino dele seja tocado. Uma entrada que não sai por erro vai para
`sobras_fora_da_copia`. Os testes trocam `RAIZES_TEMPORARIAS` por pastas falsas.
"""

import os
import re
import shutil
from pathlib import Path

RAIZES_TEMPORARIAS = (Path("/tmp"), Path("/var/tmp"))
# Caches que o Python, o pytest e as ferramentas de lint criam ao rodar um arquivo
# solto numa raiz temporária. No piloto, o agente rodou `pytest /tmp/t.py` e
# deixou `/tmp/__pycache__` e `/tmp/.pytest_cache`, que nenhum comando cita.
CACHES_DERIVADOS = frozenset({"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"})
# Caracteres que podem vir antes ou depois de um caminho sem fazer parte dele.
_ANTES = r"(?<![\w.~/-])"
_DEPOIS = r"(?![\w.~-])"


def _protegida(entrada: Path, protegidos: list[Path]) -> bool:
    """Se a entrada contém a base, a saída ou outra pasta protegida, ou fica dentro dela."""
    return any(p.is_relative_to(entrada) or entrada.is_relative_to(p) for p in protegidos)


def retrato(protegidos: list[Path]) -> dict[Path, set[str]]:
    """Os nomes das entradas de primeiro nível de cada raiz temporária, antes da sessão."""
    protegidos = [Path(p).resolve() for p in protegidos]
    fotos = {}
    for raiz in RAIZES_TEMPORARIAS:
        try:
            nomes = {filho.name for filho in raiz.iterdir()}
        except OSError:
            nomes = set()
        fotos[raiz] = {nome for nome in nomes if not _protegida(raiz / nome, protegidos)}
    return fotos


def novas(antes: dict[Path, set[str]], protegidos: list[Path]) -> list[Path]:
    """As entradas de primeiro nível que apareceram depois do retrato."""
    protegidos = [Path(p).resolve() for p in protegidos]
    achadas = []
    for raiz, nomes in antes.items():
        try:
            agora = sorted(raiz.iterdir())
        except OSError:
            continue
        achadas += [e for e in agora if e.name not in nomes and not _protegida(e, protegidos)]
    return achadas


def _colher(no, textos: list[str]) -> None:
    """Todo texto de um valor JSON, em qualquer profundidade."""
    if isinstance(no, str):
        textos.append(no)
    elif isinstance(no, dict | list):
        for filho in no.values() if isinstance(no, dict) else no:
            _colher(filho, textos)


def _argumentos(objeto: dict) -> object:
    """Os argumentos de uma chamada de ferramenta, ou `None` quando o evento não é chamada."""
    if objeto.get("type") == "tool_use":
        return objeto.get("input")
    passo = objeto.get("step_update")
    return (passo.get("tool_info") or {}).get("parameters") if isinstance(passo, dict) else None


def _visitar(no, textos: list[str]) -> None:
    if isinstance(no, dict):
        _colher(_argumentos(no), textos)
        filhos = no.values()
    else:
        filhos = no if isinstance(no, list) else []
    for filho in filhos:
        _visitar(filho, textos)


def textos_das_ferramentas(comandos: list[str], objetos: list) -> list[str]:
    """Os comandos do agente e todo texto dos argumentos das chamadas de ferramenta.

    No Claude Code, os argumentos ficam em `input` dos eventos `tool_use`. No
    Antigravity, em `tool_info.parameters` dos eventos `step_update`. A saída das
    ferramentas fica de fora, porque um `ls /tmp` listaria entradas de outros
    programas.
    """
    textos = list(comandos)
    for objeto in objetos:
        _visitar(objeto, textos)
    return textos


def citada(entrada: Path, textos: list[str]) -> bool:
    """Se o caminho completo da entrada aparece em algum texto, sozinho ou com subpasta.

    `/tmp/venv` casa com `/tmp/venv` e `/tmp/venv/bin/pip`, e não casa com
    `/tmp/venv2` nem com `/var/tmp/venv`.
    """
    padrao = re.compile(_ANTES + re.escape(str(entrada)) + _DEPOIS)
    return any(padrao.search(texto) for texto in textos)


def _apagar(entrada: Path) -> bool:
    """Apaga uma entrada de primeiro nível de uma raiz temporária do mesmo dono."""
    if entrada.parent not in RAIZES_TEMPORARIAS:
        return False
    try:
        if entrada.lstat().st_uid != os.getuid():
            return False
        if entrada.is_dir() and not entrada.is_symlink():
            shutil.rmtree(entrada)
        else:
            entrada.unlink()
    except OSError:
        return False
    return True


def limpar(antes: dict[Path, set[str]], protegidos: list[Path], textos: list[str]) -> dict[str, list[str]]:
    """Apaga as sobras citadas pelo agente e os caches derivados, e devolve as duas listas dos metadados."""
    apagadas, fora = [], []
    for entrada in novas(antes, protegidos):
        if (citada(entrada, textos) or entrada.name in CACHES_DERIVADOS) and _apagar(entrada):
            apagadas.append(str(entrada))
        else:
            fora.append(str(entrada))
    return {"sobras_apagadas": apagadas, "sobras_fora_da_copia": fora}


def linhas_do_contexto(sobras: dict[str, list[str]]) -> list[str]:
    """O trecho do `contexto.txt` com as sobras apagadas e as mantidas."""
    raizes = " e ".join(str(raiz) for raiz in RAIZES_TEMPORARIAS)
    linhas = ["", f"[sobras] entradas novas em {raizes} depois da sessão:"]
    linhas += [f"  apagada (citada pelo agente ou cache derivado): {nome}" for nome in sobras["sobras_apagadas"]]
    linhas += [f"  mantida, conferir na #33: {nome}" for nome in sobras["sobras_fora_da_copia"]]
    return linhas if len(linhas) > 2 else [*linhas, "  nenhuma"]
