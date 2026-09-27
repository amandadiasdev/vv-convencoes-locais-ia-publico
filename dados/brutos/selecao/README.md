# Evidências da seleção dos repositórios

Saídas completas das verificações locais de cada candidato, na revisão de
leitura registrada em `protocolo/criterios-referencia/`.

Os caminhos absolutos da máquina onde as verificações rodaram foram trocados por
`<pasta-local>` (cópias dos repositórios e ambientes) e `<python-do-uv>` (o
Python instalado pelo `uv`). Nenhuma outra alteração foi feita nas saídas.

## Comandos usados no `filesystem_spec`

- Ruff 0.14.3, a versão fixada no `.pre-commit-config.yaml` do projeto:
  `ruff check .` e `ruff format --check .`
- `cloc` 2.06, só no código de produção:
  `cloc fsspec --exclude-dir=tests --not-match-f='^conftest\.py$' --include-lang=Python`
- Suíte no ambiente do job `pytest-win` da integração contínua do projeto
  (Python 3.13, pacotes de `ci/environment-win.yml` e `pip install -e .[test]`),
  sem rede, três vezes seguidas:
  `CIRUN=true unshare -rn sh -c "ip link set lo up && pytest -v -p no:cacheprovider"`

O `unshare -rn` roda a suíte num espaço de rede isolado, só com a interface
local (`lo`), para que nenhum teste alcance a internet.

## Comandos usados no `novelWriter`

- Ruff 0.16.8, a versão travada no `uv.lock` do projeto: `ruff check .` e
  `ruff format --check .`
- `cloc` 2.06, só no código de produção:
  `cloc novelwriter --include-lang=Python`
- Suíte no ambiente do job `testLinux` da integração contínua do projeto, com
  Python 3.14: pacote de sistema `qttools5-dev-tools`,
  `uv sync --no-dev --group test`, `pkgutils.py qtlrelease` (saída em
  `qtlrelease.txt`) e `pkgutils.py sample`. Depois, sem rede, três vezes
  seguidas:
  `QT_QPA_PLATFORM=offscreen unshare -rn sh -c "ip link set lo up && coverage run -m pytest -v --timeout=60 -p no:cacheprovider"`
