"""Roda blocos inteiros da coleta com um comando só (protocolo, Seções 4.3, 19 e 24).

Uso, pelo `Makefile` da raiz (`make bloco`, `make piloto`) ou direto:

    python3 scripts/rodar_bloco.py --agente claude-code --executor P4 \\
        [--saida dados/brutos] [--blocos 1] [--tarefa a-1 --execucao 1] [--perguntar-cota]

Para cada bloco, na ordem de `dados/processados/ordem-blocos.csv`:

1. Confere o terminal (sem variáveis `CLAUDE*` e `ANTHROPIC*`) e gera os
   enunciados em `/var/tmp/vv-enunciados/` com o `gerar_enunciados.py`.
2. Escolhe o bloco: o pedido em `--tarefa` e `--execucao`, ou o próximo da ordem
   sorteada, como o `situacao_coleta.py` mostra.
3. Roda as três condições do bloco na ordem sorteada, com o `executar.py`. Monta
   sozinho a origem, a revisão inicial (lida de `protocolo/tarefas/<tarefa>.md`),
   o enunciado, o `AGENTS.md` e o modelo de cada agente. Pula a condição que já
   tem execução válida.
4. Repete na hora uma tentativa inválida, como manda a Seção 19, até ela dar
   válida ou a célula parar com três inválidas. Uma célula parada interrompe o
   lote, porque o bloco não fecha sem ela.
5. Para tudo num Ctrl+C. O `executar.py` grava a tentativa interrompida e limpa a
   cópia antes de sair (Seção 23), e nenhuma tentativa nova começa.

No fim, grava uma linha em `<saida>/lotes.csv` com os blocos, as sessões, a soma
de tokens e a cota do plano, e mostra a situação da coleta do agente. A cota sai
sozinha do trace (campo `cota` dos metadados): a leitura do início da primeira
sessão do lote e a última leitura da última sessão. Como o agente só informa a
cota no início da sessão, a última leitura não inclui o gasto da última sessão.
Com `--perguntar-cota`, o script também pergunta a cota antes e depois do lote,
para o agente que não a informa no trace.
"""

import argparse
import csv
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import consumo
import executar
import gerar_enunciados
import situacao_coleta
import terminal

RAIZ = Path(__file__).resolve().parents[1]
REPOSITORIOS = RAIZ.parent / "repositorios-experimento"
AGENTS_MD = RAIZ / "protocolo" / "agents-md"
ORIGENS = {"a": REPOSITORIOS / "filesystem_spec", "b": REPOSITORIOS / "novelWriter"}
MODELOS = {"claude-code": "claude-sonnet-5-5", "antigravity": "gemini-3.8-flash-medium"}
# Acima disso, o lote não começa outro bloco: o próximo poderia esbarrar no limite do plano no meio.
COTA_MAXIMA = 0.85
JANELA_DA_COTA = timedelta(hours=5)
# O mesmo padrão do `preparar_material_cego.py`.
REVISAO_DA_TAREFA = re.compile(r"Revisão inicial usada nas execuções:\*\*\s*`([0-9a-f]{7,40})`")
CONFIG_CLAUDE = Path.home() / "vv-config" / "claude"
COLUNAS_DOS_LOTES = [
    "inicio",
    "fim",
    "agente",
    "executor",
    "blocos",
    "sessoes",
    "tokens_total",
    "custo_usd_tabela",
    "cota_5h_primeira",
    "cota_5h_ultima",
    "cota_7d_primeira",
    "cota_7d_ultima",
    "cota_anotada_antes",
    "cota_anotada_depois",
    "parou_por",
]


class LoteInterrompido(Exception):
    """O lote parou antes do fim: Ctrl+C, célula parada ou execução cancelada."""


def revisao_da_tarefa(tarefas: Path, tarefa: str) -> str:
    achado = REVISAO_DA_TAREFA.search((tarefas / f"{tarefa}.md").read_text(encoding="utf-8"))
    if not achado:
        raise ValueError(f"{tarefa}.md não tem a revisão inicial")
    return achado.group(1)


def comando_da_posicao(p: situacao_coleta.Posicao, args: argparse.Namespace) -> list[str]:
    """A chamada do `executar.py` para uma posição do bloco."""
    enunciado = args.enunciados / (f"{p.tarefa}-condicao-1.txt" if p.condicao == "1" else f"{p.tarefa}.txt")
    comando = [sys.executable, str(RAIZ / "scripts" / "executar.py"), *p.opcoes.split()]
    comando += ["--executor", args.executor, "--modelo", args.modelo, "--saida", str(args.saida)]
    comando += ["--enunciado", str(enunciado)]
    if p.condicao != "1":
        comando += ["--origem", str(args.origens[p.repo])]
        comando += ["--revisao-inicial", revisao_da_tarefa(args.tarefas, p.tarefa)]
    if p.condicao == "3":
        comando += ["--agents-md", str(args.agents_md / f"repositorio-{p.repo}.md")]
    if p.agente == "claude-code" and args.config_claude:
        comando += ["--config-claude", str(args.config_claude)]
    if args.base:
        comando += ["--base", str(args.base)]
    return comando + (["--agente-falso"] if args.agente_falso else [])


def rodar_sem_matar(comando: list[str]) -> tuple[int, bool]:
    """Roda o `executar.py` e espera ele terminar mesmo depois de um Ctrl+C.

    O Ctrl+C chega aos dois processos. O filho grava a tentativa interrompida e
    limpa a cópia, e o pai só espera, para não cortar essa gravação no meio.
    """
    processo = subprocess.Popen(comando, cwd=RAIZ)
    interrompido = False
    while True:
        try:
            return processo.wait(), interrompido
        except KeyboardInterrupt:
            interrompido = True


def blocos_do_agente(args: argparse.Namespace) -> list[situacao_coleta.Bloco]:
    ordem = situacao_coleta.ler_ordem(args.ordem)
    return situacao_coleta.blocos(ordem, args.saida).get(args.agente, [])


def escolher_bloco(args: argparse.Namespace) -> situacao_coleta.Bloco | None:
    """O bloco pedido, ou o do próximo da ordem sorteada, ou `None` quando a coleta acabou."""
    lista = blocos_do_agente(args)
    if args.tarefa:
        pedido = [b for b in lista if b[0].tarefa == args.tarefa and b[0].execucao == args.execucao]
        if not pedido:
            raise ValueError(f"não há bloco {args.tarefa}, execução {args.execucao}, para {args.agente}")
        return pedido[0]
    seguinte = situacao_coleta.proxima(lista)
    if seguinte is None:
        return None
    return next(b for b in lista if b[0].tarefa == seguinte.tarefa and b[0].execucao == seguinte.execucao)


def situacao_atual(args: argparse.Namespace, p: situacao_coleta.Posicao) -> situacao_coleta.Posicao:
    bloco = next(b for b in blocos_do_agente(args) if b[0].tarefa == p.tarefa and b[0].execucao == p.execucao)
    return next(q for q in bloco if q.condicao == p.condicao)


def rodar_posicao(p: situacao_coleta.Posicao, args: argparse.Namespace) -> None:
    """Roda uma condição até a execução ficar válida, e levanta `LoteInterrompido` quando não dá."""
    while True:
        atual = situacao_atual(args, p)
        if atual.valida:
            return
        if atual.parada:
            raise LoteInterrompido(f"célula parada em {p.descricao}: três tentativas inválidas (Seção 19)")
        codigo, interrompido = rodar_sem_matar(comando_da_posicao(p, args))
        if interrompido:
            raise LoteInterrompido("Ctrl+C: a tentativa em curso foi gravada como interrompida")
        if codigo == 2:
            raise LoteInterrompido(f"execução cancelada em {p.descricao}, nada foi gravado")


def ler_cota(momento: str, args: argparse.Namespace) -> str:
    if not args.perguntar_cota or not sys.stdin.isatty():
        return ""
    pergunta = f"Cota do plano usada {momento} (como aparece na página de uso, por exemplo 37%), ou Enter para pular: "
    try:
        return input(pergunta).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


def metadados_do_lote(saida: Path, inicio: str) -> list[dict]:
    """Metadados das tentativas gravadas desde `inicio`, válidas ou não, em ordem de início."""
    lidos = (json.loads(arquivo.read_text(encoding="utf-8")) for arquivo in saida.rglob("metadados.json"))
    return sorted((m for m in lidos if m.get("inicio", "") >= inicio), key=lambda m: m["inicio"])


def cota_esgotada(args: argparse.Namespace, agora: datetime | None = None) -> str:
    """Motivo para não começar outro bloco, ou vazio.

    Usa a última leitura da cota de 5 horas gravada em `--saida`. A leitura é do
    início da sessão e fica de fora quando tem mais de 5 horas, porque a janela já
    reiniciou. Uma sessão que esbarra no limite do plano vira tentativa inválida, e
    três delas param a célula (Seção 19).
    """
    if args.cota_maxima >= 1:
        return ""
    leituras = [m for m in metadados_do_lote(args.saida, "") if (m.get("cota") or {}).get("ultima")]
    if not leituras:
        return ""
    usada = leituras[-1]["cota"]["ultima"].get("cinco_horas")
    lida_em = datetime.fromisoformat(leituras[-1]["inicio"])
    if usada is None or (agora or datetime.now(UTC)) - lida_em > JANELA_DA_COTA:
        return ""
    if usada < args.cota_maxima:
        return ""
    return f"cota de 5 h em {usada:.0%} na última sessão (limite {args.cota_maxima:.0%}). Espere a janela reiniciar e rode de novo"


def resumo_do_lote(lote: list[dict]) -> dict:
    """Sessões, tokens, custo e cota do lote, nas colunas do `lotes.csv`."""
    usos = [m.get("consumo") or {} for m in lote]
    cotas = [m["cota"] for m in lote if m.get("cota")]
    primeira = cotas[0]["primeira"] if cotas else {}
    ultima = cotas[-1]["ultima"] if cotas else {}
    return {
        "sessoes": len(lote),
        "tokens_total": sum(uso.get("total") or 0 for uso in usos),
        "custo_usd_tabela": f"{sum(uso.get('custo_usd_tabela') or 0.0 for uso in usos):.4f}",
        "cota_5h_primeira": primeira.get("cinco_horas", ""),
        "cota_5h_ultima": ultima.get("cinco_horas", ""),
        "cota_7d_primeira": primeira.get("sete_dias", ""),
        "cota_7d_ultima": ultima.get("sete_dias", ""),
    }


def registrar_lote(args: argparse.Namespace, linha: dict) -> Path:
    arquivo = args.saida / "lotes.csv"
    novo = not arquivo.exists()
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with arquivo.open("a", newline="", encoding="utf-8") as saida:
        escritor = csv.DictWriter(saida, fieldnames=COLUNAS_DOS_LOTES)
        if novo:
            escritor.writeheader()
        escritor.writerow(linha)
    return arquivo


def rodar_lote(args: argparse.Namespace) -> tuple[list[str], str]:
    """Roda até `--blocos` blocos e devolve os blocos tocados e o motivo da parada."""
    feitos: list[str] = []
    for _ in range(args.blocos):
        bloco = escolher_bloco(args)
        if bloco is None:
            return feitos, ""
        if motivo := cota_esgotada(args):
            return feitos, motivo
        feitos.append(f"{bloco[0].tarefa}/{bloco[0].execucao}")
        try:
            for posicao in bloco:
                rodar_posicao(posicao, args)
        except LoteInterrompido as motivo:
            return feitos, str(motivo)
        args.tarefa = None
    return feitos, ""


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agente", required=True, choices=executar.AGENTES)
    parser.add_argument("--executor", required=True, choices=executar.EXECUTORES, help="papel, nunca o nome")
    parser.add_argument("--saida", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--blocos", type=int, default=1, help="quantos blocos rodar em sequência")
    parser.add_argument("--tarefa", help="bloco pedido, com --execucao; sem ela, vale a ordem sorteada")
    parser.add_argument("--execucao", choices=("1", "2", "3", "4", "5"))
    parser.add_argument("--modelo", help="sem ela, o modelo fixado no protocolo para o agente")
    parser.add_argument("--origem-a", type=Path, default=ORIGENS["a"], help="clone do filesystem_spec")
    parser.add_argument("--origem-b", type=Path, default=ORIGENS["b"], help="clone do novelWriter")
    parser.add_argument("--config-claude", type=Path, default=CONFIG_CLAUDE if CONFIG_CLAUDE.is_dir() else None)
    parser.add_argument("--ordem", type=Path, default=situacao_coleta.ORDEM_PADRAO)
    parser.add_argument("--tarefas", type=Path, default=RAIZ / "protocolo" / "tarefas")
    parser.add_argument("--enunciados", type=Path, default=situacao_coleta.ENUNCIADOS)
    parser.add_argument("--agents-md", type=Path, default=AGENTS_MD, help="pasta dos AGENTS.md da condição 3")
    parser.add_argument("--cota-maxima", type=float, default=COTA_MAXIMA, help="fração da cota de 5 h que para o lote")
    parser.add_argument("--perguntar-cota", action="store_true", help="pergunta também a cota antes e depois do lote")
    parser.add_argument("--base", type=Path, help="onde as cópias moram; sem ela, o padrão do executar.py")
    parser.add_argument("--agente-falso", action="store_true", help="ensaio sem gastar cota, com o agente de mentira")
    return parser


def validar(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if bool(args.tarefa) != bool(args.execucao):
        parser.error("--tarefa e --execucao andam juntas")
    if args.blocos < 1:
        parser.error("--blocos precisa ser 1 ou mais")
    nomes = executar.variaveis_do_terminal(os.environ)
    if nomes and not args.agente_falso:
        parser.error(
            f"o terminal tem {', '.join(nomes)}. Abra um terminal comum, fora de qualquer agente, e rode de novo"
        )
    args.saida = args.saida.resolve()
    args.modelo = args.modelo or MODELOS[args.agente]
    args.origens = {"a": args.origem_a.resolve(), "b": args.origem_b.resolve()}


def main(argv: list[str] | None = None) -> str:
    parser = construir_parser()
    args = parser.parse_args(argv)
    validar(parser, args)
    for linha in gerar_enunciados.gerar(args.tarefas, args.enunciados):
        print(linha)
    cota_antes = ler_cota("agora, antes do lote", args)
    inicio = executar.agora()
    feitos, parou_por = rodar_lote(args)
    resumo = resumo_do_lote(metadados_do_lote(args.saida, inicio))
    cota_depois = ler_cota("agora, depois do lote", args)
    linha = {
        "inicio": inicio,
        "fim": executar.agora(),
        "agente": args.agente,
        "executor": args.executor,
        "blocos": ";".join(feitos),
        **resumo,
        "cota_anotada_antes": cota_antes,
        "cota_anotada_depois": cota_depois,
        "parou_por": parou_por,
    }
    registro = registrar_lote(args, linha)
    situacao_coleta.main(["--agente", args.agente, "--brutos", str(args.saida), "--ordem", str(args.ordem)])
    pintar = terminal.Pintor(terminal.cores_ligadas(False))
    print(terminal.faixa())
    sessoes, tokens = resumo["sessoes"], consumo.milhar(resumo["tokens_total"])
    print(pintar(f" LOTE: {len(feitos)} bloco(s), {sessoes} sessão(ões), {tokens} tokens", "negrito"))
    print(f" Parou por: {parou_por}" if parou_por else " Terminou todos os blocos pedidos.")
    print(f" Registro: {terminal.caminho_curto(registro)}")
    print(terminal.faixa())
    return parou_por


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
