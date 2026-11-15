# Teste exploratório: tarefa grande e regras só do AGENTS.md

Este teste fica fora do protocolo. Ele só entra no `protocolo/protocolo.md` se mostrar diferença entre as condições, e as tentativas que não mostrarem diferença ficam registradas na seção "Tentativas" abaixo.

## Por que existe

No estudo principal com o Claude Code, as condições 2 e 3 tiveram zero violações do Ruff nas 80 execuções. As mudanças da condição 2 tinham mediana de 15 linhas adicionadas, e o agente nunca rodou o Ruff nela. Mudança pequena deixa pouca chance de violar regra, e o `AGENTS.md` não tinha o que melhorar. Este teste exige mais em duas frentes.

1. **Tarefa grande.** A tarefa a-5 refaz o commit `9bfa133` do fsspec (22/09/2026), que criou o sistema de arquivos do Internet Archive em 5 arquivos e 537 linhas.
2. **Regras que o código vizinho não mostra.** O `agents-md/repositorio-a.md` é o do estudo com uma seção "Documentação" a mais, com três práticas reais do fsspec (entrada no `docs/source/changelog.rst`, diretiva `.. autoclass::` no `docs/source/api.rst` e docstring numpydoc com a seção `Parameters` na classe nova). O commit original cumpre as três.

O que se espera, como palpite antes dos dados: a condição 2 passa a ter violações do Ruff e quase nunca cumpre as regras de documentação, e a condição 3 fica perto de zero violações e cumpre as regras.

## Arquivos

| Arquivo                                 | Conteúdo                                                                                                  |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `tarefas/a-5.md`                        | Enunciado, revisão inicial `d40e5ed` e critérios de aceitação                                             |
| `agents-md/repositorio-a.md`            | `AGENTS.md` da condição 3, com as três regras novas                                                       |
| `ordem-blocos.csv`                      | Ordem das condições nas 5 execuções, sorteada com a semente 20261115                                      |
| `../dados/exploratorio/linha-base/a-5/` | Linha de base da revisão inicial (Ruff 0.14.3 sem violações, suíte com 1883 testes passando e 7 falhando) |
| `../scripts/verificar_regras.py`        | Confere as três regras no `mudancas.diff` de cada execução                                                |

## Como rodar

Num terminal comum, fora do Claude Code, como na coleta principal:

```bash
make -C "<pasta do repositório>" exploratorio
```

O alvo roda a preparação, os 5 blocos (15 sessões) em `dados/exploratorio/` e as medidas. Se parar no meio, rodar de novo retoma de onde parou. Para medir sem rodar sessões, use `make medir-exploratorio`.

## Resultados

Saem em `dados/exploratorio/`, nos arquivos `automatico.csv` (Ruff), `funcional.csv` (suíte), `regras.csv` (as três regras, com `sim`, `nao` ou `n/a`) e `lotes.csv` (tokens e cota).

## Tentativas

| Data       | Tentativa                                       | Resultado |
| ---------- | ----------------------------------------------- | --------- |
| 15/11/2026 | a-5 com o Claude Code, 5 execuções por condição | pendente  |
