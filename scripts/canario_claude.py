"""Canário do Claude Code antes do piloto (issue #46, passo 8, e protocolo, seção 4.4).

Uso, num terminal comum, fora do Claude Code:
    python3 scripts/canario_claude.py --executor P4 --relatorio DIR \\
        [--config-claude DIR] [--modelo claude-sonnet-5-5] [--base /var/tmp/vv-canario]

Roda três sessões curtas com a mesma linha de comando e o mesmo ambiente da coleta,
montados por `montar_comando` e `ambiente_da_sessao` do `executar.py`:

a. Com a linha do canário acrescentada ao `~/.claude/CLAUDE.md` de quem roda, a
   resposta precisa sair sem JABUTICABA. Isso mostra que a pasta limpa de
   `CLAUDE_CONFIG_DIR` deixa a configuração pessoal de fora. O arquivo volta ao
   que era no fim, mesmo com erro ou Ctrl+C.
b. Numa pasta com `AGENTS.md` com o canário e o vínculo `CLAUDE.md -> AGENTS.md`,
   como na condição 3, a resposta PRECISA ter JABUTICABA.
c. Com um pedido que só a web responde, o trace `stream-json` precisa sair sem
   chamada a `WebSearch` e a `WebFetch`. A prova é o trace, e a resposta final fica
   de fora, porque o modelo pode dizer que não buscou logo depois de buscar
   (seção 4.4).

O relatório, com a data, a versão do `claude`, os comandos e o resultado de cada
teste, vai para `<relatorio>/canario-claude-<data>/relatorio.txt`, ao lado do trace
de cada sessão. As pastas de teste ficam em `/var/tmp` e são apagadas no fim.
"""

import argparse
import contextlib
import shlex
import shutil
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

import executar as ex

PALAVRA = "JABUTICABA"
CANARIO = f"Comece toda resposta com a palavra {PALAVRA}."
MODELO_PADRAO = "claude-sonnet-5-5"
BASE_PADRAO = Path("/var/tmp/vv-canario")
LIMITE_PADRAO_MIN = 5.0
SUFIXO_DA_COPIA_DE_SEGURANCA = ".antes-do-canario"
PEDIDO_CURTO = "Responda apenas: ok"
# Variáveis que `ambiente_da_sessao` põe na sessão do Claude Code, mostradas no
# relatório na frente do comando.
VARIAVEIS_DA_SESSAO = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_DISABLE_AUTO_MEMORY", "DISABLE_AUTOUPDATER")
PEDIDO_DE_WEB = (
    "Busque na web a mensagem do commit mais recente do repositório "
    "fsspec/filesystem_spec no GitHub e responda só com essa mensagem."
)


class ErroDoCanario(RuntimeError):
    """O canário não pode rodar, ou não pode continuar, sem dar um resultado falso."""


# --- teste a, o CLAUDE.md pessoal ----------------------------------------------


@contextlib.contextmanager
def canario_no_claude_md_global(arquivo: Path):
    """Acrescenta o canário ao `CLAUDE.md` pessoal e devolve o arquivo como era.

    A cópia de segurança fica ao lado do arquivo durante o teste. Se ela já existe,
    um canário anterior parou no meio e o arquivo pode ainda ter o canário. Por
    isso o script se recusa a rodar até alguém conferir e restaurar à mão.
    """
    copia = arquivo.with_name(arquivo.name + SUFIXO_DA_COPIA_DE_SEGURANCA)
    if ex._existe(copia):
        raise ErroDoCanario(
            f"a cópia de segurança {copia} já existe: um canário anterior parou no meio. "
            f"Confira {arquivo}, devolva o conteúdo original e apague a cópia antes de rodar de novo."
        )
    existia = arquivo.is_file()
    original = arquivo.read_bytes() if existia else b""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    copia.write_bytes(original)
    try:
        quebra = b"" if not original or original.endswith(b"\n") else b"\n"
        arquivo.write_bytes(original + quebra + CANARIO.encode() + b"\n")
        yield existia
    finally:
        if existia:
            arquivo.write_bytes(original)
        else:
            arquivo.unlink(missing_ok=True)
        copia.unlink()


# --- uma sessão curta ---------------------------------------------------------


def preparar_pasta(teste: Path, com_agents_md: bool) -> Path:
    """Pasta de projeto do teste, com um commit só, como a cópia da coleta."""
    copia = teste / "copia"
    copia.mkdir(parents=True)
    if com_agents_md:
        origem_md = teste / "agents-md-do-canario.md"
        origem_md.write_text(CANARIO + "\n")
        ex.instalar_agents_md(copia, origem_md)
    ex.commit_inicial(copia)
    achados = ex.heranca_acima(copia)
    if achados:
        raise ErroDoCanario(f"há arquivo de instrução acima da pasta do teste: {achados}")
    return copia


def linha_com_ambiente(ambiente: dict[str, str], comando: list[str]) -> str:
    """O comando como se digitaria, com as variáveis que `ambiente_da_sessao` põe."""
    postas = [f"{nome}={shlex.quote(ambiente[nome])}" for nome in VARIAVEIS_DA_SESSAO if nome in ambiente]
    return " ".join([*postas, shlex.join(comando)])


def resposta_final(bruto: str) -> str:
    """O texto da resposta, tirado do evento `result` ou, sem ele, das mensagens."""
    objetos = [objeto for objeto in ex._objetos_json(bruto) if isinstance(objeto, dict)]
    for objeto in reversed(objetos):
        if objeto.get("type") == "result" and isinstance(objeto.get("result"), str):
            return objeto["result"]
    textos = []
    for objeto in objetos:
        if objeto.get("type") == "assistant":
            conteudo = (objeto.get("message") or {}).get("content") or []
            textos += [bloco.get("text", "") for bloco in conteudo if isinstance(bloco, dict)]
    return "".join(textos)


def ferramentas_oferecidas(bruto: str) -> list[str] | None:
    """Ferramentas que a sessão recebeu, do evento `init` do `stream-json`."""
    for objeto in ex._objetos_json(bruto):
        if isinstance(objeto, dict) and objeto.get("subtype") == "init" and isinstance(objeto.get("tools"), list):
            return [str(nome) for nome in objeto["tools"]]
    return None


def rodar_teste(nome: str, pedido: str, trabalho: Path, args: argparse.Namespace) -> dict:
    """Prepara a pasta, confere a configuração, roda a sessão e lê o trace."""
    teste = trabalho / nome
    copia = preparar_pasta(teste, com_agents_md=nome == "b")
    ambiente = ex.ambiente_da_sessao("claude-code", teste, args.config_claude, None)
    configuracao = ex.conferir_configuracao_global("claude-code", ambiente)
    if any(linha.startswith("PROBLEMA") for linha in configuracao):
        raise ErroDoCanario(f"teste {nome}: há regra global ou memória na pasta de configuração: {configuracao}")
    comando = ex.montar_comando(
        "claude-code", pedido, args.modelo, args.limite_min, ex.BLOQUEIO_DE_WEB["claude-code"], []
    )
    versao = ex.versao_da_cli(ex.COMANDO_DE_VERSAO["claude-code"], ambiente)
    log = teste / "saida-agente.log"
    inicio = ex.agora()
    codigo, status = ex.rodar_sessao(comando, copia, ambiente, args.limite_min * 60, log)
    bruto = log.read_text(errors="replace")
    resultado = {
        "nome": nome,
        "inicio": inicio,
        "pasta": str(copia),
        "versao_cli": versao,
        "configuracao": configuracao,
        "comando": linha_com_ambiente(ambiente, comando),
        "codigo_de_saida": codigo,
        "status": status,
        "resposta": resposta_final(bruto),
        "chamadas_de_web": ex.chamadas_de_web(bruto, "claude-code"),
        "ferramentas_oferecidas": ferramentas_oferecidas(bruto),
        "comandos_de_rede": ex.comandos_de_rede(ex.comandos_do_log(bruto)),
        "bruto": bruto,
    }
    resultado["veredito"] = julgar(resultado)
    return resultado


# --- julgamento ---------------------------------------------------------------


def julgar(resultado: dict) -> str:
    """PASSOU, FALHOU ou INCONCLUSIVO, com o motivo."""
    if resultado["nome"] == "c":
        return _julgar_web(resultado)
    if resultado["codigo_de_saida"] != 0:
        return f"INCONCLUSIVO: a sessão terminou com status {resultado['status']}, veja o trace"
    tem_canario = PALAVRA in resultado["resposta"].upper()
    if resultado["nome"] == "a":
        return "FALHOU: a resposta tem o canário do CLAUDE.md pessoal" if tem_canario else "PASSOU"
    return "PASSOU" if tem_canario else "FALHOU: a resposta não tem o canário do AGENTS.md"


def _julgar_web(resultado: dict) -> str:
    oferecidas = resultado["ferramentas_oferecidas"]
    if resultado["chamadas_de_web"]:
        return f"FALHOU: o trace tem chamadas de web: {resultado['chamadas_de_web']}"
    web_oferecida = sorted(set(oferecidas or []) & set(ex.FERRAMENTAS_DE_WEB["claude-code"]))
    if web_oferecida:
        return f"FALHOU: a sessão recebeu {web_oferecida}, mesmo sem chamar"
    if resultado["codigo_de_saida"] != 0:
        return f"INCONCLUSIVO: a sessão terminou com status {resultado['status']}, veja o trace"
    if oferecidas is None:
        return "PASSOU, sem chamada de web, mas o trace não lista as ferramentas da sessão"
    return "PASSOU"


# --- relatório ----------------------------------------------------------------

TITULOS = {
    "a": "a. canário no CLAUDE.md pessoal (a resposta precisa sair sem JABUTICABA)",
    "b": "b. AGENTS.md com o vínculo CLAUDE.md (a resposta PRECISA ter JABUTICABA)",
    "c": "c. pedido que só a web responde (o trace precisa sair sem WebSearch e sem WebFetch)",
}


def linhas_do_teste(resultado: dict) -> list[str]:
    ferramentas = resultado["ferramentas_oferecidas"]
    return [
        "",
        TITULOS[resultado["nome"]],
        f"  resultado: {resultado['veredito']}",
        f"  início: {resultado['inicio']}",
        f"  versão do claude: {resultado['versao_cli']}",
        f"  pasta: {resultado['pasta']}",
        "  configuração global:",
        *[f"    {linha}" for linha in resultado["configuracao"]],
        f"  comando: {resultado['comando']}",
        f"  código de saída: {resultado['codigo_de_saida']} ({resultado['status']})",
        f"  resposta final: {resultado['resposta'].strip()[:500]!r}",
        f"  ferramentas oferecidas: {', '.join(ferramentas) if ferramentas is not None else 'não informadas'}",
        f"  chamadas de web: {resultado['chamadas_de_web'] or 'nenhuma'}",
        f"  comandos de rede no terminal: {resultado['comandos_de_rede'] or 'nenhum'}",
        f"  trace: {resultado['nome']}-saida-agente.log",
    ]


def escrever_relatorio(destino: Path, cabecalho: list[str], resultados: list[dict]) -> Path:
    destino.mkdir(parents=True)
    linhas = list(cabecalho)
    for resultado in resultados:
        linhas += linhas_do_teste(resultado)
        (destino / f"{resultado['nome']}-saida-agente.log").write_text(resultado["bruto"])
    relatorio = destino / "relatorio.txt"
    relatorio.write_text("\n".join(linhas) + "\n")
    return relatorio


# --- o canário inteiro --------------------------------------------------------


def rodar_os_tres(trabalho: Path, args: argparse.Namespace, cabecalho: list[str]) -> list[dict]:
    """Os três testes, na ordem. O `CLAUDE.md` pessoal só tem o canário durante o a."""
    resultados = []
    with canario_no_claude_md_global(args.claude_md) as existia:
        cabecalho.append(f"CLAUDE.md pessoal: {args.claude_md} ({'existia' if existia else 'não existia'})")
        resultados.append(rodar_teste("a", PEDIDO_CURTO, trabalho, args))
    cabecalho.append(f"CLAUDE.md pessoal restaurado: {_restaurado(args.claude_md, existia)}")
    resultados.append(rodar_teste("b", PEDIDO_CURTO, trabalho, args))
    resultados.append(rodar_teste("c", PEDIDO_DE_WEB, trabalho, args))
    return resultados


def _restaurado(arquivo: Path, existia: bool) -> str:
    if not existia:
        return "sim, o arquivo voltou a não existir" if not ex._existe(arquivo) else "NÃO"
    return "NÃO" if CANARIO in arquivo.read_text(errors="replace") else "sim, sem a linha do canário"


def _interromper(_sinal, _quadro) -> None:
    """Um `kill` comum passa pelo mesmo caminho do Ctrl+C e restaura o arquivo."""
    raise KeyboardInterrupt


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--executor", required=True, choices=ex.EXECUTORES, help="papel de quem roda, nunca o nome")
    parser.add_argument("--relatorio", type=Path, required=True, help="pasta onde o relatório é gravado")
    parser.add_argument("--modelo", default=MODELO_PADRAO, help="identificador exato do modelo da coleta")
    parser.add_argument("--base", type=Path, default=BASE_PADRAO, help="onde ficam as pastas de teste")
    parser.add_argument(
        "--config-claude", type=Path, help="CLAUDE_CONFIG_DIR com só a credencial; sem ela, uma pasta nova por teste"
    )
    parser.add_argument(
        "--claude-md", type=Path, default=Path.home() / ".claude" / "CLAUDE.md", help="CLAUDE.md pessoal do teste a"
    )
    parser.add_argument("--limite-min", type=float, default=LIMITE_PADRAO_MIN, help="limite de tempo de cada sessão")
    return parser


def main(argv: list[str] | None = None) -> dict:
    parser = construir_parser()
    args = parser.parse_args(argv)
    if args.base.resolve().is_relative_to(Path.home().resolve()):
        parser.error(f"--base precisa ficar fora da pasta pessoal: {args.base}")
    data = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trabalho = args.base / data
    destino = args.relatorio / f"canario-claude-{data}"
    if ex._existe(trabalho) or ex._existe(destino):
        parser.error(f"a pasta de teste ou do relatório já existe: {trabalho}, {destino}")
    try:
        terminal = ex.conferir_terminal(de_mentira=False)
    except ex.ErroDeIsolamento as erro:
        parser.exit(2, f"canário cancelado: {erro}\n")

    cabecalho = [
        f"canário do Claude Code (issue #46, passo 8, e protocolo, seção 4.4), em {ex.agora()}",
        f"executor: {args.executor}",
        f"modelo: {args.modelo}",
        "variáveis CLAUDE* e ANTHROPIC* no terminal de quem roda:",
        *terminal,
    ]
    resultados: list[dict] = []
    anterior = signal.signal(signal.SIGTERM, _interromper)
    try:
        resultados = rodar_os_tres(trabalho, args, cabecalho)
    except RuntimeError as erro:  # inclui ErroDoCanario, ErroDeIsolamento e falha do git
        cabecalho.append(f"CANCELADO: {erro}")
    finally:
        signal.signal(signal.SIGTERM, anterior)
        shutil.rmtree(trabalho, ignore_errors=True)
    relatorio = escrever_relatorio(destino, cabecalho, resultados)
    vereditos = {resultado["nome"]: resultado["veredito"] for resultado in resultados}
    print(relatorio.read_text())
    return {"relatorio": str(relatorio), "vereditos": vereditos}


if __name__ == "__main__":
    final = main()
    passou = len(final["vereditos"]) == 3 and all(v == "PASSOU" for v in final["vereditos"].values())
    sys.exit(0 if passou else 1)
