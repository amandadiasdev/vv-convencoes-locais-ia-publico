#!/usr/bin/env bash
# Linha de base das tarefas exploratórias (exploratorio/README.md), fora do protocolo.
#
# Uso, a partir da raiz deste repositório, num Linux com git, uv e o unshare liberado:
#
#     bash exploratorio/linha_base.sh [tarefa ...]
#
# Sem argumentos, faz a-6, a-8, b-6, b-7 e b-8. A a-5 já tem linha de base.
# Segue o scripts/linha_base.sh do estudo. A usa o ambiente ~/venvs/teste-a. Cada
# tarefa de B ganha o ambiente ~/venvs/teste-<tarefa>, com Python 3.14.4, os
# pacotes do uv.lock da revisão inicial (uv export --frozen --no-dev --group test)
# e o setuptools 82.0.1 do estudo. As saídas vão para dados/exploratorio/linha-base/
# e dados/exploratorio/linha-base.csv.
set -euo pipefail

REPO=$(pwd)
BASE=${BASE:-/var/tmp/vv-exploratorio-lb}
VENVS=${VENVS:-$HOME/venvs}
ORIGEM_A=$(cd ../repositorios-experimento/filesystem_spec && pwd)
ORIGEM_B=$(cd ../repositorios-experimento/novelWriter && pwd)
SAIDA=$REPO/dados/exploratorio/linha-base
PY314=${PY314:-$(uv python find 3.14.4)}

# tarefa, projeto, revisão inicial e versão do Ruff (pre-commit em A, uv.lock em B)
TAREFAS="
a-6 a 9ff7b20e47994dc9ec7867654425993f040f5b9e 0.14.3
a-8 a 669de5e157cd3ce3f9bf71c7bceb7bb31c8c7a55 0.14.3
b-6 b dd40e6d9169fe2d6d5c07d4eeab4a36a3b362954 0.16.10
b-7 b d41f3c6d76bf4bfd225604e96e33d367b16ead56 0.16.8
b-8 b 7c5deeacdd985e6db15f7f2246bbb88a2a5f3901 0.16.8
"
SUITE_A='CIRUN=true unshare -rn sh -c "ip link set lo up && pytest -v -p no:cacheprovider --junitxml={junit}"'
SUITE_B='QT_QPA_PLATFORM=offscreen unshare -rn sh -c "ip link set lo up && coverage run -m pytest -v --timeout=60 -p no:cacheprovider --junitxml={junit}"'
PEDIDAS=" ${*:-a-6 a-8 b-6 b-7 b-8} "

rm -rf "$BASE" && mkdir -p "$BASE"
git clone -q --no-checkout "$ORIGEM_A" "$BASE/a"
git clone -q --no-checkout "$ORIGEM_B" "$BASE/b"

while read -r tarefa projeto revisao ruff; do
  [[ -z $tarefa || $PEDIDAS != *" $tarefa "* ]] && continue
  copia=$BASE/$tarefa/copia
  git -C "$BASE/$projeto" worktree add -q --detach "$copia" "$revisao"
  mkdir -p "$SAIDA/$tarefa"
  if [[ $projeto == a ]]; then
    ambiente=$VENVS/teste-a
    suite=$SUITE_A
  else
    ambiente=$VENVS/teste-$tarefa
    suite=$SUITE_B
    rm -rf "$ambiente"
    uv venv -q --python "$PY314" "$ambiente"
    (cd "$copia" && uv export -q --frozen --no-dev --group test --no-hashes --no-emit-project -o "$BASE/$tarefa/requisitos.txt")
    uv pip install -q --python "$ambiente/bin/python" -r "$BASE/$tarefa/requisitos.txt" setuptools==82.0.1
  fi
  uv pip install -q --python "$ambiente/bin/python" --no-deps --no-build-isolation -e "$copia"
  if [[ $projeto == b ]]; then
    (cd "$copia" && PATH=$ambiente/bin:$PATH python pkgutils.py qtlrelease) >/dev/null 2>&1
    (cd "$copia" && PATH=$ambiente/bin:$PATH python pkgutils.py sample) >/dev/null 2>&1
  fi
  uv pip freeze --python "$ambiente/bin/python" | sed "s#$BASE#<pasta-local>#g" >"$SAIDA/$tarefa/ambiente.txt"
  PATH=$ambiente/bin:$PATH python "$REPO/scripts/linha_base.py" medir --copia "$copia" --revisao "$revisao" \
    --ruff "uvx ruff@$ruff" --saida "$SAIDA/$tarefa" --pasta-local "$BASE" --suite "$suite"
  echo "$tarefa: $(head -1 "$SAIDA/$tarefa/falhas.txt")"
done <<<"$TAREFAS"

python3 "$REPO/scripts/linha_base.py" consolidar --brutos "$SAIDA" --saida "$REPO/dados/exploratorio/linha-base.csv"
rm -rf "$BASE"
cat "$REPO/dados/exploratorio/linha-base.csv"
