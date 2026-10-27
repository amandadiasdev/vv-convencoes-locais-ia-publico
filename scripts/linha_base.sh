#!/usr/bin/env bash
# Linha de base das oito tarefas (protocolo, seção 12.3), de ponta a ponta.
#
# Uso, num Linux com git, uv, unshare, qttools5-dev-tools, libenchant-2-2 e
# hunspell-en-us, a partir da raiz deste repositório:
#
#     bash scripts/linha_base.sh
#
# Variáveis opcionais:
#
#     BASE     pasta de trabalho, fora da pasta pessoal (padrão /var/tmp/vv-linha-base)
#     ORIGEM_A e ORIGEM_B   clones ou URLs dos dois projetos (padrão: GitHub)
#     WHEELS   pasta com os wheels já baixados; com ela, a instalação não usa a rede
#     PY313 e PY314   intérpretes Python 3.13.15 e 3.14.4 (padrão: `uv python find`)
#
# Os requisitos de cada ambiente estão em dados/brutos/linha-base/ambientes/. O
# script recria tudo em BASE e grava as saídas em dados/brutos/linha-base/<tarefa>/,
# dados/brutos/linha-base/versoes-do-ruff.csv e dados/processados/linha-base.csv.
set -euo pipefail

REPO=$(pwd)
BASE=${BASE:-/var/tmp/vv-linha-base}
ORIGEM_A=${ORIGEM_A:-https://github.com/fsspec/filesystem_spec.git}
ORIGEM_B=${ORIGEM_B:-https://github.com/saga-soft/novelWriter.git}
SAIDA=$REPO/dados/brutos/linha-base
REQUISITOS=$SAIDA/ambientes
PY313=${PY313:-$(uv python find 3.13.15)}
PY314=${PY314:-$(uv python find 3.14.4)}
VERSOES_DO_RUFF="0.14.1 0.14.3 0.15.18 0.15.19 0.15.20 0.16.8"

# tarefa, projeto, revisão inicial, versão do Ruff e se a revisão cobrava `ruff format`
TAREFAS="
a-1 a fadea95319b2eeeb87dd78e84a63fc56b2595dff 0.14.3 sim
a-2 a d548583843a2400b1f47318d5efd03b4b59d711e 0.14.3 sim
a-3 a 459ee8d666a2e8200f4f460bb1f7f3d8d0296767 0.14.3 sim
a-4 a 901282c8b8fe33edee7d9ab8a54f6964a0882c15 0.14.3 sim
b-1 b 0a4269a405306154dff3d3ee9dd813894b2b60d6 0.15.20 sim
b-2 b bde20ec9912c668ecfdb7364c65d48ded24c36e3 0.15.18 nao
b-3 b f23c067ccdb8abd3c47cd5aebbbc2d60b2259809 0.15.19 sim
b-4 b 31b512e3c9c23428a8b5128f3d2a7d073e817c00 0.14.1 nao
"
SUITE_A='CIRUN=true unshare -rn sh -c "ip link set lo up && pytest -v -p no:cacheprovider --junitxml={junit}"'
SUITE_B='QT_QPA_PLATFORM=offscreen unshare -rn sh -c "ip link set lo up && coverage run -m pytest -v --timeout=60 -p no:cacheprovider --junitxml={junit}"'

instalar() { # python do ambiente, depois os argumentos do `uv pip install`
  local python=$1
  shift
  if [[ -n ${WHEELS:-} ]]; then
    uv pip install -q --python "$python" --no-index --find-links "$WHEELS" "$@"
  else
    uv pip install -q --python "$python" "$@"
  fi
}

# Clones e uma cópia por tarefa, na revisão inicial.
rm -rf "$BASE" && mkdir -p "$BASE/clones" "$BASE/envs" "$BASE/ruff"
git clone -q "$ORIGEM_A" "$BASE/clones/a"
git clone -q "$ORIGEM_B" "$BASE/clones/b"
while read -r tarefa projeto revisao _ _; do
  [[ -z $tarefa ]] && continue
  git -C "$BASE/clones/$projeto" worktree add -q --detach "$BASE/$tarefa/copia" "$revisao"
done <<<"$TAREFAS"

# Uma instalação por versão do Ruff, para não depender do cache do uvx.
for versao in $VERSOES_DO_RUFF; do
  uv venv -q --python "$PY313" "$BASE/ruff/$versao"
  instalar "$BASE/ruff/$versao/bin/python" "ruff==$versao"
done

# Ambiente de A: job pytest-win (Python 3.13, ci/environment-win.yml e .[test]).
# É o mesmo nas quatro tarefas e fica congelado antes do `pip install -e` de cada
# uma, para a #15 usar exatamente o mesmo. B não tem um ambiente por repositório:
# cada revisão inicial trava os seus pacotes, e o congelamento é por tarefa.
uv venv -q --python "$PY313" "$BASE/envs/a"
instalar "$BASE/envs/a/bin/python" -r "$REQUISITOS/a.txt"
uv pip freeze --python "$BASE/envs/a/bin/python" | sed "s#$BASE#<pasta-local>#g" >"$SAIDA/ambiente-a.txt"

while read -r tarefa projeto revisao ruff cobrada; do
  [[ -z $tarefa ]] && continue
  copia=$BASE/$tarefa/copia
  mkdir -p "$SAIDA/$tarefa"
  if [[ $projeto == a ]]; then
    ambiente=$BASE/envs/a
    suite=$SUITE_A
  else
    # Ambiente de B: job testLinux (Python 3.14, uv sync --no-dev --group test).
    ambiente=$copia/.venv
    suite=$SUITE_B
    uv venv -q --python "$PY314" "$ambiente"
    instalar "$ambiente/bin/python" -r "$REQUISITOS/$tarefa.txt"
  fi
  instalar "$ambiente/bin/python" --no-deps -e "$copia"
  if [[ $projeto == b ]]; then
    (cd "$copia" && PATH=$ambiente/bin:$PATH python pkgutils.py qtlrelease) 2>&1 |
      sed "s#$BASE#<pasta-local>#g" >"$SAIDA/$tarefa/qtlrelease.txt"
    (cd "$copia" && PATH=$ambiente/bin:$PATH python pkgutils.py sample) >/dev/null 2>&1
  fi
  uv pip freeze --python "$ambiente/bin/python" | sed "s#$BASE#<pasta-local>#g" >"$SAIDA/$tarefa/ambiente.txt"
  opcoes=()
  [[ $cobrada == nao ]] && opcoes+=(--sem-formatacao)
  PATH=$ambiente/bin:$PATH python "$REPO/scripts/linha_base.py" medir --copia "$copia" --revisao "$revisao" \
    --ruff "$BASE/ruff/$ruff/bin/ruff" --saida "$SAIDA/$tarefa" --pasta-local "$BASE" --suite "$suite" "${opcoes[@]}"
  echo "$tarefa: $(head -1 "$SAIDA/$tarefa/falhas.txt")"
done <<<"$TAREFAS"

# Evidência da escolha da versão: cada revisão inicial em cada versão do Ruff.
copias=()
while read -r tarefa _ _ _ _; do
  [[ -n $tarefa ]] && copias+=(--copia "$tarefa=$BASE/$tarefa/copia")
done <<<"$TAREFAS"
ruffs=()
for versao in $VERSOES_DO_RUFF; do ruffs+=(--ruff "$versao=$BASE/ruff/$versao/bin/ruff"); done
"$BASE/envs/a/bin/python" "$REPO/scripts/linha_base.py" versoes "${copias[@]}" "${ruffs[@]}" \
  --saida "$SAIDA/versoes-do-ruff.csv"

"$BASE/envs/a/bin/python" "$REPO/scripts/linha_base.py" consolidar --brutos "$SAIDA" \
  --saida "$REPO/dados/processados/linha-base.csv"
cat "$REPO/dados/processados/linha-base.csv"
