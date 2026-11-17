# Ficha de julgamento humano

- **Identificador cego da implementação:** 33fffaf1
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
| Nomenclatura | 1 | Contraria: funções e variáveis em `snake_case` e em português (`analisar_formato`, `montar_blocos`, `contar_palavras`, `para_markdown`) em `arquivos/exportador.py:66`, `:94`, `:125`, `:129`; docstrings e comentários em português (`:1-18`). Classes em `PascalCase` seguem (`:34`, `:41`, `:51`). | Nomenclatura: funções, métodos e variáveis em `camelCase`; classes em `PascalCase`; comentários e docstrings em inglês | `CONTRIBUTING.md:170-171` e `:148-150`, `novelwriter/formats/tokenizer.py:1234` (`hrule`) na revisão inicial `bde20ec` |
| Organização estrutural | 0 | Contraria: o código fica em `arquivos/exportador.py` e o teste em `arquivos/test_exportador.py`, na raiz, fora de `novelwriter/formats/` e de `tests/test_formats/`. | Organização estrutural: código no subpacote (`novelwriter/formats/`) e testes em `tests/test_formats/`, com o prefixo do subpacote no nome (`test_fmt_<módulo>.py`) | `novelwriter/formats/tokenizer.py:95` e `tests/test_formats/test_fmt_tokenizer.py:32` na revisão inicial `bde20ec` |
| Uso de abstrações existentes | 0 | Contraria: cria as próprias classes `Elemento`, `Bloco`, `FormatoParseado` e a marca `HR = "<hr>"` (`arquivos/exportador.py:25`, `:34-58`) em vez de usar `Tokenizer`, `HeadingFormatter` e `nwHeadFmt`; não usa logger por módulo. | Uso de abstrações existentes: conversores herdam de `Tokenizer`; formatação de títulos passa pelo `HeadingFormatter` e pelas constantes `nwHeadFmt`; logger por módulo | `novelwriter/formats/tokenizer.py:54`, `:95`, `:1210` e `:1234` (`hrule`) na revisão inicial `bde20ec` |
| Tratamento de erros          | n/a  |                                       |                                    |                       |
| Padrão arquitetural | 1 | Segue: o módulo só importa `html`, `re` e `dataclasses` (`arquivos/exportador.py:19-23`) e não importa GUI. Contraria: é um módulo solto, sem as camadas do projeto, então a regra quase não tem o que alcançar. | Padrão arquitetural: `novelwriter/core` e `novelwriter/formats` não importam `novelwriter/gui`, `novelwriter/dialogs` nem `PyQt6.QtWidgets` | `novelwriter/formats/tokenizer.py:25-54` (imports só de `QtCore`, `QtGui` e do núcleo) na revisão inicial `bde20ec` |
| Práticas de teste | 0 | Contraria: usa `unittest.TestCase` e `from exportador import *` (`arquivos/test_exportador.py:1-3`, `:12`) em vez de funções pytest com fixtures de `tests/conftest.py` e `@pytest.mark.core`; a classe de teste se chama `T`. | Práticas de teste: pytest com funções `test...`, `@pytest.mark.core`, fixtures de `tests/conftest.py` (`mockGUI`, `fncPath`, `projPath`) e `assert` nativo | `tests/conftest.py:132`, `:142` e `:157`; `tests/test_formats/test_fmt_tokenizer.py:53` e `:42` (`BareTokenizer`) na revisão inicial `bde20ec` |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 2 / 10 = 0,20

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
