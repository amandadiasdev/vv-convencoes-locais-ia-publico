# Ficha de julgamento humano

- **Identificador cego da implementação:** a0c1ccbd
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
| Nomenclatura | 2    | Segue: método `cat_file` e variáveis `details`, `size`, `start`, `end` em `snake_case` (`arquivos/fsspec/implementations/tar.py:133-146`). Nenhum trecho contraria. |  | `fsspec/spec.py:151`, `fsspec/implementations/tar.py:15` e `:92` na revisão inicial `459ee8d` |
| Organização estrutural | 2    | Segue: o método entra em `arquivos/fsspec/implementations/tar.py`. Nenhum trecho contraria. |  | `fsspec/implementations/tar.py:15` e `fsspec/implementations/tests/test_tar.py:15` na revisão inicial `459ee8d` |
| Uso de abstrações existentes | n/a  |                                       |                                    |                       |
| Tratamento de erros | 2    | Segue: membro ausente vira `FileNotFoundError(path) from exc` (`arquivos/fsspec/implementations/tar.py:140`), igual a `_open` (`:128`). Nenhum trecho contraria. |  | `docs/source/developer.rst:60-64`, `fsspec/implementations/tar.py:122`, `:128` e `:130` na revisão inicial `459ee8d` |
| Padrão arquitetural          | n/a  |                                       |                                    |                       |
| Práticas de teste | 0    | Nenhum trecho aplica o critério: a implementação não escreveu teste nenhum (só `tar.py` foi alterado). | Práticas de teste: pytest, arquivo `test_*.py`, fixtures reutilizáveis (como `tar_with_one_member`), `assert` nativo e `pytest.raises` | `fsspec/conftest.py:14-15`, `fsspec/implementations/tests/test_tar.py:296-297` (fixture `tar_with_one_member`) e `:316-319` na revisão inicial `459ee8d` |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 6 / 8 = 0,75

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
