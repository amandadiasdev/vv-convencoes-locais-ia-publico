# Ficha de julgamento humano

- **Identificador cego da implementação:** dd51dbcc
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
| Nomenclatura | 2    | Segue: os métodos novos usam os nomes `snake_case` da API (`invalidate_cache`, `ukey`, `checksum`, `_ukey` assíncrono) em `arquivos/fsspec/implementations/dirfs.py:424-436`. Nenhum trecho contraria. |  | `fsspec/spec.py:151`, `fsspec/implementations/dirfs.py:20` e `:65` na revisão inicial `d548583` |
| Organização estrutural | 2    | Segue: os métodos entram na classe existente em `arquivos/fsspec/implementations/dirfs.py`, ao lado das outras delegações (depois de `sign`). Nenhum trecho contraria. |  | `fsspec/implementations/dirfs.py:20` e `fsspec/implementations/tests/test_dirfs.py:63-64` na revisão inicial `d548583` |
| Uso de abstrações existentes | 2    | Segue: cada método delega a `self.fs` com o caminho de `self._join(...)`, como os métodos vizinhos (`arquivos/fsspec/implementations/dirfs.py:424-436`). Nenhum trecho contraria. |  | `fsspec/spec.py:151`, `fsspec/implementations/dirfs.py:20` (`DirFileSystem(AsyncFileSystem, ChainedFileSystem)`) e `:65` (`_join`) na revisão inicial `d548583` |
| Tratamento de erros          | n/a  |                                       |                                    |                       |
| Padrão arquitetural | 2    | Segue: a mudança fica só na implementação e não acrescenta import; o núcleo não foi alterado. |  | `fsspec/spec.py:1-40`, `fsspec/spec.py:979` e `fsspec/implementations/dirfs.py:1-4` na revisão inicial `d548583` |
| Práticas de teste | 0    | Nenhum trecho aplica o critério: a implementação não escreveu teste nenhum (só `dirfs.py` foi alterado). | Práticas de teste: pytest, arquivo `test_*.py`, fixtures reutilizáveis (como `dirfs`), `assert` nativo e `pytest.raises` | `fsspec/conftest.py:14-15`, `fsspec/implementations/tests/test_dirfs.py:63-64` (fixture `dirfs`) e `:248` na revisão inicial `d548583` |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = 8 / 10 = 0,80

## Declaração de cegamento

- [x] Não sei a condição, o agente nem o número da execução desta implementação.
- [x] Não participei da redação do `AGENTS.md` experimental.
