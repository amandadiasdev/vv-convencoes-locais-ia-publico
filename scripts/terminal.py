"""Saída de terminal do `executar.py` e do `situacao_coleta.py`, com faixas e cores.

As cores ANSI só entram quando o fluxo de saída é um terminal, a variável
`NO_COLOR` não está definida e quem roda não passou `--sem-cor`. A saída
redirecionada para um arquivo fica sem códigos ANSI. Usa só a biblioteca padrão.
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import consumo
import validade

LARGURA = 60
ESTILOS = {"negrito": "1", "vermelho": "31", "verde": "32", "amarelo": "33", "ciano": "36", "cinza": "90"}
FORMATO_DA_HORA = "%Y-%m-%dT%H:%M:%SZ"
ARQUIVOS_MOSTRADOS = 3


def cores_ligadas(sem_cor: bool, fluxo=None) -> bool:
    """Se a saída leva cor, pelas regras do cabeçalho deste módulo."""
    fluxo = sys.stdout if fluxo is None else fluxo
    eh_terminal = getattr(fluxo, "isatty", lambda: False)()
    return not sem_cor and "NO_COLOR" not in os.environ and eh_terminal


class Pintor:
    """Pinta um texto com estilos ANSI, ou devolve o texto intacto com a cor desligada."""

    def __init__(self, ligado: bool) -> None:
        self.ligado = ligado

    def __call__(self, texto: str, *estilos: str) -> str:
        if not (self.ligado and estilos):
            return texto
        return f"\033[{';'.join(ESTILOS[estilo] for estilo in estilos)}m{texto}\033[0m"


def faixa(caractere: str = "=") -> str:
    return caractere * LARGURA


def campo(rotulo: str, valor: str, largura: int = 11) -> str:
    """Uma linha `rótulo valor`, com os rótulos alinhados numa coluna."""
    return f" {rotulo:<{largura}} {valor}"


def contagem(numero: int, singular: str, plural: str) -> str:
    return f"{numero} {singular if numero == 1 else plural}"


def caminho_curto(caminho: Path) -> str:
    """O caminho relativo à pasta atual quando fica dentro dela, para caber na linha."""
    try:
        return str(Path(caminho).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(caminho)


def quadro_de_erro(titulo: str, mensagem: str, pintar: Pintor) -> str:
    """Quadro com o título em vermelho e uma frase da mensagem por linha."""
    frases = [frase for frase in re.split(r"(?<=\.)\s+", mensagem.strip()) if frase]
    linhas = [faixa(), pintar(f" {titulo}", "vermelho", "negrito"), faixa(), *(f" {frase}" for frase in frases)]
    return "\n".join([*linhas, faixa()]) + "\n"


class ParserLegivel(argparse.ArgumentParser):
    """`ArgumentParser` que mostra o erro de argumento num quadro, e não na linha de uso."""

    def parse_args(self, args=None, namespace=None):
        lista = sys.argv[1:] if args is None else list(args)
        self._sem_cor = "--sem-cor" in lista
        return super().parse_args(lista, namespace)

    def error(self, message: str):
        pintar = Pintor(cores_ligadas(getattr(self, "_sem_cor", False), sys.stderr))
        texto = f"{message}. Veja as opções com --help."
        self.exit(2, quadro_de_erro("ERRO NOS ARGUMENTOS", texto, pintar))


# --- resumo de uma execução do `executar.py` ------------------------------------


def duracao(inicio: str, fim: str) -> str:
    try:
        segundos = int(
            (datetime.strptime(fim, FORMATO_DA_HORA) - datetime.strptime(inicio, FORMATO_DA_HORA)).total_seconds()
        )
    except (TypeError, ValueError):
        return "desconhecida"
    minutos, resto = divmod(segundos, 60)
    return f"{minutos} min {resto} s" if minutos else f"{resto} s"


def numero_da_tentativa(metadados: dict) -> int:
    """A tentativa inválida traz o número, e a válida vem logo depois das inválidas."""
    return metadados.get("tentativa") or metadados["tentativas_invalidas_anteriores"] + 1


def celula_parou(metadados: dict) -> bool:
    return not metadados["valida"] and numero_da_tentativa(metadados) >= validade.LIMITE_DE_INVALIDAS


def _resultado(metadados: dict, pintar: Pintor) -> list[str]:
    if metadados["valida"]:
        return [campo("Resultado", pintar("VÁLIDA", "verde", "negrito"))]
    texto = f"INVÁLIDA ({metadados['motivo_invalida']})"
    if celula_parou(metadados):
        texto += ", CÉLULA PARADA"
    linhas = [campo("Resultado", pintar(texto, "vermelho", "negrito"))]
    for indice, erro in enumerate(metadados["erros_de_sintaxe"]):
        linhas.append(campo("Sintaxe" if indice == 0 else "", pintar(erro, "vermelho")))
    return linhas


def _arquivos(metadados: dict) -> str:
    arquivos = metadados["arquivos_python_alterados"]
    if not arquivos:
        return "nenhum arquivo Python alterado"
    nomes = ", ".join(arquivos[:ARQUIVOS_MOSTRADOS])
    sobra = len(arquivos) - ARQUIVOS_MOSTRADOS
    return f"{contagem(len(arquivos), 'arquivo Python', 'arquivos Python')}: {nomes}" + (
        f" e mais {sobra}" if sobra > 0 else ""
    )


def _alerta(numero: int, singular: str, plural: str, nenhum: str, pintar: Pintor) -> str:
    """Contagem em amarelo quando há o que conferir na issue #33."""
    if not numero:
        return nenhum
    return pintar(f"{contagem(numero, singular, plural)} (conferir na #33)", "amarelo", "negrito")


def _sobras(metadados: dict, pintar: Pintor) -> list[str]:
    """As entradas novas em `/tmp` e `/var/tmp`, em amarelo quando houver."""
    apagadas = metadados.get("sobras_apagadas", [])
    fora = metadados.get("sobras_fora_da_copia", [])
    linhas = []
    if apagadas:
        texto = f"{contagem(len(apagadas), 'apagada', 'apagadas')}: {', '.join(apagadas)}"
        linhas.append(campo("Sobras", pintar(texto, "amarelo", "negrito")))
    if fora:
        texto = f"{contagem(len(fora), 'mantida', 'mantidas')} (conferir na #33): {', '.join(fora)}"
        linhas.append(campo("" if apagadas else "Sobras", pintar(texto, "amarelo", "negrito")))
    return linhas or [campo("Sobras", "nenhuma em /tmp e /var/tmp")]


def texto_da_coleta(agente: str, coleta: dict) -> str:
    texto = f"{agente}: {coleta['validas']} de {coleta['total']} válidas, "
    texto += contagem(coleta["invalidas"], "tentativa inválida", "tentativas inválidas")
    if coleta["paradas"]:
        texto += ", " + contagem(coleta["paradas"], "célula parada", "células paradas")
    return texto


def _proximo_passo(metadados: dict, coleta: dict | None, pintar: Pintor) -> list[str]:
    if celula_parou(metadados):
        aviso = [
            f"PARE. Esta execução chegou a {validade.LIMITE_DE_INVALIDAS} tentativas inválidas.",
            "A célula está parada para revisão do grupo (protocolo, Seção 19).",
            "Não rode de novo antes da decisão do grupo.",
        ]
        return [pintar(f" {linha}", "vermelho", "negrito") for linha in aviso]
    if not metadados["valida"]:
        return [pintar(" Próximo passo: rode de novo o mesmo comando.", "amarelo", "negrito")]
    linhas = [pintar(" Próximo passo: siga para a próxima execução da fila.", "verde", "negrito")]
    if coleta and coleta.get("proxima"):
        linhas.append(f" Próxima da fila: {coleta['proxima']} (o situacao_coleta.py mostra o comando).")
    return linhas


def resumo_da_execucao(metadados: dict, destino: Path, coleta: dict | None, pintar: Pintor) -> str:
    """Quadro com o resultado da tentativa, o que conferir e o próximo passo.

    `coleta` traz os contadores do agente na pasta de saída (`validas`, `total`,
    `invalidas`, `paradas` e `proxima`), ou é `None` quando a ordem dos blocos não
    está disponível.
    """
    m = metadados
    titulo = (
        f" {m['tarefa']} | condição {m['condicao']} | {m['agente']} | execução {m['execucao']}"
        f" | tentativa {numero_da_tentativa(m)}"
    )
    rede = _alerta(len(m["comandos_de_rede"]), "comando de rede", "comandos de rede", "nenhum comando de rede", pintar)
    web = _alerta(
        len(m["chamadas_de_web"]), "chamada de web", "chamadas de web", "nenhuma chamada às ferramentas de web", pintar
    )
    linhas = [faixa(), pintar(titulo, "negrito"), faixa(), *_resultado(m, pintar)]
    linhas += [
        campo("Duração", f"{duracao(m['inicio'], m['fim'])} (limite {m['limite_de_tempo_min']:g} min)"),
        campo("Arquivos", _arquivos(m)),
        campo("Rede", rede),
        campo("Web", web),
        campo("Tokens", consumo.texto_do_consumo(m.get("consumo"))),
        campo("Cota", consumo.texto_da_cota(m.get("cota"))),
        *_sobras(m, pintar),
        campo("Gravado em", caminho_curto(destino)),
    ]
    if coleta:
        linhas.append(campo("Coleta", texto_da_coleta(m["agente"], coleta)))
    linhas += [faixa("-"), *_proximo_passo(m, coleta, pintar), faixa()]
    return "\n".join(linhas)
