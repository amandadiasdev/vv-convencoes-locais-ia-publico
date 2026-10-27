# Linha de base das oito tarefas

Medida de cada revisão inicial antes de qualquer agente (protocolo, seção 12.3; issue #25): violações do Ruff que já existiam, arquivos que já estavam fora da formatação e testes que já passavam, falhavam ou eram pulados. Um teste que já falhava aqui não é cobrado da implementação gerada.

Gerada em 27/10/2026 com `bash scripts/linha_base.sh`, num Debian 13 (WSL 2), a partir da raiz do repositório. O resumo, uma linha por tarefa, está em `dados/processados/linha-base.csv`.

## Arquivos de cada tarefa

| Arquivo                      | Conteúdo                                                                                                           |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `pyproject.toml`             | configuração extraída da revisão inicial; é a régua que a verificação automática recebe com `--config` (seção 12.1) |
| `ruff-check.json`            | violações preexistentes, com a configuração do projeto                                                             |
| `ruff-format.txt`            | saída do `ruff format --check`, com o código de saída                                                              |
| `config-externa.txt`         | confere que a configuração extraída dá as mesmas violações que a descoberta na cópia, com as regras do projeto e com todas as regras ligadas |
| `formatacao-nao-cobrada.txt` | só em b-2 e b-4: a revisão não cobrava `ruff format`, e a formatação vale `n/a`                                    |
| `pytest.txt` e `junit.xml`   | suíte completa, sem rede                                                                                           |
| `falhas.txt`                 | contagem e lista dos testes que falharam                                                                           |
| `ambiente.txt`               | pacotes do ambiente na hora da suíte (`uv pip freeze`); em A, o `ambiente-a.txt` mais o fsspec da própria revisão, instalado com `-e` |
| `qtlrelease.txt`             | só em B: geração das traduções, passo do job de testes                                                             |
| `versoes.txt`                | revisão, Ruff, Python, pytest e o comando da suíte                                                                 |

Fora das pastas das tarefas: `ambiente-a.txt`, o ambiente de A congelado antes da instalação do projeto, que é o mesmo nas quatro tarefas; `versoes-do-ruff.csv`, as oito revisões em seis versões do Ruff, que é a evidência da escolha de versão da seção 12.3; e `ambientes/`, os requisitos de cada ambiente.

A issue #25 pedia um `ambiente-a.txt` e um ambiente por repositório. Em A isso vale. Em B não existe um ambiente único: cada revisão inicial trava os seus pacotes no `uv.lock` (b-4 tem até outra versão do pytest e do PyQt6), e por isso o ambiente de B é congelado por tarefa, no `ambiente.txt` da pasta de cada uma. A #15 usa esses mesmos arquivos.

## Resultado

| Tarefa | Ruff    | Violações | Fora do formato | Passaram | Falharam | Pulados |
| ------ | ------- | --------: | --------------: | -------: | -------: | ------: |
| a-1    | 0.14.3  |         0 |               0 |    1.718 |        7 |     168 |
| a-2    | 0.14.3  |         0 |               0 |    1.703 |        7 |     167 |
| a-3    | 0.14.3  |         0 |               0 |    1.700 |        7 |     167 |
| a-4    | 0.14.3  |         0 |               0 |    1.577 |        7 |     161 |
| b-1    | 0.15.20 |         0 |               0 |      568 |        0 |       0 |
| b-2    | 0.15.18 |         0 |    158 (`n/a`) |      499 |        4 |       0 |
| b-3    | 0.15.19 |         0 |               0 |      506 |        0 |       0 |
| b-4    | 0.14.1  |         0 |    158 (`n/a`) |      466 |        0 |       0 |

A coluna "Pulados" vem do relatório JUnit, que soma os testes pulados e os `xfail`. Em a-1, por exemplo, o pytest relata 166 pulados e 2 `xfailed`, e o CSV mostra 168.

## Falhas preexistentes

- **A, 7 falhas em cada tarefa.** As mesmas da revisão de leitura (`protocolo/criterios-referencia/repositorio-a.md`): 6 testes de `test_github.py`, que chamam a API do GitHub, e `test_reference.py::test_async_cat_file_ranges`, que acessa um bucket S3. Dependem de rede.
- **b-2, 4 falhas.** `test_core_docbuild::testCoreDocBuild_OpenDocument` e três testes de `test_fmt_toodt` comparam a saída ODT com arquivos de referência. A mudança original da tarefa foi feita em três commits seguidos, no mesmo dia: a revisão inicial (`bde20ec99`) já acrescenta o estilo de linha horizontal aos exportadores, e o commit da tarefa (`63fdd3699`) atualiza os quatro arquivos de referência. Na revisão inicial, a saída tem o estilo novo e a referência ainda não, e os quatro testes falham antes de qualquer agente. Pela seção 12.4, essas falhas não são cobradas.

## Ambientes de teste

Os dois ambientes reproduzem um job da integração contínua de cada projeto, como na seleção.

- **A (job `pytest-win`):** Python 3.13.15; os pacotes de `ci/environment-win.yml` e os extras `[test]`, iguais nas quatro revisões, mais o backend de build do `pip install -e` (`hatchling`, `hatch-vcs` e `editables`). A resolução usa os pacotes publicados até 27/09/2026, data da seleção, e fixa `pytest-mock==3.15.1`, a versão registrada na seleção. As versões de pytest e dos plugins são as mesmas da seleção. Requisitos em `ambientes/a.in` e `ambientes/a.txt`.
- **B (job `testLinux`):** Python 3.14.4. Em b-1, b-2 e b-3, os pacotes são os do `uv.lock` da revisão inicial (`uv export --frozen --no-dev --group test`), mais o `setuptools` travado ali. A revisão de b-4 não tem `uv.lock`, e a CI resolvia os pacotes na hora: a resolução usa os pacotes publicados até 23/10/2025, dia seguinte ao da revisão. Requisitos em `ambientes/b-*.txt`.
- **Pacotes do sistema:** `git`, `qttools5-dev-tools` (o `lrelease` das traduções), `libenchant-2-2` e `hunspell-en-us` (verificação ortográfica), e as bibliotecas que o PyQt6 pede num Debian mínimo (`libegl1`, `libgl1`, `libxkbcommon0`, `libfontconfig1`, `libdbus-1-3`, `libglib2.0-0t64`). Sem o `enchant` e o dicionário `en_US`, dois módulos de teste de B nem são importados; a receita da #6 não os citava.
- **Suíte sem rede:** os mesmos comandos da seleção, com `unshare -rn`, mais `--junitxml`. Estão no `versoes.txt` de cada tarefa e em `scripts/linha_base.sh`.

## Instalação sem rede

Na máquina da medição, a rede do WSL corrompia downloads grandes. Por isso o Python (builds do python-build-standalone, conferidas pelo SHA256 publicado), os wheels Linux (`manylinux_2_40`) e as seis versões do Ruff foram baixados pelo Windows e instalados com `WHEELS=<pasta>`, sem rede. As versões instaladas são as dos arquivos de `ambientes/`, as mesmas que uma instalação com rede resolveria. Sem `WHEELS`, o script instala da rede.

## Anonimização

O caminho da pasta de trabalho foi trocado por `<pasta-local>` (`&lt;pasta-local&gt;` dentro do `junit.xml`), a pasta pessoal por `<home>`, e o caminho do relatório JUnit por `junit.xml`. Nenhuma outra alteração foi feita nas saídas.

## Como repetir

```bash
# na raiz do repositório, num Linux com os pacotes do sistema acima
bash scripts/linha_base.sh
# sem rede, com o Python e os wheels já baixados
WHEELS=<pasta dos wheels> PY313=<python 3.13.15> PY314=<python 3.14.4> \
  ORIGEM_A=<clone do fsspec> ORIGEM_B=<clone do novelWriter> bash scripts/linha_base.sh
```
