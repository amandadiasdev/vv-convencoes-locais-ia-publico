# Ficha de julgamento humano

- **Identificador cego da implementação:**
- **Avaliador:**
- **Data:**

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
- **Cegamento da condição:** o avaliador pontua todos os critérios não marcados
  com `n/a`, independentemente da condição da implementação. Nas implementações
  da condição 1 (sem contexto), o descarte dos critérios que não são de
  superfície é realizado posteriormente pelo script de análise, garantindo o
  cegamento.

| Critério                     | Nota | Justificativa (obrigatória se 0 ou 1) | Critério de referência contrariado | Trecho do repositório |
| ---------------------------- | ---- | ------------------------------------- | ---------------------------------- | --------------------- |
| Nomenclatura                 |      |                                       |                                    |                       |
| Organização estrutural       |      |                                       |                                    |                       |
| Uso de abstrações existentes |      |                                       |                                    |                       |
| Tratamento de erros          |      |                                       |                                    |                       |
| Padrão arquitetural          |      |                                       |                                    |                       |
| Práticas de teste            |      |                                       |                                    |                       |

**Pontuação:** soma obtida / soma máxima dos critérios aplicáveis = ____

## Declaração de cegamento

- [ ] Não sei a condição, o agente nem o número da execução desta implementação.
- [ ] Não participei da redação do `AGENTS.md` experimental.
