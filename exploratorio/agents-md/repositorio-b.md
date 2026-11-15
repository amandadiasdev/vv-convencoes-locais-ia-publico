# novelWriter

## Convenções de código

- Respeite o comprimento máximo de linha definido em `line-length` no `pyproject.toml`.
- Use aspas duplas em strings.
- Comece todo módulo Python novo com o cabeçalho de licença e direitos autorais no mesmo formato dos módulos existentes.
- Inclua `from __future__ import annotations` em todo módulo Python novo.
- Anote os tipos de todos os parâmetros e retornos de funções e métodos fora de `tests/` e `utils/`.
- Escreva docstrings nas classes e nas funções e métodos públicos.
- Escreva comentários e docstrings em inglês.
- Nomeie funções, métodos e variáveis em `camelCase`.
- Nomeie classes em `PascalCase`.
- Nomeie arquivos e pastas em letras minúsculas.
- Crie o logger de cada módulo com `logger = logging.getLogger(__name__)`.
- Use interpolação com `%s` nas mensagens de log.
- Use `NWProject` para acessar o projeto, `NWItem` para os itens do projeto, `NWTree` para a árvore de itens e `NWStorage` para a persistência em disco.
- Herde de `Tokenizer` ao criar um conversor de formato de exportação.
- Levante `ValueError` ou `KeyError`, com mensagem descritiva, ao validar dados.
- Capture a exceção (`OSError` ou `Exception`) em operações de leitura, gravação e carregamento, registre-a com `logger.error` ou `logger.warning` e devolva `False` ou `None` em vez de propagar o erro.
- Escreva os testes com pytest e pytest-qt, em funções `test_*`.
- Reutilize as fixtures de `tests/conftest.py`, como `mockGUI`, `projPath` e `fncPath`, em vez de criar fixtures equivalentes.
- Use a instrução `assert` nativa nas asserções.
- Verifique exceções e suas mensagens com `pytest.raises(..., match=...)`.

## Arquitetura

- Coloque o código no subpacote de `novelwriter/` que corresponde à sua responsabilidade (`core`, `dialogs`, `editor`, `extensions`, `formats`, `gui`, `manuscript`, `models`, `story`, `text`, `tools`).
- Coloque os testes de cada subpacote em `tests/<subpacote>/`, como `tests/core/` para `novelwriter/core/`.
- Não importe `novelwriter.gui`, `novelwriter.dialogs` nem `PyQt6.QtWidgets` em módulos de `novelwriter/core` e `novelwriter/formats`.

## Comandos de compilação e teste

- Instale as dependências de teste com `uv sync --no-dev --group test`.
- Rode os testes com `QT_QPA_PLATFORM=offscreen uv run pytest -v --timeout=60`.
- Rode `uv run ruff check` e corrija toda violação apontada antes de concluir.
