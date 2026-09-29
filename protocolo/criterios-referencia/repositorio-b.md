# Critérios de referência: novelWriter

- **URL:** https://github.com/saga-soft/novelWriter
- **Perfil:** aplicação
- **Licença:** GPL-3.0 ([`LICENSE.md:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/LICENSE.md#L1))
- **Revisão de leitura (commit):** `789337c9ed797263f10f765e0a0dac3066ed698f`
  (27/09/2026)
- **Configuração do Ruff:**
  [`pyproject.toml:81-162`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L81-L162)
- **Ruff na integração contínua:** o job `checkSyntax` roda
  `ruff format --check` e `ruff check`
  ([`.github/workflows/syntax.yml:14-36`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/.github/workflows/syntax.yml#L14-L36)),
  com o Ruff 0.16.8 travado no `uv.lock`.
- **Tamanho:** 33.033 linhas de código de produção em 97 arquivos, medidas com
  `cloc novelwriter --include-lang=Python`. Os testes somam 31.173 linhas em 86
  arquivos.
- **Ambiente e comando de teste:** job `testLinux`, com Python 3.14
  ([`.github/workflows/tests.yml:14-66`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/.github/workflows/tests.yml#L14-L66)):
  pacote de sistema `qttools5-dev-tools`, `uv sync --no-dev --group test`,
  `pkgutils.py qtlrelease` e `pkgutils.py sample`. Comando:
  `QT_QPA_PLATFORM=offscreen coverage run -m pytest -v --timeout=60`, sem rede
  (`unshare -rn`).
- **Suíte:** de 77 a 84 segundos sem rede. Nas três execuções, os 683 testes
  passaram, com o mesmo resultado teste a teste.
- **Atividade (12 meses):** 1.405 commits humanos de 7 nomes de autor (5 contas
  no GitHub), de 27/09/2025 a 27/09/2026.
- **Coautoria de IA (12 meses):** 0 / 1.405
- **Arquivos de instrução para agentes:** ausentes na revisão de leitura (busca
  em toda a árvore com `git ls-files`).
- **Estrelas na data da seleção:** 3.143 (27/09/2026)
- **Versões:** Python 3.14.4, Ruff 0.16.8, pytest 9.1.1, PyQt6 6.11.0

As saídas completas estão em `dados/brutos/selecao/novelWriter/`.

## Verificação dos critérios de inclusão

| Critério                             | Resultado                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------ |
| 1. Licença aprovada pela OSI         | GPL-3.0                                                                        |
| 2. Ruff com ao menos dez regras      | 30 famílias e regras em `select`, cobradas no job `checkSyntax`                |
| 2. Código sem violações na revisão   | `ruff check`: nenhuma violação; `ruff format --check`: 259 arquivos formatados |
| 3. Suíte sem rede, até 10 minutos    | de 77 a 84 segundos, mesmo resultado nas três execuções                        |
| 4. Atividade humana                  | 1.405 commits humanos e 5 contas de autor em 12 meses                          |
| 5. De 10 mil a 50 mil linhas         | 33.033 linhas de produção                                                      |
| 6. Autoria humana                    | nenhum arquivo de instrução para agentes; 0% de coautoria de IA                |
| 7. De 300 a 5.000 estrelas           | 3.143                                                                          |
| 8. Domínio de uso geral              | editor de texto para escrever romances                                         |
| 9. Perfil diferente do repositório A | aplicação                                                                      |

## Pontos de atenção

- 1.380 dos 1.405 commits do último ano (98%) são da mantenedora principal. As
  convenções refletem pouca gente, o que as torna consistentes, mas menos
  representativas de um projeto com muitos revisores.
- O `CONTRIBUTING.md` aceita IA como assistente em mudanças pequenas e recusa
  pull requests com código gerado por IA
  ([`CONTRIBUTING.md:22-32`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L22-L32)).
  A política reforça o critério 6, mas não prova que todo o código é humano.
- A suíte depende do pacote de sistema `qttools5-dev-tools` para gerar as
  traduções. Sem ele, o passo `qtlrelease` não roda, e o ambiente deixa de
  reproduzir o job da integração contínua.
- A interface usa Qt. As tarefas devem preferir o núcleo do programa (projeto,
  texto e formatos) às telas, para que a avaliação não dependa de conhecer Qt.
- O comprimento de linha é 120 colunas ([`pyproject.toml:82`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L82)). Ao contrário do repositório A, esse não é o padrão do Ruff (88). A medida de formatação tem alto potencial de separar as condições experimentais: implementações geradas sem contexto tendem a quebrar expressões em 88 colunas, fazendo o formatador com a configuração do projeto juntá-las em até 120 colunas e acusando inconformidade.
- Exigência de `from __future__ import annotations` via isort ([`pyproject.toml:154`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L154)), obrigatória em qualquer arquivo novo.

## Critérios cobertos pela ferramenta

Copiar da configuração do Ruff, sem interpretação.

| Item                        | Valor | Evidência (arquivo:linha) |
| --------------------------- | ----- | ------------------------- |
| Regras ativas (`select`)    | `["A", "ANN", "B", "C4", "CPY", "D", "E", "F", "FA", "G", "I", "ISC", "LOG", "PERF", "PIE", "PLC", "PLE", "PLR17", "PLW", "PT", "Q", "RET", "RUF", "SIM", "SLF", "SLOT", "TC", "TID", "UP", "W"]` | [`pyproject.toml:87-118`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L87-L118) |
| Regras ignoradas (`ignore`) | `["ANN401", "D107", "D203", "D205", "D213", "PLC0415", "PLC1901", "PLW0108", "PLW0717", "PLW2901", "RET505", "RUF015", "RUF067", "SIM108", "UP015", "UP030"]` | [`pyproject.toml:119-136`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L119-L136) |
| Comprimento de linha        | `120` | [`pyproject.toml:82`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L82) |
| Estilo de aspas             | aspas duplas, conferidas pelo formatador (`quote-style = "double"`) e pelo linter (família `Q`) | [`pyproject.toml:108`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L108), [`pyproject.toml:160`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L160) |
| Exceções por arquivo        | `"tests/*" = ["ANN", "D101", "D102", "D105", "PLC2701", "RUF069", "SLF", "TC"]`<br>`"utils/*" = ["ANN", "SLF", "TC"]` | [`pyproject.toml:138-140`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L138-L140) |
| `pydocstyle.ignore-decorators` | `["abc.abstractmethod", "property", "PyQt6.QtCore.pyqtProperty", "typing.overload", "pytest.fixture"]` | [`pyproject.toml:142-149`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L142-L149) |
| `isort` (`required-imports`) | `lines-between-types = 1`, `forced-separate = ["tests"]`, `required-imports = ["from __future__ import annotations"]` | [`pyproject.toml:151-154`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L151-L154) |
| `pylint.max-nested-blocks`  | `10` | [`pyproject.toml:156-157`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L156-L157) |
| `preview` (linter e formatador) | `preview = false` (linter) e `preview = true` (formatador) | [`pyproject.toml:83`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L83), [`pyproject.toml:161`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L161) |

## Critérios que exigem julgamento humano

Cada linha precisa de evidência explícita no repositório. Sem evidência
arquivo:linha, o critério não entra.

| Critério                     | Convenção observada | Evidência (arquivo:linha) |
| ---------------------------- | ------------------- | ------------------------- |
| Organização estrutural       | O código divide-se em subpacotes modulares (`novelwriter/core`, `novelwriter/formats`, `novelwriter/text`, `novelwriter/gui`, etc.). A árvore de testes espelha diretamente essa estrutura em subdiretórios equivalentes (`tests/core/`, `tests/formats/`, `tests/text/`, `tests/gui/`). | [`CONTRIBUTING.md:120-128`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L120-L128), [`novelwriter/core/project.py:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/project.py#L1), [`novelwriter/formats/tomarkdown.py:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/formats/tomarkdown.py#L1), [`tests/core/test_project.py:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/tests/core/test_project.py#L1), [`tests/formats/test_markdown.py:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/tests/formats/test_markdown.py#L1) |
| Uso de abstrações existentes | Projetos são gerenciados centralmente por `NWProject`, itens do projeto por `ProjectItem` e persistência por `ProjectStorage` e `ProjectTree`. Conversores de exportação de formato herdam da classe abstrata `Tokenizer`. Instâncias de logging por módulo são padronizadas com `logger = logging.getLogger(__name__)`. | [`novelwriter/core/project.py:72`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/project.py#L72), [`novelwriter/core/item.py:41`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/item.py#L41), [`novelwriter/core/storage.py:30`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/storage.py#L30), [`novelwriter/formats/tokenizer.py:91`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/formats/tokenizer.py#L91), [`novelwriter/formats/tomarkdown.py:79`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/formats/tomarkdown.py#L79) |
| Tratamento de erros          | Validações de integridade e dados levantam exceções descritivas padrão (`ValueError`, `KeyError`). Operações de E/S e carregamento capturam exceções (`except Exception`, `except OSError`), registram aviso detalhado no logger com interpolação `%s` (`logger.error(...)` ou `logger.warning(...)`) e retornam sinalizador booleano/None de falha de forma graciosa sem quebrar a interface gráfica. | [`novelwriter/core/index.py:923`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/index.py#L923), [`novelwriter/core/indexdata.py:184-189`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/indexdata.py#L184-L189), [`novelwriter/core/document.py:150-152`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/document.py#L150-L152), [`novelwriter/core/index.py:269-272`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/index.py#L269-L272) |
| Padrão arquitetural          | Separação arquitetural rígida entre lógica de negócio e interface: os pacotes do núcleo (`novelwriter/core`) e formatos (`novelwriter/formats`) nunca importam pacotes visuais (`novelwriter/gui`, `novelwriter/dialogs`) nem componentes gráficos de `PyQt6.QtWidgets`. A dependência é estritamente unidirecional (UI importa o Core). | [`novelwriter/core/project.py:1-50`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/project.py#L1-L50), [`novelwriter/core/item.py:1-40`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/item.py#L1-L40), [`novelwriter/formats/tokenizer.py:1-40`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/formats/tokenizer.py#L1-L40) |
| Práticas de teste            | Testes com `pytest` e `pytest-qt`, funções com prefixo `test_`, fixtures reutilizáveis centralizadas em `tests/conftest.py` (como `mockGUI`, `projPath`, `fncPath`), asserções com `assert` nativo e validação de exceções e mensagens com `pytest.raises(..., match=...)`. | [`tests/conftest.py:82-165`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/tests/conftest.py#L82-L165), [`tests/core/test_project.py:53-85`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/tests/core/test_project.py#L53-L85), [`tests/core/test_index.py:1208-1215`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/tests/core/test_index.py#L1208-L1215) |
| Nomenclatura                 | Funções, métodos e variáveis usam obrigatoriamente `camelCase` (convenção motivada pela integração com o Qt, divergindo do padrão Python `snake_case`). Classes usam `PascalCase`. Arquivos e pastas usam minúsculas (`snake_case` ou conciso sem traço). Comentários e docstrings em inglês, com quebra manual de docstrings em 79 colunas. | [`CONTRIBUTING.md:129-131`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L129-L131), [`CONTRIBUTING.md:146-147`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L146-L147), [`CONTRIBUTING.md:154`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L154), [`novelwriter/core/project.py:72`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/project.py#L72), [`novelwriter/core/project.py:127`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/novelwriter/core/project.py#L127) |

## Alocação por camada

Nomenclatura: camada humana. A família `N` (pep8-naming) não está no `select` ([`pyproject.toml:87-118`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L87-L118)). A decisão é fixa até o fim da coleta.
