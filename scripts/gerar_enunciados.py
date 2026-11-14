"""Gera os arquivos de enunciado que o `executar.py` envia ao agente.

Uso:
    python3 scripts/gerar_enunciados.py [--tarefas protocolo/tarefas] [--saida /var/tmp/vv-enunciados]

Para cada tarefa (`a-1.md` a `b-4.md`), grava dois arquivos:

- `<tarefa>.txt`, com o bloco "Enunciado entregue ao agente", usado nas
  condições 2 e 3.
- `<tarefa>-condicao-1.txt`, com o mesmo bloco seguido do bloco "Informações
  mínimas da condição 1", usado na condição 1 (protocolo, seção 21).

O texto sai das citações (`> `) de cada bloco, sem o sinal de citação, e é o
texto exato que o agente recebe. Gerar os arquivos por script evita que uma
cópia feita à mão mude o enunciado entre execuções.
"""

import argparse
import hashlib
from pathlib import Path

ENUNCIADO = "Enunciado entregue ao agente"
CONDICAO_1 = "Informações mínimas da condição 1"


def bloco(texto: str, titulo: str) -> str:
    """Texto citado (`> `) da seção `## titulo`, sem o sinal de citação."""
    marca = f"## {titulo}\n"
    if marca not in texto:
        raise ValueError(f"seção ausente: {titulo}")
    secao = texto.split(marca, 1)[1].split("\n## ", 1)[0]
    linhas = [
        linha[2:] if linha.startswith("> ") else linha[1:] for linha in secao.splitlines() if linha.startswith(">")
    ]
    conteudo = "\n".join(linhas).strip()
    if not conteudo:
        raise ValueError(f"seção sem texto citado: {titulo}")
    return conteudo + "\n"


def enunciados(texto: str) -> tuple[str, str]:
    """Os textos das condições 2 e 3 e da condição 1, nessa ordem."""
    principal = bloco(texto, ENUNCIADO)
    return principal, principal + "\n" + bloco(texto, CONDICAO_1)


def gerar(tarefas: Path, saida: Path) -> list[str]:
    """Grava os dois arquivos de cada tarefa e devolve uma linha por arquivo, com o sha256."""
    saida.mkdir(parents=True, exist_ok=True)
    linhas = []
    for arquivo in sorted(tarefas.glob("[ab]-[0-9].md")):
        nome = arquivo.stem
        demais, condicao_1 = enunciados(arquivo.read_text(encoding="utf-8"))
        for destino, conteudo in ((saida / f"{nome}.txt", demais), (saida / f"{nome}-condicao-1.txt", condicao_1)):
            destino.write_text(conteudo, encoding="utf-8")
            resumo = hashlib.sha256(conteudo.encode("utf-8")).hexdigest()
            linhas.append(f"{resumo}  {destino}")
    return linhas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tarefas", type=Path, default=Path("protocolo/tarefas"))
    parser.add_argument("--saida", type=Path, default=Path("/var/tmp/vv-enunciados"))
    args = parser.parse_args()
    for linha in gerar(args.tarefas, args.saida):
        print(linha)


if __name__ == "__main__":
    main()
