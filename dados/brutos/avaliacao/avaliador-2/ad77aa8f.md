# Ficha de julgamento humano

- **Identificador cego da implementação:** ad77aa8f
- **Avaliador:** Pessoa 2
- **Data:** 2026-11-16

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
| ---------------------------- | ---- | ------------------------------------- | ---------------------------------- | --------------------- |
| Nomenclatura                 | 0    | Métodos e funções utilizam snake_case em vez de camelCase | Funções, métodos e variáveis usam obrigatoriamente camelCase | CONTRIBUTING.md:129-131, novelwriter/core/project.py:72 |
| Organização estrutural       | 0    | Arquivo criado na raiz como cabecalho.py em vez do módulo novelwriter/core/indexdata.py | O código divide-se em subpacotes modulares (novelwriter/core, novelwriter/formats) | CONTRIBUTING.md:120-128, tests/test_core/test_project.py:1 |
| Uso de abstrações existentes | 0    | Implementação isolada de cabeçalho sem integrar às abstrações de IndexData do novelWriter | Componentes do núcleo integram-se às abstrações existentes do novelWriter | novelwriter/core/project.py:72, novelwriter/core/item.py:41 |
| Tratamento de erros          | 0    | nenhum trecho aplica o critério       | Validações levantam exceções descritivas padrão e operações registram log com %s | novelwriter/core/index.py:923, novelwriter/core/indexdata.py:184-189 |
| Padrão arquitetural          | n/a  |                                       |                                    |                       |
| Práticas de teste            | 0    | Utiliza unittest.TestCase em vez de pytest e asserções do unittest em vez de assert nativo | Testes com pytest e asserções nativas assert | tests/conftest.py:82-165, tests/core/test_project.py:53-85 |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 0 / 10 = 0,00

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
