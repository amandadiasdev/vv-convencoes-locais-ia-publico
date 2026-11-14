"""Sessão do agente num grupo de processos próprio (protocolo, Seções 4.6 e 19).

O `executar.py` chama `rodar_sessao` no passo 6. Este módulo cuida de três coisas:

1. O limite de tempo, cobrado aqui para os dois agentes.
2. O fim da sessão, que encerra o grupo inteiro, inclusive processos que o agente
   deixou em segundo plano.
3. A interrupção (Ctrl+C, `kill` ou terminal fechado), que encerra o grupo e sai
   como `SessaoInterrompida`, para que o `executar.py` grave a tentativa inválida.
"""

import os
import signal
import subprocess
import time
from pathlib import Path


class SessaoInterrompida(KeyboardInterrupt):
    """Ctrl+C, `kill` ou terminal fechado no meio da sessão, com o código de saída do agente."""

    def __init__(self, codigo: int) -> None:
        super().__init__(codigo)
        self.codigo = codigo


def sinal_como_interrupcao(_sinal, _quadro) -> None:
    """SIGTERM e SIGHUP (terminal fechado) seguem o mesmo caminho do Ctrl+C."""
    raise KeyboardInterrupt


def rodar_sessao(
    comando: list[str], copia: Path, ambiente: dict[str, str], limite_s: float, log: Path
) -> tuple[int, str]:
    """Roda a sessão de dentro da cópia e guarda tudo que ela escreve em `log`.

    O limite de tempo é o mesmo para os dois agentes (protocolo, seção 4.6). Mesmo
    quando a ferramenta tem limite próprio, ele é cobrado aqui também, para que o
    corte não dependa de como cada CLI o implementa. A sessão roda em grupo de
    processos próprio. No fim, cortada ou não, o grupo inteiro é encerrado, de modo
    que um processo deixado em segundo plano pelo agente não continue mexendo na
    cópia durante o diff nem atravesse para a sessão seguinte. Uma interrupção sai
    como `SessaoInterrompida`, depois de encerrar o grupo.
    """
    with log.open("w") as saida:
        processo = subprocess.Popen(
            comando,
            cwd=copia,
            env=ambiente,
            stdout=saida,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            codigo = processo.wait(timeout=limite_s)
            status = "concluida" if codigo == 0 else "falha"
        except subprocess.TimeoutExpired:
            codigo, status = None, "timeout"
        except KeyboardInterrupt:
            # O grupo próprio não recebe o Ctrl+C do terminal, então sai junto aqui.
            encerrar_grupo(processo)
            raise SessaoInterrompida(processo.wait()) from None
        encerrar_grupo(processo)
    return (processo.wait() if codigo is None else codigo), status


def _grupo_vivo(grupo: int) -> bool:
    try:
        os.killpg(grupo, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def encerrar_grupo(processo: subprocess.Popen, espera_s: float = 10) -> None:
    """Encerra todos os processos do grupo da sessão, inclusive os órfãos em segundo plano.

    Com `start_new_session`, o número do grupo é o número do processo do agente, e
    ele continua valendo enquanto algum processo do grupo estiver vivo.
    """
    grupo = processo.pid
    for sinal in (signal.SIGTERM, signal.SIGKILL):
        processo.poll()
        if not _grupo_vivo(grupo):
            return
        try:
            os.killpg(grupo, sinal)
        except ProcessLookupError:
            return
        prazo = time.monotonic() + espera_s
        while time.monotonic() < prazo:
            processo.poll()
            if not _grupo_vivo(grupo):
                return
            time.sleep(0.1)
