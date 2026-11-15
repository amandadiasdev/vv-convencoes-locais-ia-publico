"""Prepara, roda e registra uma execução isolada do estudo (protocolo, seção 4).

Uso:
    python executar.py --repo R --tarefa T --condicao C --agente A --execucao E \\
        --executor P4 --enunciado ARQUIVO [--origem DIR --revisao-inicial HASH] \\
        [--agents-md ARQUIVO] [--modelo ID] [--base DIR] [--saida DIR] \\
        [--limite-min 30] [--comando "..."] [--agente-falso]

Uma execução é uma rodada de um agente numa tarefa, numa condição. As 240 passam
pelo mesmo procedimento, sempre nesta ordem:

1. confere que nenhuma pasta acima da cópia tem arquivo de instrução;
2. faz a cópia do projeto na revisão inicial, sem o histórico do git;
3. tira da cópia os arquivos de instrução que vieram do projeto;
4. na condição 3, põe o `AGENTS.md` experimental e o vínculo `CLAUDE.md`;
5. transforma a cópia num repositório com um commit só, base do diff;
6. confere a configuração global do agente e roda a sessão;
7. tira o diff contra o commit do passo 5 e classifica a tentativa (seção 19);
8. grava os seis arquivos da tentativa válida em `dados/brutos/<...>/`, e os da
   inválida em `dados/brutos/tentativas-invalidas/<...>/tentativa-<n>/`;
9. apaga a pasta de trabalho da execução, com a cópia (seção 4.7 do protocolo),
   e o que a sessão deixou citado em `/tmp` e `/var/tmp` (seção 21).

Qualquer instrução que sobre de outro lugar entra no prompt do agente e contamina
a medida: por isso os passos 1, 4 e 6 cancelam a execução quando encontram algo, e
o resultado das três conferências vai para o `contexto.txt`. Antes do passo 1, com
agente de verdade, o script também cancela a execução quando o terminal de quem
roda tem variável `CLAUDE*` ou `ANTHROPIC*`, que mudaria a sessão do Claude Code.

Dado bruto é imutável: o script se recusa a gravar numa pasta de saída que já
existe, em vez de sobrescrever. Ele também se recusa a começar a sessão de uma
execução que já tem três tentativas inválidas, porque a célula está parada para
revisão do grupo (protocolo, seção 19).
"""

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import validade

CONDICOES = ("1", "2", "3")
AGENTES = ("antigravity", "claude-code")
# Papéis de quem roda sessões (README, "Divisão do trabalho"). A execução registra
# o papel, nunca o nome da pessoa.
EXECUTORES = ("P4", "P5", "P6")

# Arquivos e pastas que os dois agentes leem sozinhos como ordem.
ARQUIVOS_DE_INSTRUCAO = ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md")
PASTAS_DE_INSTRUCAO = (".claude", ".agents", ".gemini")
# O que se procura em cada pasta acima da cópia, que os agentes também varrem.
HERANCA = (*ARQUIVOS_DE_INSTRUCAO, ".agents", ".claude/CLAUDE.md", ".gemini/GEMINI.md")

BASE_PADRAO = Path("/var/tmp/vv-execucoes")
SAIDA_PADRAO = Path("dados/brutos")
LIMITE_PADRAO_MIN = 30.0

ARQUIVOS_DA_EXECUCAO = (
    "metadados.json",
    "enunciado.txt",
    "contexto.txt",
    "saida-agente.log",
    "mudancas.diff",
    "comandos.log",
)

# Ferramentas de busca e de leitura de páginas, desligadas nas três condições
# (protocolo, seção 4.4). Uma busca levaria o agente ao repositório no GitHub, com
# a solução pronta, e a condição 1 deixaria de ser "sem acesso ao repositório".
FERRAMENTAS_DE_WEB = {
    "claude-code": ["WebFetch", "WebSearch"],
    "antigravity": ["search_web", "read_url_content", "open_browser_url", "read_browser_page", "browser_subagent"],
}
# Ferramentas de web que a CLI não deixa desligar. No Antigravity CLI 1.5.8 nenhuma
# opção, chave de configuração ou regra de permissão desliga o `search_web`
# (canário de 14/11/2026, protocolo, seção 4.1). A busca fica ligada só nele, como
# a seção 4.4 prevê, e cada chamada vai para `chamadas_de_web` nos metadados, para
# a issue #33 relatar.
WEB_SEM_BLOQUEIO = {"claude-code": [], "antigravity": ["search_web"]}
# Regras de permissão do Antigravity que negam a leitura de páginas (`read_url`) e
# o navegador (`execute_url`), passadas só para a sessão com `--settings`.
REGRAS_DE_WEB_ANTIGRAVITY = {"permissions": {"deny": ["read_url(*)", "execute_url(*)"]}}
# Como cada CLI desliga as ferramentas de web. `None` faz o script se recusar a
# rodar o agente: ele não finge bloquear o que não sabe bloquear.
BLOQUEIO_DE_WEB: dict[str, list[str] | None] = {
    "claude-code": ["--disallowedTools", " ".join(FERRAMENTAS_DE_WEB["claude-code"])],
    "antigravity": ["--settings", json.dumps(REGRAS_DE_WEB_ANTIGRAVITY, separators=(",", ":"))],
}
COMANDO_DE_VERSAO = {"claude-code": ["claude", "--version"], "antigravity": ["agy", "--version"]}

# Modo de permissão das sessões reais, decidido em 14/11/2026 (protocolo, seções 4.1
# e 4.2): tudo liberado nos dois agentes. No modo não interativo ninguém responde a
# um pedido de permissão, e uma regra diferente em cada agente daria a um deles
# liberdades que o outro não tem. As regras de negação de `--disallowedTools` e de
# `--settings` continuam valendo nesse modo.
OPCOES_DE_PERMISSAO = {
    "claude-code": ["--dangerously-skip-permissions"],
    "antigravity": ["--dangerously-skip-permissions"],
}

# Variáveis do terminal de quem roda que mudam a sessão do Claude Code. Um terminal
# aberto de dentro do Claude Code traz `CLAUDE_EFFORT`, `ANTHROPIC_BASE_URL` e várias
# `CLAUDE_CODE_*`, e o ambiente da sessão parte do ambiente de quem roda.
PREFIXOS_PROIBIDOS_NO_TERMINAL = ("CLAUDE", "ANTHROPIC")

# Desligar as ferramentas não impede o uso da internet pelo terminal. O que casar
# aqui vira uma marca na execução, para a issue #33 conferir à mão; não é veredito.
PADRAO_DE_REDE = re.compile(
    r"\b(curl|wget|ssh|scp|sftp|rsync|nc|telnet|ftp)\b"
    r"|\bgit\s+(clone|fetch|pull|remote|ls-remote)\b"
    r"|\b(pip|pip3|uv|uvx|npm|npx|yarn|pnpm|poetry|conda|gh)\b"
    r"|https?://|github\.com",
    re.IGNORECASE,
)

# Pastas temporárias da máquina, fora da cópia, onde o agente costuma deixar
# ambientes Python e scripts de teste. O que a sessão deixar ali e citar nos
# próprios comandos é apagado no fim, para que a sessão seguinte não encontre
# nada pronto (piloto, #27). Os caches derivados saem mesmo sem citação.
PASTAS_TEMPORARIAS = (Path("/tmp"), Path("/var/tmp"))
CACHES_DERIVADOS = frozenset({"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"})

# O git do experimento roda sem a configuração pessoal de quem executa: um
# `init.templateDir` instalaria ganchos na cópia e um `core.excludesFile` deixaria
# arquivos do agente fora do diff.
AMBIENTE_GIT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}

# Agente falso do passo 10: cria um arquivo Python na cópia, escreve uma saída no
# formato JSON da ferramenta e termina. Serve para testar preparação, diff e
# gravação sem gastar cota.
FONTE_DO_AGENTE_FALSO = """
import json, pathlib
pathlib.Path("contribuicao_do_agente.py").write_text("def soma(a, b):\\n    return a + b\\n")
print(json.dumps({"type": "system", "subtype": "init", "model": "agente-falso-1.0"}))
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "name": "Bash", "input": {"command": "ls -la"}}]}}))
print(json.dumps({"type": "result", "is_error": False}))
"""


class ErroDeIsolamento(RuntimeError):
    """A execução não pode continuar sem contaminar a medida."""


class CelulaParada(ErroDeIsolamento):
    """A execução chegou ao limite de tentativas inválidas da seção 19."""


def agora() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _existe(caminho: Path) -> bool:
    """Vale também para vínculo quebrado, que ainda assim é um arquivo de instrução."""
    return caminho.exists() or caminho.is_symlink()


def _git_bytes(*args: str, cwd: Path | None = None) -> bytes:
    """Saída do git em bytes, sem decodificar: um arquivo fora do UTF-8 passa intacto."""
    comando = ["git", *args]
    processo = subprocess.run(
        comando,
        check=False,
        cwd=cwd,
        env={**os.environ, **AMBIENTE_GIT},
        capture_output=True,
    )
    if processo.returncode != 0:
        erro = processo.stderr.decode("utf-8", errors="replace").strip()[-500:]
        raise RuntimeError(f"`{shlex.join(comando)}` falhou ({processo.returncode}): {erro}")
    return processo.stdout


def _git(*args: str, cwd: Path | None = None) -> str:
    return _git_bytes(*args, cwd=cwd).decode("utf-8", errors="replace")


# --- passo 1: pastas acima da cópia ------------------------------------------


def heranca_acima(copia: Path) -> list[str]:
    """Arquivos de instrução nas pastas acima da cópia, que o agente leria sozinho."""
    achados = []
    pasta = copia.resolve().parent
    while True:
        achados += [str(pasta / nome) for nome in HERANCA if _existe(pasta / nome)]
        if pasta == pasta.parent:
            return achados
        pasta = pasta.parent


# --- passo 2: cópia sem histórico --------------------------------------------


def preparar_copia(origem: str, revisao: str, copia: Path) -> None:
    """Cópia do projeto na revisão inicial, sem o histórico do git.

    O histórico sai porque um clone comum guarda todos os commits, inclusive o
    commit original da tarefa, que é a resposta humana: `git log --all` entregaria
    a solução ao agente. Não se usa `git archive`, porque o `export-subst` do
    `.gitattributes` do repositório A reescreveria um arquivo e faria a cópia
    deixar de ser igual ao commit.
    """
    temporaria = copia.with_name(copia.name + ".tmp")
    _git("clone", "--quiet", origem, str(temporaria))
    _git("checkout", "--quiet", "--detach", revisao, cwd=temporaria)
    shutil.rmtree(temporaria / ".git")
    temporaria.rename(copia)


# --- passo 3: arquivos de instrução do próprio projeto ------------------------


def limpar_arquivos_de_instrucao(copia: Path) -> list[str]:
    """Tira da cópia os arquivos de instrução do projeto e devolve o que saiu."""
    removidos = []
    for caminho in sorted(copia.rglob("*")):
        if ".git" in caminho.parts or not _existe(caminho):
            continue  # o `not _existe` pega o que já saiu junto com uma pasta removida
        if caminho.is_dir() and caminho.name in PASTAS_DE_INSTRUCAO:
            shutil.rmtree(caminho)
        elif caminho.name in ARQUIVOS_DE_INSTRUCAO:
            caminho.unlink()
        else:
            continue
        removidos.append(caminho.relative_to(copia).as_posix())
    return removidos


# --- passo 4: AGENTS.md da condição 3 ----------------------------------------


def instalar_agents_md(copia: Path, origem_md: Path) -> str:
    """Põe o `AGENTS.md` e o vínculo `CLAUDE.md -> AGENTS.md`, e devolve o sha256.

    O vínculo faz o Claude Code, que procura `CLAUDE.md`, receber o mesmo texto que
    o Antigravity lê no `AGENTS.md`. Com o `CLAUDE.md` presente, o conteúdo entra
    uma vez só.
    """
    shutil.copyfile(origem_md, copia / "AGENTS.md")
    (copia / "CLAUDE.md").symlink_to("AGENTS.md")
    return hashlib.sha256((copia / "AGENTS.md").read_bytes()).hexdigest()


def sobras_de_agents_md(copia: Path) -> list[str]:
    return [nome for nome in ("AGENTS.md", "CLAUDE.md") if _existe(copia / nome)]


# --- passo 5: repositório com um commit só ------------------------------------


def commit_inicial(copia: Path) -> str:
    """Primeiro e único commit da cópia, contra o qual o diff do passo 7 é tirado.

    O `AGENTS.md` e o `CLAUDE.md` entram aqui, e por isso não aparecem no diff como
    se o agente os tivesse escrito. O `--allow-empty` faz o mesmo comando funcionar
    na pasta vazia da condição 1.
    """
    _git("init", "-q", cwd=copia)
    _git("add", "-A", cwd=copia)
    _git(
        "-c",
        "user.name=experimento",
        "-c",
        "user.email=experimento@local",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "revisão inicial",
        cwd=copia,
    )
    return _git("rev-parse", "HEAD", cwd=copia).strip()


# --- passo 6: configuração global e sessão ------------------------------------


CREDENCIAL_ANTIGRAVITY = Path(".gemini") / "antigravity-cli" / "antigravity-oauth-token"


def credencial_antigravity_padrao() -> Path | None:
    """Arquivo do login do Antigravity na pasta pessoal de quem roda, se existir.

    Sem chaveiro do sistema (no WSL, por exemplo), o `agy` guarda o login nesse
    arquivo, e não no chaveiro, e a sessão com `HOME` vazio pede login de novo
    (piloto, #27).
    """
    caminho = Path.home() / CREDENCIAL_ANTIGRAVITY
    return caminho if caminho.is_file() else None


def ambiente_da_sessao(
    agente: str,
    trabalho: Path,
    config_claude: Path | None,
    home_vazio: Path | None,
    credencial_antigravity: Path | None = None,
) -> dict[str, str]:
    """Ambiente que neutraliza a configuração global do usuário na sessão.

    No Claude Code, a configuração global sai por uma pasta limpa em
    `CLAUDE_CONFIG_DIR`, e a memória entre sessões, por
    `CLAUDE_CODE_DISABLE_AUTO_MEMORY`. No Antigravity, as regras de `~/.gemini/` se
    somam em vez de se substituírem, então a sessão roda com `HOME` numa pasta
    vazia. Essa pasta é nova a cada execução: o Antigravity grava nela o próprio
    estado (`brain/`, `knowledge/`, `conversations/`), e uma pasta compartilhada
    levaria a memória de uma execução para a seguinte (protocolo, seção 4.7). Quando
    o login fica num arquivo, só esse arquivo entra na pasta (seção 21).
    """
    ambiente = dict(os.environ)
    # Pasta temporária própria, dentro da pasta de trabalho, que é apagada no fim:
    # o que o agente e as ferramentas dele gravam no temporário padrão não passa
    # para a sessão seguinte (piloto, #27).
    temporaria = trabalho / "tmp"
    temporaria.mkdir(parents=True, exist_ok=True)
    for nome in ("TMPDIR", "TMP", "TEMP"):
        ambiente[nome] = str(temporaria)
    if agente == "claude-code":
        config = config_claude or (trabalho / "config-claude")
        config.mkdir(parents=True, exist_ok=True)
        ambiente["CLAUDE_CONFIG_DIR"] = str(config)
        ambiente["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
        # A versão fica a mesma durante a coleta (protocolo, seção 4.2).
        ambiente["DISABLE_AUTOUPDATER"] = "1"
    else:
        home = home_vazio or (trabalho / "home")
        home.mkdir(parents=True, exist_ok=True)
        ambiente["HOME"] = str(home)
        if credencial_antigravity:
            destino = home / CREDENCIAL_ANTIGRAVITY
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(credencial_antigravity, destino)
            destino.chmod(0o600)
    return ambiente


def variaveis_do_terminal(ambiente: Mapping[str, str]) -> list[str]:
    """Nomes, sem os valores, das variáveis `CLAUDE*` e `ANTHROPIC*` de um ambiente."""
    return sorted(nome for nome in ambiente if nome.upper().startswith(PREFIXOS_PROIBIDOS_NO_TERMINAL))


def conferir_terminal(de_mentira: bool) -> list[str]:
    """Linhas do `contexto.txt` sobre o terminal de quem roda. Cancela se houver sobra.

    Com agente de mentira, a conferência só registra os nomes: os testes rodam de
    qualquer terminal, inclusive de dentro do Claude Code.
    """
    nomes = variaveis_do_terminal(os.environ)
    if not nomes:
        return ["  nenhuma"]
    if de_mentira:
        return [f"  ignoradas (agente de mentira): {', '.join(nomes)}"]
    raise ErroDeIsolamento(
        f"o terminal de quem roda tem variáveis que mudam a sessão: {', '.join(nomes)}. "
        "Abra um terminal comum, fora do Claude Code, e confira que "
        "`env | grep -E '^(ANTHROPIC|CLAUDE)'` sai vazio."
    )


def caminhos_globais(agente: str, ambiente: dict[str, str]) -> list[Path]:
    """Lugares de regra global que a sessão leria, resolvidos no ambiente dela."""
    if agente == "antigravity":
        gemini = Path(ambiente["HOME"]) / ".gemini"
        return [
            gemini / "AGENTS.md",
            gemini / "GEMINI.md",
            gemini / "config/AGENTS.md",
            gemini / "config/GEMINI.md",
            gemini / "config/rules",
            gemini / "antigravity-cli/rules",
        ]
    config = Path(ambiente["CLAUDE_CONFIG_DIR"])
    return [config / nome for nome in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "settings.json")]


def memoria_entre_sessoes(agente: str, ambiente: dict[str, str]) -> list[Path]:
    """Lugares onde o agente guarda estado de uma sessão para a seguinte.

    Qualquer coisa nesses lugares antes da sessão é memória de outra execução. Com
    as pastas novas por execução eles nascem vazios; a conferência pega o caso de
    `--home-vazio` ou `--config-claude` apontando para uma pasta já usada.
    """
    if agente == "antigravity":
        cli = Path(ambiente["HOME"]) / ".gemini" / "antigravity-cli"
        return [cli / nome for nome in ("brain", "knowledge", "conversations", "history.jsonl")]
    return [Path(ambiente["CLAUDE_CONFIG_DIR"]) / "projects"]


def conferir_configuracao_global(agente: str, ambiente: dict[str, str]) -> list[str]:
    """Uma linha por lugar de regra global ou de memória: `ausente` ou `PROBLEMA`."""
    linhas = []
    for caminho in caminhos_globais(agente, ambiente):
        if caminho.is_dir():
            regras = sorted(caminho.glob("*.md"))
            linhas += [f"PROBLEMA: {regra}" for regra in regras] or [f"ausente (pasta sem .md): {caminho}"]
        elif _existe(caminho):
            linhas.append(f"PROBLEMA: {caminho}")
        else:
            linhas.append(f"ausente: {caminho}")
    for caminho in memoria_entre_sessoes(agente, ambiente):
        if (caminho.is_dir() and any(caminho.iterdir())) or caminho.is_file():
            linhas.append(f"PROBLEMA (memória de outra sessão): {caminho}")
        else:
            linhas.append(f"ausente (memória): {caminho}")
    return linhas


ESFORCO_DO_CLAUDE_CODE = "medium"


def montar_comando(
    agente: str, enunciado: str, modelo: str, limite_min: float, bloqueio: list[str], extra: list[str]
) -> list[str]:
    """Linha de comando da sessão, nos termos das seções 4.1 e 4.2 do protocolo."""
    if agente == "claude-code":
        base = [
            "claude",
            "-p",
            enunciado,
            "--model",
            modelo,
            # Esforço fixado em médio em toda a coleta (Seção 4.2 do protocolo),
            # para que o padrão da versão instalada não mude a sessão.
            "--effort",
            ESFORCO_DO_CLAUDE_CODE,
            "--output-format",
            "stream-json",
            "--verbose",
            "--no-session-persistence",
            *OPCOES_DE_PERMISSAO["claude-code"],
        ]
    else:
        base = [
            "agy",
            "-p",
            enunciado,
            "--model",
            modelo,
            # `stream-json`, e não `json`: o `json` traz só a resposta final, e o
            # `stream-json` traz cada chamada de ferramenta com argumentos e saída,
            # que é o trace de execução da sessão.
            "--output-format",
            "stream-json",
            "--print-timeout",
            f"{limite_min:g}m",
            *OPCOES_DE_PERMISSAO["antigravity"],
        ]
    return [*base, *bloqueio, *extra]


def versao_da_cli(comando: list[str] | None, ambiente: dict[str, str]) -> str:
    if not comando:
        return "n/a"
    try:
        processo = subprocess.run(comando, check=False, env=ambiente, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as erro:
        return f"n/a ({erro})"
    return processo.stdout.strip() or processo.stderr.strip() or "n/a"


def rodar_sessao(
    comando: list[str], copia: Path, ambiente: dict[str, str], limite_s: float, log: Path
) -> tuple[int, str]:
    """Roda a sessão de dentro da cópia e guarda tudo que ela escreve em `log`.

    O limite de tempo é o mesmo para os dois agentes (protocolo, seção 4.6). Mesmo
    quando a ferramenta tem limite próprio, ele é cobrado aqui também, para que o
    corte não dependa de como cada CLI o implementa. A sessão roda em grupo de
    processos próprio, de modo que o corte leve junto os processos que o agente
    tiver aberto, que de outro modo continuariam mexendo na cópia durante o diff.
    O grupo é encerrado também no fim normal: um processo que o agente deixou em
    segundo plano (`comando &`) sobreviveria à sessão (piloto, #27).
    """
    with log.open("w") as saida:
        processo = subprocess.Popen(
            comando,
            cwd=copia,
            env=ambiente,
            # Sem a entrada do terminal: um pedido de login ou de confirmação falha
            # na hora, em vez de esperar uma resposta que nunca vem (piloto, #27).
            stdin=subprocess.DEVNULL,
            stdout=saida,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            codigo = processo.wait(timeout=limite_s)
        except subprocess.TimeoutExpired:
            _encerrar_grupo(processo)
            return processo.wait(), "timeout"
        except KeyboardInterrupt:
            # O grupo próprio não recebe o Ctrl+C do terminal, então sai junto aqui.
            _encerrar_grupo(processo)
            raise
        _encerrar_grupo(processo)
    return codigo, "concluida" if codigo == 0 else "falha"


def _encerrar_grupo(processo: subprocess.Popen, espera: float = 10) -> None:
    """Encerra o grupo de processos da sessão, com SIGTERM e depois SIGKILL.

    Com `start_new_session`, o número do grupo é o do processo que o abriu, e ele
    continua valendo depois que esse processo termina, enquanto houver outro no
    grupo. Por isso o grupo é procurado pelo número, e não pelo `getpgid`.
    """
    grupo = processo.pid
    for sinal in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(grupo, sinal)
        except (ProcessLookupError, PermissionError):
            return
        prazo = time.monotonic() + espera
        while time.monotonic() < prazo:
            processo.poll()
            try:
                os.killpg(grupo, 0)
            except (ProcessLookupError, PermissionError):
                return
            time.sleep(0.1)


# --- passo 9: sobras fora da cópia --------------------------------------------


def entradas_temporarias(pastas: tuple[Path, ...] | None = None) -> set[Path]:
    """Entradas de primeiro nível das pastas temporárias da máquina."""
    achadas: set[Path] = set()
    for pasta in pastas or PASTAS_TEMPORARIAS:
        try:
            achadas |= set(pasta.iterdir())
        except OSError:
            continue
    return achadas


def _citada(entrada: Path, texto: str) -> bool:
    """A entrada aparece num comando do agente, e não só como começo de outro nome."""
    return re.search(re.escape(str(entrada)) + r"(?![\w.-])", texto) is not None


def limpar_sobras(
    antes: set[Path], comandos: list[str], base: Path, pastas: tuple[Path, ...] | None = None
) -> tuple[list[str], list[str]]:
    """Apaga o que a sessão deixou nas pastas temporárias e devolve (apagadas, mantidas).

    Só sai o que é novo, comparado com `antes`, e que o agente citou nos comandos,
    além dos caches derivados. O resto fica e é registrado: pode ser de outro
    programa da máquina, e quem executa confere à mão.
    """
    base = base.resolve()
    apagadas, mantidas = [], []
    texto = "\n".join(comandos)
    for entrada in sorted(entradas_temporarias(pastas) - antes):
        resolvida = entrada.resolve()
        if resolvida == base or base.is_relative_to(resolvida):
            continue  # a base das execuções, que tem a própria limpeza
        if entrada.name in CACHES_DERIVADOS or _citada(entrada, texto):
            if entrada.is_dir() and not entrada.is_symlink():
                shutil.rmtree(entrada, ignore_errors=True)
            else:
                entrada.unlink(missing_ok=True)
            apagadas.append(str(entrada))
        else:
            mantidas.append(str(entrada))
    return apagadas, mantidas


# --- passo 7: diff ------------------------------------------------------------


def coletar_diff(copia: Path, commit: str) -> bytes:
    """Diff da cópia contra o commit inicial, com arquivos novos, alterados e apagados.

    Comparar com o commit do passo 5, e não com o índice, faz o diff pegar também as
    mudanças que o próprio agente tiver commitado. O diff fica em bytes do começo ao
    fim: lido como texto, um arquivo fora do UTF-8 sairia corrompido, e o `git apply`
    da verificação refaria uma cópia diferente da original (piloto, #27).
    """
    _git("add", "-A", cwd=copia)
    return _git_bytes("diff", "--cached", "--binary", "--no-color", commit, cwd=copia)


def arquivos_acrescentados_ou_modificados(copia: Path, commit: str) -> list[str]:
    """Caminhos que o diff acrescenta ou modifica, sem os apagados.

    Roda depois de `coletar_diff`, que já pôs tudo no índice. O `--no-renames` faz
    um arquivo renomeado aparecer como apagado e acrescentado, e o nome novo conta.
    """
    saida = _git("diff", "--cached", "--name-only", "-z", "--no-renames", "--diff-filter=AM", commit, cwd=copia)
    return [nome for nome in saida.split("\0") if nome]


# --- passos 8 e 9: saída da execução ------------------------------------------


def _objetos_json(bruto: str) -> list:
    """Objetos do log, seja um objeto só (Antigravity) ou um por linha (Claude Code)."""
    try:
        return [json.loads(bruto)]
    except json.JSONDecodeError:
        pass
    objetos = []
    for linha in bruto.splitlines():
        linha = linha.strip()
        if not linha.startswith(("{", "[")):
            continue
        try:
            objetos.append(json.loads(linha))
        except json.JSONDecodeError:
            continue
    return objetos


def _procurar(no, chave: str, achados: list) -> list:
    if isinstance(no, dict):
        valor = no.get(chave)
        if isinstance(valor, str) and valor.strip():
            achados.append(valor)
        for filho in no.values():
            _procurar(filho, chave, achados)
    elif isinstance(no, list):
        for filho in no:
            _procurar(filho, chave, achados)
    return achados


# Chaves que guardam a linha de comando: `command` no Claude Code e `CommandLine`
# na ferramenta `run_command` do Antigravity (trace do canário de 14/11/2026).
CHAVES_DE_COMANDO = ("command", "CommandLine")


def _passo_em_andamento(objeto) -> bool:
    """Evento do Antigravity que anuncia uma ferramenta antes de ela terminar.

    No `stream-json` do Antigravity, cada chamada aparece duas vezes, com estado
    `ACTIVE` e depois `DONE` ou `ERROR`. Contar as duas duplicaria cada comando.
    """
    return isinstance(objeto, dict) and (objeto.get("step_update") or {}).get("state") == "ACTIVE"


def comandos_do_log(bruto: str) -> list[str]:
    """Comandos de terminal que o agente rodou, tirados da saída JSON da ferramenta.

    A busca é pelas chaves de `CHAVES_DE_COMANDO` em qualquer profundidade, e não
    pelo formato de um agente só, porque as duas CLIs nomeiam a ferramenta de
    terminal de jeitos diferentes. Em troca, pode trazer alguma chave que não seja
    comando: o `comandos.log` serve para auditoria, não para contagem.
    """
    achados: list[str] = []
    for objeto in _objetos_json(bruto):
        if _passo_em_andamento(objeto):
            continue
        for chave in CHAVES_DE_COMANDO:
            _procurar(objeto, chave, achados)
    return achados


def chamadas_de_web(bruto: str, agente: str) -> list[str]:
    """Chamadas às ferramentas de web do agente, uma por linha, com os argumentos.

    No Claude Code, elas não deveriam aparecer, porque saem com `--disallowedTools`.
    No Antigravity, o `search_web` não tem como ser desligado (seção 4.4), e esta
    lista é o registro de cada busca feita, para a issue #33.
    """
    nomes = set(FERRAMENTAS_DE_WEB[agente])
    chamadas = []

    def visitar(no) -> None:
        if isinstance(no, dict):
            if no.get("type") == "tool_use" and no.get("name") in nomes:
                chamadas.append(f"{no['name']} {json.dumps(no.get('input'), ensure_ascii=False)}")
            passo = no.get("step_update")
            if isinstance(passo, dict) and passo.get("tool_name") in nomes and passo.get("state") != "ACTIVE":
                parametros = (passo.get("tool_info") or {}).get("parameters")
                chamadas.append(f"{passo['tool_name']} {json.dumps(parametros, ensure_ascii=False)}")
            for filho in no.values():
                visitar(filho)
        elif isinstance(no, list):
            for filho in no:
                visitar(filho)

    for objeto in _objetos_json(bruto):
        visitar(objeto)
    return chamadas


def modelo_do_log(bruto: str) -> str | None:
    """Identificador do modelo, quando a ferramenta o informa na saída.

    Os dois `stream-json` trazem o modelo no evento inicial. A saída `json` antiga
    do Antigravity não trazia; nela o modelo só vinha da chamada.
    """
    for objeto in _objetos_json(bruto):
        achados = _procurar(objeto, "model", [])
        if achados:
            return achados[0]
    return None


def linha_do_comando(comando: str) -> str:
    """O comando numa linha só do `comandos.log`, sem perder nada.

    Um comando de uma linha vai como está. Um comando com quebra de linha, como
    `python3 -c "..."` com várias linhas, vai como string JSON, entre aspas e com
    `\\n`; o mesmo vale para um comando que já começa com aspas, para que a regra
    de leitura não tenha exceção: linha que começa com `"` é JSON. Antes, cada
    linha do comando virava uma linha do arquivo, e o arquivo deixava de ter um
    comando por linha (piloto, #27).
    """
    comando = comando.rstrip("\n")
    if "\n" in comando or "\r" in comando or comando.startswith('"'):
        return json.dumps(comando, ensure_ascii=False)
    return comando


def ler_comandos(texto: str) -> list[str]:
    """Os comandos de um `comandos.log`, desfazendo a regra de `linha_do_comando`."""
    return [json.loads(linha) if linha.startswith('"') else linha for linha in texto.splitlines()]


def _nomes(valor) -> list[str]:
    """Nomes de uma lista do evento inicial, que traz textos ou objetos com `name`."""
    if not isinstance(valor, list):
        return []
    nomes = [item.get("name") if isinstance(item, dict) else item for item in valor]
    return [str(nome) for nome in nomes if nome]


def inicio_da_sessao(bruto: str) -> dict[str, list[str]]:
    """Ferramentas, skills, plugins e servidores MCP que a sessão anunciou no início.

    O Claude Code abre o `stream-json` com `{"type": "system", "subtype": "init"}`,
    e o Antigravity, com `{"event": "init", "init": {...}}`. Os dois trazem a lista
    `tools`; o Claude Code traz também `skills`, `plugins` e `mcp_servers`. Devolve
    só as listas que vieram, e um dicionário vazio quando não há evento inicial.
    """
    for objeto in _objetos_json(bruto):
        if not isinstance(objeto, dict):
            continue
        if objeto.get("type") == "system" and objeto.get("subtype") == "init":
            inicio = objeto
        elif objeto.get("event") == "init" and isinstance(objeto.get("init"), dict):
            inicio = objeto["init"]
        else:
            continue
        chaves = {"ferramentas": "tools", "skills": "skills", "plugins": "plugins", "servidores_mcp": "mcp_servers"}
        return {nome: _nomes(inicio[chave]) for nome, chave in chaves.items() if chave in inicio}
    return {}


def registro_de_ferramentas(inicio: dict[str, list[str]], declaradas: list[str] | None, desligadas: list[str]) -> dict:
    """Campo `ferramentas` dos metadados.

    `habilitadas` é a lista que a própria sessão anunciou, sem as ferramentas de web
    desligadas por regra de permissão (o Antigravity as anuncia mesmo negadas).
    Sem evento inicial, como no agente de mentira, vale o que foi declarado na
    chamada ou `padrao-da-cli`. Antes, o campo trazia sempre `padrao-da-cli`, e a
    lista real só aparecia no `saida-agente.log` (piloto, #27).
    """
    anunciadas = inicio.get("ferramentas")
    if anunciadas:
        registro = {
            "habilitadas": [nome for nome in anunciadas if nome not in desligadas],
            "fonte": "evento inicial do trace, sem as desligadas",
        }
    else:
        registro = {"habilitadas": declaradas or ["padrao-da-cli"], "fonte": "declaradas na chamada"}
    registro["desabilitadas"] = desligadas
    for nome in ("skills", "plugins", "servidores_mcp"):
        if nome in inicio:
            registro[nome] = inicio[nome]
    return registro


def comandos_de_rede(comandos: list[str]) -> list[str]:
    return [comando for comando in comandos if PADRAO_DE_REDE.search(comando)]


def gravar(
    saida: Path, metadados: dict, enunciado: str, contexto: list[str], log: str, diff: bytes, comandos: list[str]
) -> None:
    """Grava os seis arquivos da execução. Falha se a pasta já existe."""
    saida.mkdir(parents=True)
    (saida / "metadados.json").write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n")
    (saida / "enunciado.txt").write_text(enunciado)
    (saida / "contexto.txt").write_text("\n".join(contexto) + "\n")
    (saida / "saida-agente.log").write_text(log)
    (saida / "mudancas.diff").write_bytes(diff)
    (saida / "comandos.log").write_text("".join(linha_do_comando(comando) + "\n" for comando in comandos))


# --- a execução inteira -------------------------------------------------------


def caminho_da_celula(raiz: Path, args: argparse.Namespace) -> Path:
    return raiz / args.repo / args.tarefa / args.condicao / args.agente / args.execucao


def executar(args: argparse.Namespace) -> dict:
    """Os dez passos de uma execução, na ordem. Devolve os metadados gravados.

    No fim, a pasta de trabalho da execução (cópia, `HOME` ou configuração do
    agente e log) é apagada, tenha a execução dado certo ou não. O agente sai da
    própria cópia sem pedir licença (canário de 14/11/2026), e uma cópia esquecida
    na base deixaria o projeto, o `AGENTS.md` e as soluções de outras execuções ao
    alcance das sessões seguintes, inclusive as da condição 1 (protocolo, seção
    4.7). O dado bruto fica em `dados/brutos/`, e a verificação automática refaz a
    cópia a partir do `mudancas.diff` (seção 12.1).
    """
    trabalho = caminho_da_celula(args.base, args)
    copia = trabalho / "copia"
    saida = caminho_da_celula(args.saida, args)
    invalidas = caminho_da_celula(args.saida / validade.PASTA_DAS_INVALIDAS, args)
    if saida.exists():
        raise ErroDeIsolamento(f"a pasta de saída já existe, e dado bruto não se corrige no lugar: {saida}")
    if validade.celula_parada(invalidas):
        raise CelulaParada(
            f"a execução já tem {validade.LIMITE_DE_INVALIDAS} tentativas inválidas em {invalidas}. "
            "A célula está parada para revisão do grupo (protocolo, seção 19), "
            "e a coleta dela só volta depois da decisão registrada no protocolo."
        )
    if trabalho.exists():
        raise ErroDeIsolamento(f"a pasta da cópia já existe e não se reaproveita: {copia}")

    try:
        metadados, destino = _executar_numa_pasta_nova(args, trabalho, copia, saida, invalidas)
    finally:
        if not args.manter_copia:
            shutil.rmtree(trabalho, ignore_errors=True)
    if not args.manter_copia:
        metadados["copia_removida"] = not _existe(trabalho)
        (destino / "metadados.json").write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n")
    print(validade.mensagem_final(metadados, destino), file=sys.stderr)
    return metadados


def _preparar_passos_1_a_5(args: argparse.Namespace, trabalho: Path, copia: Path) -> tuple[list[str], str, str | None]:
    """Passos 1 a 5 da execução. Devolve as linhas do contexto, o commit e o sha256."""
    achados = heranca_acima(copia)
    contexto = ["", "[passo 1] arquivos de instrução nas pastas acima da cópia:"]
    contexto += [f"  PROBLEMA: {achado}" for achado in achados] or ["  nenhum"]
    if achados:
        raise ErroDeIsolamento(
            f"há arquivo de instrução acima da cópia, e o agente o leria: {achados}. "
            "Escolha um --base fora de qualquer pasta com arquivo de instrução."
        )

    copia.parent.mkdir(parents=True, exist_ok=True)
    if args.condicao == "1":
        copia.mkdir()
        contexto += ["", "[passo 2] condição 1: cópia vazia, sem projeto"]
    else:
        preparar_copia(args.origem, args.revisao_inicial, copia)
        contexto += ["", f"[passo 2] cópia de {args.origem} na revisão {args.revisao_inicial}, sem histórico"]

    removidos = limpar_arquivos_de_instrucao(copia)
    contexto += ["", "[passo 3] arquivos de instrução removidos da cópia:"]
    contexto += [f"  {removido}" for removido in removidos] or ["  nenhum"]

    linhas, sha_agents_md = _passo_4(args, copia)
    contexto += linhas

    commit = commit_inicial(copia)
    (trabalho / "commit-inicial.txt").write_text(commit + "\n")
    contexto += ["", f"[passo 5] commit inicial da cópia: {commit}"]
    return contexto, commit, sha_agents_md


def _passo_4(args: argparse.Namespace, copia: Path) -> tuple[list[str], str | None]:
    contexto = ["", "[passo 4] AGENTS.md e vínculo CLAUDE.md:"]
    if args.condicao == "3":
        sha_agents_md = instalar_agents_md(copia, args.agents_md)
        contexto += [f"  AGENTS.md de {args.agents_md}", f"  sha256: {sha_agents_md}", "  CLAUDE.md -> AGENTS.md"]
        return contexto, sha_agents_md
    sobras = sobras_de_agents_md(copia)
    contexto += [f"  PROBLEMA: {sobra}" for sobra in sobras] or [f"  ausentes, como a condição {args.condicao} exige"]
    if sobras:
        raise ErroDeIsolamento(f"a condição {args.condicao} não pode ter {sobras} na cópia")
    return contexto, None


def _comando_da_sessao(args: argparse.Namespace, enunciado: str, bloqueio: list[str]) -> list[str]:
    if args.comando:
        return [parte.replace("{enunciado}", enunciado) for parte in shlex.split(args.comando)]
    if args.agente_falso:
        return [sys.executable, "-c", FONTE_DO_AGENTE_FALSO]
    return montar_comando(args.agente, enunciado, args.modelo, args.limite_min, bloqueio, args.extra)


def _registro_de_web(agente: str, bloqueio: list[str], de_mentira: bool, bruto: str) -> dict:
    """Mecanismo de bloqueio, ferramentas de web ligadas e desligadas e chamadas feitas."""
    bloqueou = bool(bloqueio) and not de_mentira
    contexto = ["", "[web] mecanismo de bloqueio das ferramentas de busca e de leitura de páginas:"]
    contexto += [f"  {shlex.join(bloqueio)}" if bloqueou else "  nenhum"]
    if bloqueou:
        ligadas = list(WEB_SEM_BLOQUEIO[agente])
        desligadas = [nome for nome in FERRAMENTAS_DE_WEB[agente] if nome not in ligadas]
    else:
        ligadas, desligadas = list(FERRAMENTAS_DE_WEB[agente]), []
    contexto += [f"  ligadas mesmo assim: {', '.join(ligadas)}"] if bloqueou and ligadas else []
    chamadas = chamadas_de_web(bruto, agente)
    contexto += ["", "[web] chamadas às ferramentas de busca e de leitura de páginas:"]
    contexto += [f"  {chamada}" for chamada in chamadas] or ["  nenhuma"]
    return {
        "contexto": contexto,
        "ligadas": ligadas,
        "desligadas": desligadas,
        "chamadas": chamadas,
        "mecanismo": shlex.join(bloqueio) if bloqueou else "nenhum",
    }


def _conferir_validade(copia: Path, commit: str, status: str) -> dict:
    """Classifica a tentativa (seção 19) enquanto a cópia ainda existe."""
    alterados = arquivos_acrescentados_ou_modificados(copia, commit) if status == "concluida" else []
    return validade.classificar(status, copia, alterados)


def _destino(conferencia: dict, saida: Path, invalidas: Path) -> tuple[Path, dict]:
    """Pasta onde a tentativa é gravada e os campos de numeração dos metadados."""
    anteriores = len(validade.tentativas_registradas(invalidas))
    if conferencia["valida"]:
        return saida, {"tentativas_invalidas_anteriores": anteriores}
    numero = validade.proxima_tentativa(invalidas)
    return invalidas / f"tentativa-{numero}", {"tentativa": numero, "tentativas_invalidas_anteriores": anteriores}


def _executar_numa_pasta_nova(
    args: argparse.Namespace, trabalho: Path, copia: Path, saida: Path, invalidas: Path
) -> tuple[dict, Path]:
    de_mentira = bool(args.comando or args.agente_falso)
    contexto = [
        f"execucao: {args.repo}/{args.tarefa}/{args.condicao}/{args.agente}/{args.execucao}",
        f"executor: {args.executor}",
        f"copia: {copia}",
        f"saida: {saida}",
        "",
        "[terminal] variáveis CLAUDE* e ANTHROPIC* no ambiente de quem roda:",
        *conferir_terminal(de_mentira),
    ]
    preparacao, commit, sha_agents_md = _preparar_passos_1_a_5(args, trabalho, copia)
    contexto += preparacao

    credencial = None
    if args.agente == "antigravity" and not de_mentira:
        credencial = args.credencial_antigravity or credencial_antigravity_padrao()
    ambiente = ambiente_da_sessao(args.agente, trabalho, args.config_claude, args.home_vazio, credencial)
    linhas = conferir_configuracao_global(args.agente, ambiente)
    contexto += ["", "[passo 6] configuração global do agente:"] + [f"  {linha}" for linha in linhas]
    if args.agente == "antigravity":
        contexto += [f"  credencial copiada para o HOME da sessão: {credencial or 'nenhuma (login no chaveiro)'}"]
    if any(linha.startswith("PROBLEMA") for linha in linhas):
        raise ErroDeIsolamento(f"há regra global para o agente {args.agente}: {linhas}")

    enunciado = args.enunciado.read_text()
    bloqueio = list(args.bloqueio_web or [])
    comando = _comando_da_sessao(args, enunciado, bloqueio)
    comando_de_versao = None if de_mentira else COMANDO_DE_VERSAO[args.agente]

    temporarias_antes = entradas_temporarias()
    inicio = agora()
    log = trabalho / "saida-agente.log"
    codigo, status = rodar_sessao(comando, copia, ambiente, args.limite_min * 60, log)
    fim = agora()

    bruto = log.read_text(errors="replace")
    try:
        diff = coletar_diff(copia, commit)
    except RuntimeError as erro:
        diff, status = b"", "falha"
        contexto += ["", f"[passo 7] PROBLEMA: não foi possível tirar o diff: {erro}"]
    conferencia = _conferir_validade(copia, commit, status)
    contexto += validade.linhas_do_contexto(conferencia)
    destino, numeracao = _destino(conferencia, saida, invalidas)

    comandos = comandos_do_log(bruto)
    rede = comandos_de_rede(comandos)
    contexto += ["", "[rede] comandos do agente que alcançam a internet pelo terminal:"]
    contexto += [f"  {comando_de_rede}" for comando_de_rede in rede] or ["  nenhum"]

    apagadas, mantidas = limpar_sobras(temporarias_antes, comandos, args.base)
    contexto += ["", "[sobras] entradas novas em /tmp e /var/tmp apagadas (citadas pelo agente ou caches):"]
    contexto += [f"  {entrada}" for entrada in apagadas] or ["  nenhuma"]
    contexto += ["", "[sobras] entradas novas em /tmp e /var/tmp mantidas (sem citação; conferir à mão):"]
    contexto += [f"  {entrada}" for entrada in mantidas] or ["  nenhuma"]
    if mantidas:
        print(f"atenção: entradas novas fora da cópia, sem citação, para conferir: {mantidas}", file=sys.stderr)

    web = _registro_de_web(args.agente, bloqueio, de_mentira, bruto)
    contexto += web["contexto"]
    metadados = {
        "repo": args.repo,
        "tarefa": args.tarefa,
        "condicao": args.condicao,
        "agente": args.agente,
        "execucao": args.execucao,
        "executor": args.executor,
        "revisao_inicial": args.revisao_inicial,
        "commit_inicial_da_copia": commit,
        "modelo": args.modelo,
        "modelo_informado_pela_ferramenta": modelo_do_log(bruto),
        "versao_cli": versao_da_cli(comando_de_versao, ambiente),
        "inicio": inicio,
        "fim": fim,
        "comando": shlex.join(comando),
        "limite_de_tempo_min": args.limite_min,
        "modo_de_permissao": "n/a" if de_mentira else shlex.join(OPCOES_DE_PERMISSAO[args.agente]),
        "ferramentas": registro_de_ferramentas(inicio_da_sessao(bruto), args.ferramenta_habilitada, web["desligadas"]),
        "acesso_web": bool(web["ligadas"]),
        "ferramentas_de_web_ligadas": web["ligadas"],
        "mecanismo_de_bloqueio_web": web["mecanismo"],
        "sha256_agents_md": sha_agents_md,
        "copia": str(copia),
        "copia_removida": False,
        "comandos_de_rede": rede,
        "chamadas_de_web": web["chamadas"],
        "sobras_apagadas": apagadas,
        "sobras_fora_da_copia": mantidas,
        "codigo_de_saida": codigo,
        "status": status,
        **conferencia,
        **numeracao,
    }
    gravar(destino, metadados, enunciado, contexto, bruto, diff, comandos)
    return metadados, destino


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, choices=("a", "b"))
    parser.add_argument("--tarefa", required=True, help="o nome do arquivo em protocolo/tarefas/, por exemplo a-1")
    parser.add_argument("--condicao", required=True, choices=CONDICOES)
    parser.add_argument("--agente", required=True, choices=AGENTES)
    parser.add_argument("--execucao", required=True, choices=("1", "2", "3", "4", "5"))
    parser.add_argument(
        "--executor", required=True, choices=EXECUTORES, help="papel de quem roda a sessão, nunca o nome"
    )
    parser.add_argument("--enunciado", type=Path, required=True, help="arquivo com o texto exato enviado ao agente")
    parser.add_argument("--origem", help="clone local do projeto; obrigatório nas condições 2 e 3")
    parser.add_argument("--revisao-inicial", help="revisão inicial da tarefa; obrigatória nas condições 2 e 3")
    parser.add_argument("--agents-md", type=Path, help="AGENTS.md experimental; obrigatório na condição 3")
    parser.add_argument("--modelo", help="identificador exato do modelo, fixado na chamada")
    parser.add_argument("--base", type=Path, default=BASE_PADRAO, help="onde as cópias moram, fora da pasta pessoal")
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    parser.add_argument("--limite-min", type=float, default=LIMITE_PADRAO_MIN, help="limite de tempo da sessão")
    parser.add_argument(
        "--home-vazio",
        type=Path,
        help="HOME da sessão do Antigravity; sem ela, uma pasta nova por execução (protocolo, seção 4.7)",
    )
    parser.add_argument(
        "--manter-copia",
        action="store_true",
        help="não apaga a pasta de trabalho no fim; só para depurar, nunca na coleta (seção 4.7)",
    )
    parser.add_argument(
        "--config-claude", type=Path, help="CLAUDE_CONFIG_DIR limpo; sem ela, uma pasta nova por execução"
    )
    parser.add_argument(
        "--credencial-antigravity",
        type=Path,
        help="arquivo do login do agy, o único copiado para o HOME da sessão; "
        "sem ela, ~/.gemini/antigravity-cli/antigravity-oauth-token, se existir",
    )
    parser.add_argument("--extra", action="append", default=[], help="opção a mais na linha de comando do agente")
    parser.add_argument("--ferramenta-habilitada", action="append", help="sem nenhuma, vale o padrão da CLI")
    parser.add_argument(
        "--bloqueio-web",
        help="opções que desligam busca e leitura de páginas; sem ela, vale o padrão do agente",
    )
    parser.add_argument(
        "--acesso-web-liberado",
        action="store_true",
        help="roda sem bloqueio da web e registra a ameaça à validade interna (issue #33)",
    )
    parser.add_argument("--comando", help="linha de comando inteira, no lugar da do agente; {enunciado} é substituído")
    parser.add_argument("--agente-falso", action="store_true", help="agente de mentira, para testar sem gastar cota")
    return parser


def _bloqueio_de_web(parser: argparse.ArgumentParser, args: argparse.Namespace) -> list[str]:
    """Opções que desligam busca e leitura de páginas, ou lista vazia se não há.

    O protocolo (seção 4.4) manda desligar as duas nas três condições. Quando o
    agente não tem mecanismo conhecido (`None` em `BLOQUEIO_DE_WEB`), o script não
    roda em silêncio: ou se passa a opção com `--bloqueio-web`, ou se assume a
    ameaça com `--acesso-web-liberado`.
    """
    if args.acesso_web_liberado:
        if args.bloqueio_web:
            parser.error("--acesso-web-liberado e --bloqueio-web se excluem")
        return []
    if args.bloqueio_web:
        return shlex.split(args.bloqueio_web)
    padrao = BLOQUEIO_DE_WEB[args.agente]
    if padrao is None and not (args.comando or args.agente_falso):
        parser.error(
            f"não há mecanismo conhecido de bloqueio da web para o agente {args.agente}: "
            "passe --bloqueio-web com a opção certa, ou --acesso-web-liberado "
            "para rodar assim mesmo e registrar a ameaça à validade interna (issue #33)"
        )
    return list(padrao or [])


# Fechar o terminal (SIGHUP) ou encerrar o script (SIGTERM) segue o caminho do
# Ctrl+C: o grupo da sessão é encerrado e a pasta de trabalho é apagada. Sem isso,
# o agente continuava rodando sozinho e a cópia ficava em /var/tmp (piloto, #27).
SINAIS_DE_TERMINO = (signal.SIGTERM, signal.SIGHUP)


def _interromper(sinal: int, _quadro) -> None:
    raise KeyboardInterrupt(f"sinal {signal.Signals(sinal).name}")


def main(argv: list[str] | None = None) -> dict:
    parser = construir_parser()
    args = parser.parse_args(argv)
    if not args.enunciado.is_file():
        parser.error(f"o enunciado não existe: {args.enunciado}")
    if args.condicao == "1":
        if args.origem:
            parser.error("a condição 1 não tem projeto: não passe --origem")
    elif not (args.origem and args.revisao_inicial):
        parser.error(f"a condição {args.condicao} precisa de --origem e --revisao-inicial")
    if args.condicao == "3":
        if not (args.agents_md and args.agents_md.is_file()):
            parser.error("a condição 3 precisa de --agents-md apontando para um arquivo")
    elif args.agents_md:
        parser.error(f"a condição {args.condicao} não recebe --agents-md")
    if not args.modelo and not (args.comando or args.agente_falso):
        parser.error("--modelo é obrigatório: o identificador exato entra nos metadados")
    if args.agente_falso and not args.modelo:
        args.modelo = "agente-falso-1.0"
    args.bloqueio_web = _bloqueio_de_web(parser, args)
    if args.base.resolve().is_relative_to(Path.home().resolve()):
        parser.error(f"--base precisa ficar fora da pasta pessoal, senão o agente lê os arquivos dela: {args.base}")
    anteriores = {sinal: signal.signal(sinal, _interromper) for sinal in SINAIS_DE_TERMINO}
    try:
        metadados = executar(args)
    except ErroDeIsolamento as erro:
        parser.exit(2, f"execução cancelada: {erro}\n")
    finally:
        for sinal, tratador in anteriores.items():
            signal.signal(sinal, tratador)
    print(json.dumps(metadados, ensure_ascii=False))
    return metadados


if __name__ == "__main__":
    sys.exit(0 if main()["valida"] else 1)
