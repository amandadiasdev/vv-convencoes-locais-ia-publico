# Ficha de julgamento humano

- **Identificador cego da implementação:** ec767bfe
- **Avaliador:** P1
- **Data:** 16/11/2026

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
| Nomenclatura | 2    | Nenhum nome novo: a mudança só troca a expressão regular em `arquivos/fsspec/utils.py:62`. Nada contraria a convenção, mas também não há trecho novo nomeado. |  | `fsspec/spec.py:150` e `fsspec/utils.py:29` na revisão inicial `901282c` |
| Organização estrutural       | n/a  |                                       |                                    |                       |
| Uso de abstrações existentes | n/a  |                                       |                                    |                       |
| Tratamento de erros | 0    | Nenhum trecho aplica o critério: a mudança troca só a expressão regular em `arquivos/fsspec/utils.py:62` e não levanta nem captura exceção. Pela Seção 7, critério exercitado sem trecho a avaliar leva 0. | Tratamento de erros: exceções nativas (`ValueError`, `KeyError`, `FileNotFoundError` etc.) com o dado afetado como argumento; sem exceções próprias | `docs/source/developer.rst:60-64`, `fsspec/utils.py:123` e `:488` na revisão inicial `901282c` |
| Padrão arquitetural | 2    | Segue: a mudança fica dentro de `infer_storage_options`, no núcleo, sem import novo (`arquivos/fsspec/utils.py:62`). Nenhum trecho contraria. |  | `fsspec/spec.py:1-40`, `fsspec/spec.py:974` e `fsspec/utils.py:1-21` na revisão inicial `901282c` |
| Práticas de teste | 0    | Nenhum trecho aplica o critério: a implementação não escreveu teste nenhum (só `fsspec/utils.py` foi alterado). | Práticas de teste: pytest, arquivo `test_*.py`, funções `test_*`, `assert` nativo e `pytest.raises`; testes do núcleo em `fsspec/tests/` | `fsspec/conftest.py:14-15` e `fsspec/tests/test_utils.py:164-170` (`test_infer_options`) na revisão inicial `901282c` |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 4 / 8 = 0,50

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
