"""Gera os arquivos de enunciado que o `scripts/executar.py` envia ao agente.

Para cada tarefa de `protocolo/tarefas/`, grava dois arquivos em `--destino`:

- `<tarefa>.txt`, com o bloco "Enunciado entregue ao agente", para as condições
  2 e 3;
- `<tarefa>-condicao-1.txt`, com o mesmo bloco seguido do bloco "Informações
  mínimas da condição 1", para a condição 1.

O texto de cada bloco é o das linhas de citação (`>`) do Markdown, sem o `>`.
No fim, o script mostra o sha256 de cada arquivo, para conferir que as duas
pessoas que executam sessões enviam os mesmos bytes ao agente.
"""

import argparse
import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TAREFAS = RAIZ / "protocolo" / "tarefas"
DESTINO_PADRAO = Path("/var/tmp/vv-enunciados")
ENUNCIADO = "Enunciado entregue ao agente"
CONDICAO_1 = "Informações mínimas da condição 1"


def bloco(texto: str, titulo: str) -> str:
    """Linhas de citação da seção `## <titulo>`, sem o `>`, terminadas por uma quebra de linha."""
    marcador = f"## {titulo}\n"
    if marcador not in texto:
        raise ValueError(f"a tarefa não tem a seção {titulo!r}")
    secao = texto.split(marcador, 1)[1].split("\n## ", 1)[0]
    linhas = [linha for linha in secao.splitlines() if linha.startswith(">")]
    return "\n".join(linha[2:] if linha.startswith("> ") else linha[1:] for linha in linhas).strip() + "\n"


def enunciados(arquivo: Path) -> dict[str, str]:
    """Nome do arquivo de saída e texto, para as duas variantes de uma tarefa."""
    texto = arquivo.read_text(encoding="utf-8").replace("\r\n", "\n")
    principal = bloco(texto, ENUNCIADO)
    return {
        f"{arquivo.stem}.txt": principal,
        f"{arquivo.stem}-condicao-1.txt": principal + "\n" + bloco(texto, CONDICAO_1),
    }


def gerar(destino: Path, tarefas: Path = TAREFAS) -> dict[str, str]:
    """Grava os enunciados de todas as tarefas e devolve o sha256 de cada arquivo."""
    destino.mkdir(parents=True, exist_ok=True)
    resumos = {}
    for arquivo in sorted(tarefas.glob("[ab]-*.md")):
        for nome, texto in enunciados(arquivo).items():
            dados = texto.encode("utf-8")
            (destino / nome).write_bytes(dados)
            resumos[nome] = hashlib.sha256(dados).hexdigest()
    return resumos


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--destino", type=Path, default=DESTINO_PADRAO)
    args = parser.parse_args(argv)
    for nome, resumo in gerar(args.destino).items():
        print(f"{resumo}  {args.destino / nome}")


if __name__ == "__main__":
    main()
