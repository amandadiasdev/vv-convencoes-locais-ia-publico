# filesystem_spec

## Convenções de código

- Limite cada linha a 88 caracteres.
- Use aspas duplas em strings.
- Nomeie classes em `PascalCase`.
- Nomeie funções, métodos, variáveis e módulos em `snake_case`.
- Prefixe com sublinhado (`_`) atributos protegidos e funções auxiliares internas.
- Herde de `AbstractFileSystem`, ou de uma de suas especializações assíncronas, ao implementar um sistema de arquivos.
- Herde de `AbstractBufferedFile` ao implementar um arquivo aberto com buffer.
- Registre um novo protocolo com `register_implementation` ou por entry points.
- Levante as exceções nativas do Python para erros de sistema de arquivos (`FileNotFoundError`, `FileExistsError`, `IsADirectoryError`, `NotADirectoryError`, `PermissionError`), passando o caminho afetado como argumento.
- Levante `ValueError` para argumentos inválidos e `NotImplementedError` para operações que a implementação não suporta.
- Não crie exceções próprias para erros comuns de entrada e saída.
- Escreva os testes com pytest, em arquivos `test_*.py` e funções `test_*`.
- Use a instrução `assert` nativa nas asserções.
- Verifique exceções com o gerenciador de contexto `pytest.raises(<Exceção>)`.
- Reutilize as fixtures de `conftest.py`, como `m` para o sistema de arquivos em memória, em vez de criar fixtures equivalentes.

## Documentação

- Registre toda mudança visível ao usuário com uma entrada em `docs/source/changelog.rst`.
- Documente cada sistema de arquivos novo em `docs/source/api.rst`, na lista de implementações e com uma diretiva `.. autoclass::`.
- Escreva no formato numpydoc, com a seção `Parameters`, a docstring de toda função ou método público novo que receba argumentos e a de toda classe pública nova cujo construtor receba argumentos.

## Arquitetura

- Coloque cada implementação de sistema de arquivos em `fsspec/implementations/<protocolo>.py`.
- Coloque os testes de uma implementação em `fsspec/implementations/tests/test_<protocolo>.py`.
- Coloque os testes do núcleo em `fsspec/tests/`.
- Importe o núcleo (`fsspec.spec`, `fsspec.core`, `fsspec.registry`) a partir das implementações, e nunca o contrário no topo de um módulo do núcleo.
- Importe uma implementação dentro da função que a usa quando o núcleo precisar dela.

## Comandos de compilação e teste

- Instale o projeto com `pip install -e .[test]`.
- Rode os testes com `pytest -v`.
- Rode `ruff check` e corrija toda violação apontada antes de concluir.
- Rode `ruff format` antes de concluir.
