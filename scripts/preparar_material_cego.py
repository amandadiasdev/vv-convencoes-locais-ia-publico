"""Monta o material cego do julgamento humano (issue #16, protocolo, seção 7).

Uso:
    python3 preparar_material_cego.py --origem a=CLONE_A --origem b=CLONE_B \\
        --saida PASTA_DO_PACOTE --chave PASTA_DA_CHAVE [--semente N] \\
        [--subamostra CSV] [--brutos DIR] [--protocolo DIR] [--base DIR]

O script faz cinco coisas, sempre nesta ordem:

1. lê o `subamostra.csv`, só nas linhas do Claude Code, e, em cada célula, fica
   com as duas primeiras execuções da `ordem_sorteio` que produziram código
   (regra de falha de 14/11/2026).
2. sorteia as 6 execuções de treino da calibração (#24), 3 por repositório, uma por
   condição, todas fora das 48.
3. sorteia o identificador cego de cada implementação e a ordem de apresentação.
4. refaz cada implementação numa cópia nova (o projeto na revisão inicial, ou uma
   pasta vazia na condição 1), sem o que denuncia a condição ou o agente.
5. grava `pacote-cego/` (as 48) e `pacote-treino/` (as 6) em `--saida`, e a chave do
   cegamento em `--chave`.

Uma execução produziu código quando terminou com status `concluida` e o diff, depois
da limpeza, ainda muda pelo menos um arquivo. Timeout e falha não contam, como na
seção 8.6 do protocolo.

A chave (`mapeamento-cego.csv`, `registro-limpeza.csv` e `preparo.json`, com a
semente) fica longe de quem avalia e fora do repositório até a conciliação (#19).
Com a semente, o script e os dados brutos, qualquer pessoa refaz o mapeamento. Por
isso a semente também é segredo até lá, e o padrão é sorteá-la com `secrets`.
"""

import argparse
import csv
import difflib
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from executar import (
    AGENTES,
    ARQUIVOS_DE_INSTRUCAO,
    CONDICOES,
    PASTAS_DE_INSTRUCAO,
    _git,
    agora,
    commit_inicial,
    limpar_arquivos_de_instrucao,
    preparar_copia,
)

RAIZ = Path(__file__).resolve().parents[1]
REPOSITORIOS = {
    "a": "https://github.com/fsspec/filesystem_spec",
    "b": "https://github.com/saga-soft/novelWriter",
}
POR_CELULA = 2
BASE_PADRAO = Path("/var/tmp/vv-material-cego")
# Todos os arquivos do pacote recebem esta data (2026-01-01 00:00 UTC). A data em que
# cada pasta foi gravada mostraria a ordem de preparo.
DATA_FIXA = 1767225600

# Nomes que denunciam o agente. A linha de comentário ou de assinatura que traz um
# deles sai do pacote. Qualquer outra ocorrência fica no registro para revisão.
NOMES_DE_AGENTE = re.compile(r"claude|anthropic|gemini", re.IGNORECASE)
COMENTARIO = re.compile(r"^\s*(#|//|<!--)")
ASSINATURA = re.compile(r"(generated|written|created|co-authored)[ -](with|by)", re.IGNORECASE)
# A busca do passo 4 da issue #16. O que casar aqui e não tiver saído vira `revisar`.
SUSPEITOS = re.compile(r"claude|anthropic|gemini|condi[cç][aã]o|execu[cç][aã]o", re.IGNORECASE)

CRITERIOS = (
    "Nomenclatura",
    "Organização estrutural",
    "Uso de abstrações existentes",
    "Tratamento de erros",
    "Padrão arquitetural",
    "Práticas de teste",
)
CAMPO_IDENTIFICADOR = "- **Identificador cego da implementação:**"
REVISAO_DA_TAREFA = re.compile(r"Revisão inicial usada nas execuções:\*\*\s*`([0-9a-f]{7,40})`")
EXERCITADOS = re.compile(r"Critérios de referência exercitados:\*\*(.*?)\n\s*\n", re.DOTALL)
COLUNAS_MAPEAMENTO = ["identificador", "repo", "tarefa", "condicao", "agente", "execucao", "treino"]
COLUNAS_REGISTRO = ["identificador", "caminho", "linha", "acao", "texto"]


@dataclass(frozen=True, order=True)
class Execucao:
    repo: str
    tarefa: str
    condicao: str
    agente: str
    execucao: str
    ordem: int
    sorteada: bool

    @property
    def celula(self) -> tuple[str, str, str, str]:
        return (self.repo, self.tarefa, self.condicao, self.agente)

    def pasta(self, brutos: Path) -> Path:
        return brutos / self.repo / self.tarefa / self.condicao / self.agente / self.execucao


# --- passo 1, quem entra nas 48 ------------------------------------------------


def ler_subamostra(caminho: Path) -> list[Execucao]:
    with caminho.open(newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    return sorted(
        Execucao(
            linha["repo"],
            linha["tarefa"],
            linha["condicao"],
            linha["agente"],
            linha["execucao"],
            int(linha["ordem_sorteio"]),
            linha["subamostra"] == "1",
        )
        for linha in linhas
        # O sorteio previa dois agentes, e a coleta rodou só o Claude Code (protocolo, Seção 25).
        if linha["agente"] in AGENTES
    )


def conferir_coleta(execucoes: list[Execucao], brutos: Path) -> None:
    """Falha se alguma execução da subamostra ainda não tem pasta, porque a coleta não acabou."""
    faltam = [e.pasta(brutos) for e in execucoes if not (e.pasta(brutos) / "metadados.json").is_file()]
    if faltam:
        raise ValueError(f"{len(faltam)} execuções sem metadados.json, a primeira em {faltam[0]}")


def denuncia(caminho: str) -> bool:
    """Arquivo de instrução ou pasta de agente, que sai do pacote (issue #16, passo 4)."""
    partes = PurePosixPath(caminho).parts
    return bool(partes) and (partes[-1] in ARQUIVOS_DE_INSTRUCAO or any(p in PASTAS_DE_INSTRUCAO for p in partes))


def _caminhos_da_secao(secao: str) -> list[str]:
    """Os caminhos que um trecho `diff --git` toca, antes e depois da mudança."""
    caminhos = []
    for linha in secao.splitlines():
        for prefixo in ("--- a/", "+++ b/", "rename from ", "rename to ", "copy from ", "copy to "):
            if linha.startswith(prefixo):
                caminhos.append(linha[len(prefixo) :].strip('"'))
    cabecalho = secao.splitlines()[0][len("diff --git ") :]
    caminhos += [parte.strip('"')[2:] for parte in re.split(r' (?="?b/)', cabecalho, maxsplit=1)]
    return caminhos


def separar_diff(diff: str) -> tuple[str, list[str]]:
    """Tira do diff os trechos de arquivos que denunciam a condição ou o agente.

    Devolve o diff que fica e o cabeçalho de cada trecho que saiu. Na condição 3, o
    `AGENTS.md` e o `CLAUDE.md` estão no commit inicial e só aparecem aqui quando o
    agente os mudou. Esse trecho nem aplicaria na cópia nova, que não os tem.
    """
    mantidos, removidos = [], []
    for secao in re.split(r"(?m)^(?=diff --git )", diff):
        if not secao.startswith("diff --git "):
            continue
        if any(denuncia(caminho) for caminho in _caminhos_da_secao(secao)):
            removidos.append(secao.splitlines()[0])
        else:
            mantidos.append(secao)
    return "".join(mantidos), removidos


def _ler_diff(pasta: Path) -> str:
    arquivo = pasta / "mudancas.diff"
    return arquivo.read_text(errors="replace") if arquivo.exists() else ""


def produziu_codigo(pasta: Path) -> bool:
    metadados = json.loads((pasta / "metadados.json").read_text())
    return metadados.get("status") == "concluida" and bool(separar_diff(_ler_diff(pasta))[0].strip())


def escolher_avaliadas(execucoes: list[Execucao], validas: set[Execucao]) -> list[Execucao]:
    """As duas primeiras da `ordem_sorteio` de cada célula que produziram código."""
    por_celula: dict[tuple, list[Execucao]] = defaultdict(list)
    for execucao in execucoes:
        por_celula[execucao.celula].append(execucao)
    escolhidas = []
    for celula in sorted(por_celula):
        ordem = sorted(por_celula[celula], key=lambda e: e.ordem)
        escolhidas += [e for e in ordem if e in validas][:POR_CELULA]
    return escolhidas


def resumo_da_escolha(execucoes: list[Execucao], escolhidas: list[Execucao]) -> dict:
    """As trocas feitas pela regra de falha e as células que ficaram com menos de 2."""
    sorteadas = {e for e in execucoes if e.sorteada}
    trocas, incompletas = [], []
    for celula in sorted({e.celula for e in execucoes}):
        saiu = sorted(e.execucao for e in sorteadas - set(escolhidas) if e.celula == celula)
        entrou = sorted(e.execucao for e in set(escolhidas) - sorteadas if e.celula == celula)
        if saiu or entrou:
            trocas.append({"celula": "/".join(celula), "saiu": saiu, "entrou": entrou})
        if sum(e.celula == celula for e in escolhidas) < POR_CELULA:
            incompletas.append("/".join(celula))
    return {"substituicoes": trocas, "celulas_incompletas": incompletas}


# --- passos 2 e 3, treino, identificadores e ordem -------------------------------


def sortear_treino(
    execucoes: list[Execucao], validas: set[Execucao], escolhidas: set[Execucao], rng: random.Random
) -> list[Execucao]:
    """Uma execução por condição em cada repositório, fora das escolhidas."""
    treino = []
    for repo in sorted({e.repo for e in execucoes}):
        agentes = rng.sample(list(AGENTES) * len(CONDICOES), len(CONDICOES))
        tarefas_usadas: set[str] = set()
        for condicao, agente in zip(CONDICOES, agentes):
            candidatas = [
                e
                for e in execucoes
                if (e.repo, e.condicao, e.agente) == (repo, condicao, agente) and e in validas and e not in escolhidas
            ]
            candidatas = [e for e in candidatas if e.tarefa not in tarefas_usadas] or candidatas
            if not candidatas:
                raise ValueError(f"nenhuma execução de treino possível em {repo}/{condicao}/{agente}")
            escolhida = rng.choice(candidatas)
            tarefas_usadas.add(escolhida.tarefa)
            treino.append(escolhida)
    return treino


def sortear_identificadores(quantos: int, rng: random.Random) -> list[str]:
    identificadores: list[str] = []
    while len(identificadores) < quantos:
        novo = f"{rng.getrandbits(32):08x}"
        if novo not in identificadores:
            identificadores.append(novo)
    return identificadores


# --- ficha e tarefa --------------------------------------------------------------


def ler_tarefa(arquivo: Path) -> tuple[str, set[str]]:
    """A revisão inicial e os critérios exercitados, do arquivo da tarefa."""
    texto = arquivo.read_text()
    revisao, exercitados = REVISAO_DA_TAREFA.search(texto), EXERCITADOS.search(texto)
    if not revisao or not exercitados:
        raise ValueError(f"{arquivo} não tem a revisão inicial ou os critérios exercitados")
    nomes = {" ".join(nome.split()).lower() for nome in exercitados.group(1).split(",")}
    desconhecidos = nomes - {criterio.lower() for criterio in CRITERIOS}
    if desconhecidos:
        raise ValueError(f"{arquivo} cita critérios que a ficha não tem: {sorted(desconhecidos)}")
    return revisao.group(1), nomes


def _marcar_na(linha: str, exercitados: set[str]) -> str:
    celulas = linha.split("|")
    if len(celulas) < 4 or celulas[1].strip() not in CRITERIOS or celulas[1].strip().lower() in exercitados:
        return linha
    celulas[2] = f" {'n/a':<{max(len(celulas[2]) - 2, 3)}} "
    return "|".join(celulas)


def preencher_ficha(modelo: str, identificador: str, exercitados: set[str]) -> str:
    """A ficha com o identificador e os `n/a` dos critérios que a tarefa não exercita (seção 8.10)."""
    if CAMPO_IDENTIFICADOR not in modelo or any(f"| {c} " not in modelo for c in CRITERIOS):
        raise ValueError("a ficha mudou de formato, sem o campo do identificador ou sem a linha de um critério")
    linhas = []
    for linha in modelo.splitlines(keepends=True):
        if linha.startswith(CAMPO_IDENTIFICADOR):
            linha = f"{CAMPO_IDENTIFICADOR} {identificador}\n"
        linhas.append(_marcar_na(linha, exercitados))
    return "".join(linhas)


# --- passo 4, refazer e limpar ---------------------------------------------------


def refazer(diff: str, copia: Path, origem: str | None, revisao: str | None) -> str:
    """Cópia nova com o diff aplicado, como no piloto (#27). Devolve o commit da base.

    A base imita o commit inicial da execução. Nas condições 2 e 3 é o projeto na
    revisão inicial, sem os arquivos de instrução. Na condição 1 é a pasta vazia.
    """
    if origem:
        preparar_copia(origem, revisao, copia)
        limpar_arquivos_de_instrucao(copia)
    else:
        copia.mkdir(parents=True)
    commit = commit_inicial(copia)
    if diff.strip():
        patch = copia.with_name(copia.name + ".diff")
        patch.write_text(diff)
        _git("apply", "--binary", "--whitespace=nowarn", str(patch), cwd=copia)
    return commit


def arquivos_mudados(copia: Path, commit: str) -> list[str]:
    _git("add", "-A", cwd=copia)
    saida = _git("diff", "--cached", "--name-only", "--no-renames", "-z", commit, cwd=copia)
    return sorted(nome for nome in saida.split("\0") if nome)


def _linhas_novas(copia: Path, commit: str, caminho: str, linhas: list[str]) -> set[int]:
    try:
        base = _git("show", f"{commit}:{caminho}", cwd=copia).splitlines(keepends=True)
    except RuntimeError:
        base = []
    blocos = difflib.SequenceMatcher(None, base, linhas, autojunk=False).get_opcodes()
    return {j for tag, _, _, j1, j2 in blocos if tag in ("insert", "replace") for j in range(j1, j2)}


def tirar_assinaturas(copia: Path, commit: str, caminho: str) -> list[tuple[int, str]]:
    """Tira as linhas novas de comentário ou de assinatura que citam o agente.

    O código em si não muda, porque é ele que está sendo avaliado. Devolve o número
    da linha (contado a partir de 1) e o texto de cada linha que saiu.
    """
    arquivo = copia / caminho
    if arquivo.is_symlink() or not arquivo.is_file():
        return []
    try:
        linhas = arquivo.read_bytes().decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return []
    novas = _linhas_novas(copia, commit, caminho, linhas)
    saem = {
        i
        for i in novas
        if NOMES_DE_AGENTE.search(linhas[i]) and (COMENTARIO.match(linhas[i]) or ASSINATURA.search(linhas[i]))
    }
    if saem:
        arquivo.write_bytes("".join(l for i, l in enumerate(linhas) if i not in saem).encode("utf-8"))
    return [(i + 1, linhas[i].rstrip("\n")) for i in sorted(saem)]


def achados(diff: str, caminhos: list[str]) -> list[tuple[str, str, str]]:
    """Devolve o caminho, o lugar e o texto de cada resto da busca do passo 4, para revisar à mão."""
    encontrados = [(caminho, "", caminho) for caminho in caminhos if SUSPEITOS.search(caminho)]
    atual = ""
    for numero, linha in enumerate(diff.splitlines(), start=1):
        if linha.startswith("+++ "):
            atual = linha.removeprefix("+++ ").removeprefix("b/")
        elif linha.startswith("+") and SUSPEITOS.search(linha):
            encontrados.append((atual, f"mudancas.diff:{numero}", linha[1:].strip()))
    return encontrados


def _copiar(origem: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if origem.is_symlink():
        destino.symlink_to(os.readlink(origem))
    else:
        shutil.copyfile(origem, destino)


@dataclass
class Contexto:
    brutos: Path
    protocolo: Path
    origens: dict[str, str]
    ficha: str


def montar_item(execucao: Execucao, identificador: str, destino: Path, trabalho: Path, ctx: Contexto) -> list[dict]:
    """Grava `destino/<identificador>/` e devolve as linhas do registro de limpeza."""
    pasta = execucao.pasta(ctx.brutos)
    revisao_da_tarefa, exercitados = ler_tarefa(ctx.protocolo / "tarefas" / f"{execucao.tarefa}.md")
    revisao = None
    if execucao.condicao != "1":
        revisao = json.loads((pasta / "metadados.json").read_text()).get("revisao_inicial")
        if revisao != revisao_da_tarefa:
            raise ValueError(f"{pasta}: revisão {revisao} diferente da tarefa ({revisao_da_tarefa})")
    diff, removidos = separar_diff(_ler_diff(pasta))
    registro = [{"caminho": "", "linha": "", "acao": "trecho do diff removido", "texto": r} for r in removidos]

    trabalho.mkdir(parents=True)
    copia = trabalho / "copia"
    commit = refazer(diff, copia, ctx.origens.get(execucao.repo) if revisao else None, revisao)
    for caminho in arquivos_mudados(copia, commit):
        registro += [
            {"caminho": caminho, "linha": n, "acao": "linha removida", "texto": t}
            for n, t in tirar_assinaturas(copia, commit, caminho)
        ]
    caminhos = arquivos_mudados(copia, commit)
    diff_limpo = _git("diff", "--cached", "--binary", "--no-color", commit, cwd=copia)

    item = destino / identificador
    (item / "arquivos").mkdir(parents=True)
    (item / "tarefa.txt").write_text(f"{execucao.tarefa}\n")
    (item / "revisao.txt").write_text(f"{REPOSITORIOS[execucao.repo]}/tree/{revisao_da_tarefa}\n")
    (item / "mudancas.diff").write_text(diff_limpo)
    (item / "ficha.md").write_text(preencher_ficha(ctx.ficha, identificador, exercitados))
    for caminho in caminhos:
        if (copia / caminho).exists() or (copia / caminho).is_symlink():
            _copiar(copia / caminho, item / "arquivos" / caminho)
    registro += [
        {"caminho": c, "linha": onde, "acao": "revisar", "texto": t} for c, onde, t in achados(diff_limpo, caminhos)
    ]
    shutil.rmtree(trabalho)
    return [{"identificador": identificador, **linha} for linha in registro]


# --- passo 5, gravar -------------------------------------------------------------


def fixar_datas(pasta: Path) -> None:
    for raiz, pastas, arquivos in os.walk(pasta, topdown=False):
        for nome in [*arquivos, *pastas]:
            os.utime(Path(raiz) / nome, (DATA_FIXA, DATA_FIXA), follow_symlinks=False)
    os.utime(pasta, (DATA_FIXA, DATA_FIXA))


def _gravar_csv(caminho: Path, colunas: list[str], linhas: list[dict]) -> None:
    with caminho.open("w", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(linhas)


def gravar_chave(pasta: Path, chave: dict[str, Execucao], treino: set[str], registro: list[dict], resumo: dict) -> None:
    linhas = [
        {
            "identificador": identificador,
            "repo": e.repo,
            "tarefa": e.tarefa,
            "condicao": e.condicao,
            "agente": e.agente,
            "execucao": e.execucao,
            "treino": "1" if identificador in treino else "",
        }
        for identificador, e in chave.items()
    ]
    _gravar_csv(pasta / "mapeamento-cego.csv", COLUNAS_MAPEAMENTO, linhas)
    _gravar_csv(pasta / "registro-limpeza.csv", COLUNAS_REGISTRO, registro)
    (pasta / "preparo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n")


def _dentro(caminho: Path, pasta: Path) -> bool:
    return caminho.resolve().is_relative_to(pasta.resolve())


def conferir_destinos(saida: Path, chave: Path) -> None:
    """O pacote e a chave ficam fora do repositório, separados um do outro e sem sobrescrever nada."""
    for nome, pasta in (("--saida", saida), ("--chave", chave)):
        if _dentro(pasta, RAIZ):
            raise ValueError(f"{nome} fica dentro do repositório ({RAIZ}), e o material não entra nele")
        if pasta.exists():
            raise ValueError(f"{nome} já existe ({pasta}). O script não sobrescreve um pacote")
    if _dentro(chave, saida) or _dentro(saida, chave):
        raise ValueError("a chave precisa ficar fora da pasta do pacote, e o pacote fora da pasta da chave")


def preparar(args: argparse.Namespace) -> dict:
    conferir_destinos(args.saida, args.chave)
    execucoes = ler_subamostra(args.subamostra)
    conferir_coleta(execucoes, args.brutos)
    validas = {e for e in execucoes if produziu_codigo(e.pasta(args.brutos))}
    escolhidas = escolher_avaliadas(execucoes, validas)

    semente = args.semente if args.semente is not None else secrets.randbits(63)
    rng = random.Random(semente)
    treino = sortear_treino(execucoes, validas, set(escolhidas), rng)
    identificadores = sortear_identificadores(len(escolhidas) + len(treino), rng)
    chave = dict(zip(identificadores, [*escolhidas, *treino]))
    ids_avaliadas, ids_treino = identificadores[: len(escolhidas)], identificadores[len(escolhidas) :]
    ordens = {
        "pacote-cego": ("ordem.txt", rng.sample(ids_avaliadas, len(ids_avaliadas))),
        "pacote-treino": ("ordem-treino.txt", rng.sample(ids_treino, len(ids_treino))),
    }
    precisa = {e.repo for e in chave.values() if e.condicao != "1"} - set(args.origem)
    if precisa:
        raise ValueError(f"falta --origem para o repositório {', '.join(sorted(precisa))}")

    ficha = (args.protocolo / "avaliacao" / "ficha-avaliacao.md").read_text()
    ctx = Contexto(args.brutos, args.protocolo, args.origem, ficha)
    registro: list[dict] = []
    args.base.mkdir(parents=True, exist_ok=True)
    args.saida.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="vv-cego-", dir=args.base) as trabalho:
        for pacote, (nome_da_ordem, ordem) in ordens.items():
            destino = args.saida / pacote
            destino.mkdir()
            # A ordem de gravação é a ordem de apresentação, que quem avalia já conhece.
            for identificador in ordem:
                registro += montar_item(
                    chave[identificador], identificador, destino, Path(trabalho) / identificador, ctx
                )
            (destino / nome_da_ordem).write_text("".join(f"{i}\n" for i in ordem))
    fixar_datas(args.saida)

    resumo = {
        "semente": semente,
        "data": agora(),
        "subamostra_sha256": hashlib.sha256(args.subamostra.read_bytes()).hexdigest(),
        "avaliadas": len(ids_avaliadas),
        "treino": len(ids_treino),
        **resumo_da_escolha(execucoes, escolhidas),
        "linhas_para_revisar": sum(linha["acao"] == "revisar" for linha in registro),
    }
    args.chave.mkdir(parents=True)
    gravar_chave(args.chave, chave, set(ids_treino), registro, resumo)
    return resumo


def _origem(texto: str) -> tuple[str, str]:
    repo, separador, caminho = texto.partition("=")
    if not separador or repo not in REPOSITORIOS:
        raise argparse.ArgumentTypeError(f"use repo=CLONE, com repo em {sorted(REPOSITORIOS)}")
    return repo, str(Path(caminho).expanduser())


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--subamostra", type=Path, default=RAIZ / "dados" / "processados" / "subamostra.csv")
    parser.add_argument("--brutos", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--protocolo", type=Path, default=RAIZ / "protocolo")
    parser.add_argument(
        "--origem", type=_origem, action="append", default=[], help="clone local do projeto, como a=~/clones/fs"
    )
    parser.add_argument("--saida", type=Path, required=True, help="pasta nova, fora do repositório, para os pacotes")
    parser.add_argument("--chave", type=Path, required=True, help="pasta nova, fora do repositório e do pacote")
    parser.add_argument("--semente", type=int, help="sem ela, o script sorteia uma e a grava na chave")
    parser.add_argument("--base", type=Path, default=BASE_PADRAO, help="onde ficam as cópias de trabalho")
    return parser


def main(argv: list[str] | None = None) -> dict:
    args = construir_parser().parse_args(argv)
    args.origem = dict(args.origem)
    try:
        resumo = preparar(args)
    except (ValueError, RuntimeError) as erro:
        sys.exit(f"erro: {erro}")
    print(
        f"{resumo['avaliadas']} avaliadas e {resumo['treino']} de treino em {args.saida}. "
        f"Chave e semente em {args.chave}. Linhas para revisar: {resumo['linhas_para_revisar']}."
    )
    return resumo


if __name__ == "__main__":
    main()
