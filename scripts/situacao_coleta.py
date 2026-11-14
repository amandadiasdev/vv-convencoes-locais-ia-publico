"""Situação da coleta: execuções válidas, tentativas inválidas e próxima execução.

Uso, da raiz do repositório:

    python3 scripts/situacao_coleta.py [--brutos dados/brutos] \\
        [--ordem dados/processados/ordem-blocos.csv] [--agente A] [--csv [ARQUIVO]]

Lê a pasta `dados/brutos/` e a ordem sorteada dos blocos (protocolo, Seções 4.3 e
17) e mostra, por agente e bloco, cada execução com uma destas situações:

- `válida`: a pasta da execução já tem `metadados.json`.
- `N inválida(s)`: ainda sem execução válida, com tentativas inválidas em
  `dados/brutos/tentativas-invalidas/`.
- `PARADA`: três tentativas inválidas, à espera da decisão do grupo (Seção 19).
- `pendente`: nada foi rodado.

No fim, lista as células paradas e a próxima execução de cada agente. A próxima é
a primeira posição sem execução válida do primeiro bloco começado e não terminado,
ou, sem bloco começado, do primeiro bloco ainda não começado na ordem do arquivo.
Um bloco cuja próxima posição está parada fica para depois da decisão do grupo.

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

import validade

RAIZ = Path(__file__).resolve().parents[1]
CSV_PADRAO = RAIZ / "dados" / "processados" / "tentativas-invalidas.csv"
COLUNAS_CSV = ["agente", "repo", "tarefa", "condicao", "execucao", "tentativa", "motivo"]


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
        return f"{self.invalidas} inválida(s)" if self.invalidas else "pendente"

    @property
    def opcoes(self) -> str:
        return (
            f"--repo {self.repo} --tarefa {self.tarefa} --condicao {self.condicao} "
            f"--agente {self.agente} --execucao {self.execucao}"
        )


Bloco = list[Posicao]


def ler_ordem(caminho: Path) -> list[dict]:
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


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


def linhas_do_relatorio(por_agente: dict[str, list[Bloco]]) -> list[str]:
    linhas = []
    for agente, lista in por_agente.items():
        completos = sum(all(p.valida for p in bloco) for bloco in lista)
        validas = sum(p.valida for bloco in lista for p in bloco)
        total = sum(len(bloco) for bloco in lista)
        linhas += ["", f"== {agente}: {validas} de {total} execuções válidas, {completos} de {len(lista)} blocos"]
        for bloco in lista:
            cabeca = f"{bloco[0].tarefa} execução {bloco[0].execucao}"
            linhas.append(f"  {cabeca:<18} " + " | ".join(f"c{p.condicao} {p.situacao}" for p in bloco))
    paradas = [p for lista in por_agente.values() for bloco in lista for p in bloco if p.parada]
    linhas += ["", "Células paradas para revisão do grupo (protocolo, Seção 19):"]
    linhas += [f"  {p.opcoes}" for p in paradas] or ["  nenhuma"]
    linhas += ["", "Próxima execução de cada agente, na ordem dos blocos:"]
    for agente, lista in por_agente.items():
        seguinte = proxima(lista)
        linhas.append(f"  {agente}: {seguinte.opcoes}" if seguinte else f"  {agente}: nenhuma execução pode rodar")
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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--brutos", type=Path, default=RAIZ / "dados" / "brutos")
    parser.add_argument("--ordem", type=Path, default=RAIZ / "dados" / "processados" / "ordem-blocos.csv")
    parser.add_argument("--agente", help="mostra só este agente")
    parser.add_argument(
        "--csv", type=Path, nargs="?", const=CSV_PADRAO, help=f"grava as tentativas inválidas (padrão: {CSV_PADRAO})"
    )
    args = parser.parse_args(argv)
    por_agente = blocos(ler_ordem(args.ordem), args.brutos)
    if args.agente:
        if args.agente not in por_agente:
            parser.error(f"agente sem blocos na ordem: {args.agente}")
        por_agente = {args.agente: por_agente[args.agente]}
    linhas = linhas_do_relatorio(por_agente)
    invalidas = tentativas_invalidas(args.brutos)
    linhas += ["", f"Tentativas inválidas gravadas: {len(invalidas)}"]
    if args.csv:
        gravar_csv(args.csv, invalidas)
        linhas.append(f"CSV gravado em {args.csv}")
    print("\n".join(linhas).lstrip("\n"))
    return linhas


if __name__ == "__main__":
    main()
