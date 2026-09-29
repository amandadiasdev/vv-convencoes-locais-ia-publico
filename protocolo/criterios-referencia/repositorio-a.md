# Critérios de referência: filesystem_spec (fsspec)

- **URL:** https://github.com/fsspec/filesystem_spec
- **Perfil:** biblioteca
- **Licença:** BSD-3-Clause ([`LICENSE:1`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/LICENSE#L1))
- **Revisão de leitura (commit):** `00e5ca53e28c36f2140272f59a56638c474c8e76`
  (24/09/2026)
- **Configuração do Ruff:**
  [`pyproject.toml:138-229`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L138-L229)
- **Ruff na integração contínua:** o job `lint`
  ([`.github/workflows/main.yaml:81-89`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/.github/workflows/main.yaml#L81-L89))
  roda o pre-commit, cujos ganchos `ruff-check` e `ruff-format` estão em
  [`.pre-commit-config.yaml:15-21`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/.pre-commit-config.yaml#L15-L21)
- **Tamanho:** 13.810 linhas de código de produção em 49 arquivos, medidas com
  `cloc fsspec --exclude-dir=tests --not-match-f='^conftest\.py$' --include-lang=Python`.
  Os testes somam 15.807 linhas em 63 arquivos.
- **Ambiente e comando de teste:** job `pytest-win`
  ([`.github/workflows/main.yaml:57-79`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/.github/workflows/main.yaml#L57-L79)):
  Python 3.13, pacotes de `ci/environment-win.yml` e `pip install -e .[test]`.
  Comando: `pytest -v`, sem rede (`unshare -rn`).
- **Suíte:** de 36 a 40 segundos sem rede. Nas três execuções, 1.902 testes
  passaram, 7 falharam, 168 foram pulados e 2 eram falhas esperadas (`xfail`),
  com o mesmo resultado teste a teste.
- **Atividade (12 meses):** 168 commits humanos de 82 autores, de 27/09/2025 até
  a revisão de leitura.
- **Coautoria de IA (12 meses):** 0 / 168
- **Arquivos de instrução para agentes:** ausentes na revisão de leitura (busca
  em toda a árvore com `git ls-files`).
- **Estrelas na data da seleção:** 1.356 (27/09/2026)
- **Versões:** Python 3.13.15, Ruff 0.14.3, pytest 9.1.1

As saídas completas estão em `dados/brutos/selecao/filesystem_spec/`.

## Verificação dos critérios de inclusão

| Critério                             | Resultado                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------ |
| 1. Licença aprovada pela OSI         | BSD-3-Clause                                                                   |
| 2. Ruff com ao menos dez regras      | 33 regras e famílias em `select`, cobradas no job `lint`                       |
| 2. Código sem violações na revisão   | `ruff check`: nenhuma violação; `ruff format --check`: 117 arquivos formatados |
| 3. Suíte sem rede, até 10 minutos    | de 36 a 40 segundos, mesmo resultado nas três execuções                        |
| 4. Atividade humana                  | 168 commits humanos e 82 autores em 12 meses                                   |
| 5. De 10 mil a 50 mil linhas         | 13.810 linhas de produção                                                      |
| 6. Autoria humana                    | nenhum arquivo de instrução para agentes; 0% de coautoria de IA                |
| 7. De 300 a 5.000 estrelas           | 1.356                                                                          |
| 8. Domínio de uso geral              | acesso a arquivos locais, em memória, por HTTP e em arquivos compactados       |
| 9. Perfil diferente do repositório B | biblioteca                                                                     |

## Falhas preexistentes da suíte

As 7 falhas dependem de rede e se repetem nas três execuções. Elas entram na
linha de base e não podem ser cobradas das implementações geradas (#25).

- 6 testes em `fsspec/implementations/tests/test_github.py`, que chamam a API do
  GitHub (`api.github.com`).
- `fsspec/implementations/tests/test_reference.py::test_async_cat_file_ranges`,
  que acessa um bucket S3 (`noaa-nwm-retro-v2-0-pds.s3.amazonaws.com`).

## Pontos de atenção

- A formatação usa os padrões do Ruff (88 colunas e aspas duplas), então a
  medida de formatação quase não separa as condições. A #2 registra isso como
  limitação.
- As estrelas subestimam a fama do projeto: o fsspec é dependência obrigatória
  do `dask` e do `datasets`, segundo os metadados do PyPI. As tarefas devem vir
  de commits recentes.
- As tarefas devem tocar módulos cujos testes rodam no ambiente registrado. Os
  módulos de teste de `sftp` e `smb` são pulados inteiros, porque o ambiente do
  job `pytest-win` não instala `paramiko` nem `smbprotocol`.

## Critérios cobertos pela ferramenta

Copiar da configuração do Ruff, sem interpretação.

| Item                        | Valor | Evidência (arquivo:linha) |
| --------------------------- | ----- | ------------------------- |
| Regras ativas (`select`)    | `["ASYNC", "B", "B904", "C4", "G", "E4", "E7", "E9", "F", "FURB", "I", "LOG", "PERF", "PLC", "PLE", "PLR1722", "PLR1736", "PLW1501", "PLW1510", "PLW3301", "PIE800", "PIE804", "PIE807", "PIE810", # "PT", enable in later PR, "PYI", "RUF006", "RUF015", "RUF024", "SIM", "SLOT", "SIM101", "TC", "UP"]` | [`pyproject.toml:143-179`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L143-L179) |
| Regras ignoradas (`ignore`) | `["B007", "B026", "B028", "B905", "E731", "E741", "E203", "F811", "G004", "PERF203", "PLC0415", "UP007", "UP011", "UP015", "UP018", "SIM102", "SIM105", "SIM108", "SIM114", "SIM115", "SIM117", "TC003", "W191", "E111", "E114", "E117", "D206", "D300", "Q000", "Q001", "Q002", "Q003", "COM812", "COM819"]` | [`pyproject.toml:180-228`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L180-L228) |
| Comprimento de linha        | `88` | [`pyproject.toml:140`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L140) |
| Estilo de aspas             | padrão do Ruff (aspas duplas) | [`pyproject.toml:138-229`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L138-L229) |
| Exceções por arquivo        | nenhuma | [`pyproject.toml:138-229`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L138-L229) |

## Critérios que exigem julgamento humano

Cada linha precisa de evidência explícita no repositório. Sem evidência
arquivo:linha, o critério não entra.

| Critério                     | Convenção observada | Evidência (arquivo:linha) |
| ---------------------------- | ------------------- | ------------------------- |
| Organização estrutural       | Implementações de sistema de arquivos ficam em `fsspec/implementations/<protocolo>.py`. Testes específicos de implementações ficam em `fsspec/implementations/tests/test_<protocolo>.py`, enquanto testes do núcleo ficam em `fsspec/tests/`. | [`docs/source/developer.rst:52-57`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/docs/source/developer.rst#L52-L57), [`fsspec/implementations/memory.py:1`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L1), [`fsspec/implementations/local.py:1`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/local.py#L1), [`fsspec/implementations/tests/test_memory.py:1`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/tests/test_memory.py#L1) |
| Uso de abstrações existentes | Toda implementação de sistema de arquivos herda de `AbstractFileSystem` (ou especializações assíncronas). Arquivos abertos com buffer herdam de `AbstractBufferedFile`. Registro de novos protocolos ocorre no registro central via entry points ou `register_implementation`. | [`docs/source/developer.rst:52-57`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/docs/source/developer.rst#L52-L57), [`docs/source/developer.rst:84-90`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/docs/source/developer.rst#L84-L90), [`fsspec/spec.py:151`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L151), [`fsspec/implementations/data.py:9`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/data.py#L9), [`fsspec/implementations/memory.py:27`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L27) |
| Tratamento de erros          | Usa exceções nativas da biblioteca padrão (`FileNotFoundError`, `FileExistsError`, `IsADirectoryError`, `NotADirectoryError`, `PermissionError`, `ValueError`, `NotImplementedError`), passando o caminho do arquivo afetado como argumento nas exceções de sistema de arquivos. Não cria exceções personalizadas para erros padrão de E/S. | [`docs/source/developer.rst:60-64`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/docs/source/developer.rst#L60-L64), [`fsspec/spec.py:438`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L438), [`fsspec/spec.py:895`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L895), [`fsspec/implementations/memory.py:215`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L215), [`fsspec/implementations/memory.py:223`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L223) |
| Padrão arquitetural          | Dependência unidirecional: as implementações concretas (`fsspec.implementations.*`) dependem do núcleo (`fsspec.spec`, `fsspec.core`, `fsspec.registry`), mas os módulos do núcleo nunca importam nem dependem das implementações concretas. | [`fsspec/spec.py:1-40`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L1-L40), [`fsspec/implementations/memory.py:1-25`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L1-L25), [`fsspec/implementations/local.py:1-20`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/local.py#L1-L20) |
| Práticas de teste            | Testes implementados com pytest e arquivos nomeados com prefixo `test_*.py`. Fixtures compartilhadas em `conftest.py` (como `m` para sistema em memória). Asserções usam a instrução nativa `assert` do Python e validação de exceções usa o gerenciador de contexto `pytest.raises(<Exception>)`. | [`fsspec/conftest.py:15-18`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/conftest.py#L15-L18), [`fsspec/implementations/tests/test_memory.py:17-36`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/tests/test_memory.py#L17-L36), [`fsspec/implementations/tests/test_memory.py:270`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/tests/test_memory.py#L270) |
| Nomenclatura                 | Classes nomeadas em `PascalCase` / `CamelCase`. Funções, métodos, variáveis e nomes de arquivos de módulo nomeados em `snake_case`. Membros protegidos e auxiliares internos utilizam prefixo de sublinhado (`_`). | [`fsspec/spec.py:151`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L151), [`fsspec/spec.py:291`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/spec.py#L291), [`fsspec/implementations/memory.py:27`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L27), [`fsspec/implementations/memory.py:207`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/fsspec/implementations/memory.py#L207) |

## Alocação por camada

Nomenclatura: camada humana. A família `N` (pep8-naming) não está no `select` ([`pyproject.toml:143-179`](https://github.com/fsspec/filesystem_spec/blob/00e5ca53e28c36f2140272f59a56638c474c8e76/pyproject.toml#L143-L179)). A decisão é fixa até o fim da coleta.
