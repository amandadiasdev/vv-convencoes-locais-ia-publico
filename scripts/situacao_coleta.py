"""Situação da coleta: execuções válidas, tentativas inválidas e próxima execução.

Uso, da raiz do repositório:

    python3 scripts/situacao_coleta.py [--brutos dados/brutos] \\
        [--ordem dados/processados/ordem-blocos.csv] [--agente A] [--csv [ARQUIVO]] [--sem-cor]

Lê a pasta `dados/brutos/` e a ordem sorteada dos blocos (protocolo, Seções 4.3 e
17) e mostra, por agente, os contadores (execuções válidas, blocos completos,
tentativas inválidas e células paradas) e cada bloco com a situação de cada
execução:

- `válida`, em verde: a pasta da execução já tem `metadados.json`.
- `N inválida(s)`, em amarelo: ainda sem execução válida, com tentativas
  inválidas em `dados/brutos/tentativas-invalidas/`.
- `PARADA`, em vermelho: três tentativas inválidas, à espera da decisão do grupo
  (Seção 19).
- `pendente`, em cinza: nada foi rodado.

No fim, lista as células paradas e a próxima execução de cada agente, com o
comando do `executar.py` montado até onde a ordem dos blocos permite. A próxima é
a primeira posição sem execução válida do primeiro bloco começado e não terminado,
ou, sem bloco começado, do primeiro bloco ainda não começado na ordem do arquivo.
Um bloco cuja próxima posição está parada fica para depois da decisão do grupo.

As cores só entram quando a saída é um terminal e `NO_COLOR` não está definida.
`--sem-cor` desliga as cores mesmo no terminal.

Com `--csv`, grava também uma linha por tentativa inválida (agente, repo, tarefa,
condicao, execucao, tentativa, motivo), por padrão em
`dados/processados/tentativas-invalidas.csv`. O `scripts/analise.py` lê esse
arquivo para a tabela de tentativas inválidas por agente, condição e motivo.
Usa só a biblioteca padrão.
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import terminal
import validade

RAIZ = Path(__file__).resolve().parents[1]
ORDEM_PADRAO = RAIZ / "dados" / "processados" / "ordem-blocos.csv"
# Onde o `scripts/gerar_enunciados.py` grava os enunciados, por padrão.
ENUNCIADOS = Path("/var/tmp/vv-enunciados")
CORES_DA_SITUACAO = {"válida": ("verde",), "PARADA": ("vermelho", "negrito"), "pendente": ("cinza",)}
CSV_PADRAO = RAIZ / "dados" / "processados" / "tentativas-invalidas.csv"
COLUNAS_CSV = ["agente", "repo", "tarefa", "condicao", "execucao", "tentativa", "motivo"]
# O `ordem-blocos.csv` foi sorteado com dois agentes, e a coleta rodou só o Claude Code
# (protocolo, Seção 25). As linhas do outro agente ficam no arquivo e fora do relatório.
AGENTES = ("claude-code",)


@dataclass(frozen=True)
class Posicao:
    """Uma execução da ordem dos blocos, com a situação dela em `dados/brutos/`."""

    agente: str
    repo: str
    tarefa: str
    execucao: str
    condicao: str
    valida: bool
    invalidas: int

    @property
    def parada(self) -> bool:
        return not self.valida and self.invalidas >= validade.LIMITE_DE_INVALIDAS

    @property
    def situacao(self) -> str:
        if self.valida:
            return "válida"
        if self.parada:
            return "PARADA"
        return terminal.contagem(self.invalidas, "inválida", "inválidas") if self.invalidas else "pendente"

    @property
    def descricao(self) -> str:
        return f"{self.tarefa}, condição {self.condicao}, execução {self.execucao}"

    @property
    def opcoes(self) -> str:
        return (
            f"--repo {self.repo} --tarefa {self.tarefa} --condicao {self.condicao} "
            f"--agente {self.agente} --execucao {self.execucao}"
        )


Bloco = list[Posicao]


def ler_ordem(caminho: Path) -> list[dict]:
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return [linha for linha in csv.DictReader(arquivo) if linha["agente"] in AGENTES]


def situacao_da_linha(linha: dict, brutos: Path) -> Posicao:
    ident = (linha["repo"], linha["tarefa"], linha["condicao"], linha["agente"], linha["execucao"])
    valida = (brutos.joinpath(*ident) / "metadados.json").is_file()
    invalidas = len(validade.tentativas_registradas(validade.pasta_das_invalidas(brutos, *ident)))
    return Posicao(
        linha["agente"], linha["repo"], linha["tarefa"], linha["execucao"], linha["condicao"], valida, invalidas
    )


def blocos(ordem: list[dict], brutos: Path) -> dict[str, list[Bloco]]:
    """Os blocos de cada agente, na ordem do arquivo, com as posições em ordem."""
    por_chave: dict[tuple, list[tuple[int, Posicao]]] = {}
    for linha in ordem:
        chave = (linha["agente"], linha["repo"], linha["tarefa"], linha["execucao"])
        por_chave.setdefault(chave, []).append((int(linha["posicao"]), situacao_da_linha(linha, brutos)))
    saida: dict[str, list[Bloco]] = {}
    for (agente, *_), posicoes in por_chave.items():
        saida.setdefault(agente, []).append([posicao for _, posicao in sorted(posicoes, key=lambda par: par[0])])
    return saida


def comecado(bloco: Bloco) -> bool:
    return any(p.valida or p.invalidas for p in bloco)


def proxima(blocos_do_agente: list[Bloco]) -> Posicao | None:
    """A próxima execução a rodar, ou `None` quando não sobra nenhuma que possa rodar."""
    abertos = [bloco for bloco in blocos_do_agente if not all(p.valida for p in bloco)]
    for bloco in sorted(abertos, key=lambda b: not comecado(b)):
        seguinte = next(p for p in bloco if not p.valida)
        if not seguinte.parada:
            return seguinte
    return None


def contadores(lista: list[Bloco]) -> dict:
    """Execuções válidas, blocos completos, tentativas inválidas e células paradas de um agente."""
    posicoes = [p for bloco in lista for p in bloco]
    return {
        "validas": sum(p.valida for p in posicoes),
        "total": len(posicoes),
        "completos": sum(all(p.valida for p in bloco) for bloco in lista),
        "blocos": len(lista),
        "invalidas": sum(p.invalidas for p in posicoes),
        "paradas": sum(p.parada for p in posicoes),
    }


def coleta_do_agente(brutos: Path, agente: str, ordem: Path = ORDEM_PADRAO) -> dict | None:
    """Contadores e próxima execução de um agente, para o resumo do `executar.py`."""
    if not ordem.is_file():
        return None
    lista = blocos(ler_ordem(ordem), brutos).get(agente)
    if not lista:
        return None
    seguinte = proxima(lista)
    return contadores(lista) | {"proxima": seguinte.descricao if seguinte else None}


def comando_da_proxima(p: Posicao) -> list[str]:
    """O comando do `executar.py` para a posição, com `< >` no que a ordem não informa."""
    enunciado = ENUNCIADOS / (f"{p.tarefa}-condicao-1.txt" if p.condicao == "1" else f"{p.tarefa}.txt")
    partes = [
        f"python3 scripts/executar.py {p.opcoes}",
        f"--executor <P4|P5|P6> --modelo <modelo> --enunciado {enunciado}",
    ]
    if p.condicao != "1":
        partes.append(f"--origem <clone do repositório {p.repo}> --revisao-inicial <revisão da {p.tarefa}>")
    if p.condicao == "3":
        partes.append(f"--agents-md protocolo/agents-md/repositorio-{p.repo}.md")
    linhas = [f"   {partes[0]}"] + [f"     {parte}" for parte in partes[1:]]
    return [f"{linha} \\" for linha in linhas[:-1]] + linhas[-1:]


def _celula(p: Posicao, destaque: bool, pintar: terminal.Pintor) -> str:
    texto = f"c{p.condicao} {p.situacao}".ljust(15)
    if destaque:
        return pintar(texto, "ciano", "negrito")
    return pintar(texto, *CORES_DA_SITUACAO.get(p.situacao, ("amarelo",)))


def _secao_do_agente(agente: str, lista: list[Bloco], pintar: terminal.Pintor) -> list[str]:
    numeros = contadores(lista)
    paradas = str(numeros["paradas"])
    linhas = ["", pintar(f" {agente}", "negrito"), terminal.faixa("-")]
    linhas += [
        terminal.campo("Válidas", f"{numeros['validas']} de {numeros['total']}", 21),
        terminal.campo("Blocos completos", f"{numeros['completos']} de {numeros['blocos']}", 21),
        terminal.campo("Tentativas inválidas", str(numeros["invalidas"]), 21),
        terminal.campo(
            "Células paradas", pintar(paradas, "vermelho", "negrito") if numeros["paradas"] else paradas, 21
        ),
        terminal.faixa("-"),
    ]
    seguinte = proxima(lista)
    for indice, bloco in enumerate(lista):
        if indice and bloco[0].repo != lista[indice - 1][0].repo:
            linhas.append("")
        celulas = "".join(_celula(p, p is seguinte, pintar) for p in bloco)
        marca = pintar("<- próxima", "ciano", "negrito") if seguinte in bloco else ""
        linhas.append(f" {bloco[0].tarefa} execução {bloco[0].execucao}   {celulas}{marca}".rstrip())
    return linhas


def _titulo(texto: str, pintar: terminal.Pintor) -> list[str]:
    return ["", terminal.faixa(), pintar(f" {texto}", "negrito"), terminal.faixa()]


def linhas_do_relatorio(por_agente: dict[str, list[Bloco]], pintar: terminal.Pintor | None = None) -> list[str]:
    pintar = pintar or terminal.Pintor(False)
    linhas = []
    for agente, lista in por_agente.items():
        linhas += _secao_do_agente(agente, lista, pintar)
    paradas = [p for lista in por_agente.values() for bloco in lista for p in bloco if p.parada]
    linhas += _titulo("CÉLULAS PARADAS PARA REVISÃO DO GRUPO (protocolo, Seção 19)", pintar)
    linhas += [pintar(f" {p.opcoes}", "vermelho") for p in paradas] or [" nenhuma"]
    linhas += _titulo("PRÓXIMA EXECUÇÃO DE CADA AGENTE, NA ORDEM DOS BLOCOS", pintar)
    for agente, lista in por_agente.items():
        seguinte = proxima(lista)
        if not seguinte:
            linhas.append(pintar(f" {agente}: nenhuma execução pode rodar", "vermelho", "negrito"))
            continue
        linhas.append(pintar(f" {agente}: {seguinte.descricao}", "ciano", "negrito"))
        linhas += comando_da_proxima(seguinte)
    linhas.append(" Troque o que está entre < > antes de rodar.")
    return linhas


def tentativas_invalidas(brutos: Path) -> list[dict]:
    """Uma linha por tentativa inválida gravada, com o motivo dos metadados."""
    raiz = brutos / validade.PASTA_DAS_INVALIDAS
    linhas = []
    for metadados in raiz.glob("*/*/*/*/*/tentativa-*/metadados.json"):
        pasta = metadados.parent
        repo, tarefa, condicao, agente, execucao, _ = pasta.relative_to(raiz).parts
        achado = validade.PADRAO_DA_TENTATIVA.fullmatch(pasta.name)
        if not achado:
            continue
        linhas.append(
            {"agente": agente, "repo": repo, "tarefa": tarefa, "condicao": condicao, "execucao": execucao}
            | {"tentativa": int(achado.group(1)), "motivo": validade.motivo_gravado(pasta)}
        )
    return sorted(linhas, key=lambda linha: tuple(linha[coluna] for coluna in COLUNAS_CSV))


def gravar_csv(caminho: Path, linhas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS_CSV, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def main(argv: list[str] | None = None) -> list[str]:
    parser = terminal.ParserLegivel(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--brutos", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--ordem", type=Path, default=ORDEM_PADRAO)
    parser.add_argument("--agente", help="mostra só este agente")
    parser.add_argument(
        "--csv", type=Path, nargs="?", const=CSV_PADRAO, help=f"grava as tentativas inválidas (padrão: {CSV_PADRAO})"
    )
    parser.add_argument("--sem-cor", action="store_true", help="desliga as cores mesmo no terminal")
    args = parser.parse_args(argv)
    pintar = terminal.Pintor(terminal.cores_ligadas(args.sem_cor))
    por_agente = blocos(ler_ordem(args.ordem), args.brutos)
    if args.agente:
        if args.agente not in por_agente:
            parser.error(f"agente sem blocos na ordem: {args.agente}")
        por_agente = {args.agente: por_agente[args.agente]}
    cabecalho = [terminal.faixa(), pintar(" SITUAÇÃO DA COLETA", "negrito")]
    cabecalho += [terminal.campo("Pasta", terminal.caminho_curto(args.brutos), 6)]
    cabecalho += [terminal.campo("Ordem", terminal.caminho_curto(args.ordem), 6)]
    linhas = [*cabecalho, terminal.faixa(), *linhas_do_relatorio(por_agente, pintar)]
    invalidas = tentativas_invalidas(args.brutos)
    linhas += ["", terminal.faixa(), f" Tentativas inválidas gravadas: {len(invalidas)}"]
    if args.csv:
        gravar_csv(args.csv, invalidas)
        linhas.append(f" CSV gravado em {args.csv}")
    linhas.append(terminal.faixa())
    print("\n".join(linhas))
    return linhas


if __name__ == "__main__":
    main()
