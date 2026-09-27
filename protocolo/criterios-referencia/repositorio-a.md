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
| Regras ativas (`select`)    |       |                           |
| Regras ignoradas (`ignore`) |       |                           |
| Comprimento de linha        |       |                           |
| Estilo de aspas             |       |                           |
| Exceções por arquivo        |       |                           |

## Critérios que exigem julgamento humano

Cada linha precisa de evidência explícita no repositório. Sem evidência
arquivo:linha, o critério não entra.

| Critério                     | Convenção observada | Evidência (arquivo:linha) |
| ---------------------------- | ------------------- | ------------------------- |
| Organização estrutural       |                     |                           |
| Uso de abstrações existentes |                     |                           |
| Tratamento de erros          |                     |                           |
| Padrão arquitetural          |                     |                           |
| Práticas de teste            |                     |                           |

## Alocação por camada

Decidida antes das execuções e fixa durante toda a coleta. Marcar se
`Nomenclatura` fica na camada de ferramenta (regras N ativas no Ruff) ou humana.
