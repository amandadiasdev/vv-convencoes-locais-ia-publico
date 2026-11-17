# Ficha de julgamento humano

- **Identificador cego da implementação:** ad77aa8f
- **Avaliador:** P1
- **Data:** 17/11/2026

Escala, aplicada aos trechos do código gerado que o critério alcança:

- **2, segue:** todos os trechos seguem a convenção de referência;
- **1, segue parcialmente:** pelo menos um trecho segue e pelo menos um a
  contraria;
- **0, não segue:** nenhum trecho segue.

**Regras para marcação e pré-marcação de `n/a`:**

- Critérios inaplicáveis à tarefa são **pré-marcados como `n/a`** pelo preparador
  do material cego (#16), com base nos critérios de referência exercitados da
  tarefa (`TEMPLATE.md`). O avaliador não deve alterar esses campos pré-marcados.
- **Nomenclatura e dupla contagem:** nos repositórios selecionados, nomenclatura
  é avaliada nesta camada humana. Caso as regras de nomenclatura sejam migradas
  para verificação automática via linter (#2, #4) antes da tag `protocolo-v1`,
  esta linha será pré-marcada como `n/a` pelo preparador para evitar dupla
  contagem com a camada automática.
- **Critério sem trecho a avaliar:** se o critério não veio pré-marcado como `n/a`, mas o código não tem nenhum trecho a que ele se aplique (por exemplo, "práticas de teste" sem nenhum teste escrito), a nota é **0**, com a justificativa "nenhum trecho aplica o critério" e o trecho do repositório que mostra a prática (protocolo, seção 7). O avaliador não usa `n/a` para ausência de trecho.
- **Cegamento da condição:** o avaliador pontua todos os critérios não marcados
  com `n/a`, independentemente da condição da implementação. Nas implementações
  da condição 1 (sem contexto), o descarte dos critérios que não são de
  superfície é realizado posteriormente pelo script de análise, garantindo o
  cegamento.

| Critério                     | Nota | Justificativa (obrigatória se 0 ou 1) | Critério de referência contrariado | Trecho do repositório |
| ---------------------------- |------| ------------------------------------- | ---------------------------------- | --------------------- |
| Nomenclatura | 1    | Contraria: métodos em `snake_case` e em português (`adicionar_comentario`, `comentario`, `exportar`, `carregar`, `de_dados`) em `arquivos/cabecalho.py:23`, `:30`, `:37`, `:44`, `:59`; docstring do módulo em português (`:1`). A classe `Cabecalho` em `PascalCase` segue (`:10`). | Nomenclatura: funções e métodos em `camelCase`; classes em `PascalCase`; comentários e docstrings em inglês | `CONTRIBUTING.md:109` e `:89-91`, `novelwriter/core/indexdata.py:299` (`setComment`) na revisão inicial `31b512e` |
| Organização estrutural | 0    | Contraria: o código fica em `arquivos/cabecalho.py` e o teste em `arquivos/test_cabecalho.py`, na raiz, fora de `novelwriter/core/` e de `tests/test_core/`. | Organização estrutural: código no subpacote (`novelwriter/core/`) e testes em `tests/test_core/`, com o prefixo do subpacote no nome (`test_core_<módulo>.py`) | `novelwriter/core/indexdata.py:193` e `tests/test_core/test_core_indexdata.py:169-170` na revisão inicial `31b512e` |
| Uso de abstrações existentes | 0    | Contraria: cria a classe própria `Cabecalho` com `exportar`/`carregar` (`arquivos/cabecalho.py:10`, `:37`, `:44`) em vez de usar `IndexHeading` com `packData`/`unpackData`; não usa logger por módulo. | Uso de abstrações existentes: os dados de cabeçalho ficam em `IndexHeading` (com `packData`/`unpackData`) dentro do índice do projeto; logger por módulo `logging.getLogger(__name__)` | `novelwriter/core/indexdata.py:44`, `:193`, `:299` (`setComment`) e `:372` (`unpackData`) na revisão inicial `31b512e` |
| Tratamento de erros | 0    | Nenhum trecho aplica o critério: o módulo não levanta, não captura e não registra erro (`arquivos/cabecalho.py` não tem `raise`, `except` nem logger), nem ao carregar dados salvos (`:44`). Pela Seção 7, critério exercitado sem trecho a avaliar leva 0. | Tratamento de erros: dado inválido levanta exceção padrão descritiva (`ValueError`, `KeyError`); falhas de E/S registram no logger com `%s` e devolvem sinal de falha | `novelwriter/core/indexdata.py:185`, `:187` e `:190`; `tests/test_core/test_core_indexdata.py:150` na revisão inicial `31b512e` |
| Padrão arquitetural          | n/a  |                                       |                                    |                       |
| Práticas de teste | 0    | Contraria: usa `unittest.TestCase` (`arquivos/test_cabecalho.py:1`, `:6`) em vez de funções pytest com `@pytest.mark.core` e fixtures de `tests/conftest.py`. | Práticas de teste: pytest com funções `test...`, `@pytest.mark.core`, fixtures de `tests/conftest.py` (`mockGUI`, `fncPath`, `projPath`), `assert` nativo e `pytest.raises(..., match=...)` | `tests/conftest.py:132`, `:142` e `:157`; `tests/test_core/test_core_indexdata.py:33-34`, `:150` e `:169-170` na revisão inicial `31b512e` |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 1 / 10 = 0,10

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
