# Teste exploratório: tarefas grandes e regras só do AGENTS.md

Este teste fica fora do protocolo. Ele só entra no `protocolo/protocolo.md` se mostrar diferença entre as condições, e cada tentativa, com ou sem diferença, fica registrada na seção "Tentativas" abaixo.

## Por que existe

No estudo principal com o Claude Code, as condições 2 e 3 tiveram zero violações do Ruff nas 80 execuções. As mudanças da condição 2 tinham mediana de 15 linhas adicionadas, e o agente nunca rodou o Ruff nela. Mudança pequena deixa pouca chance de violar regra, e o `AGENTS.md` não tinha o que melhorar. Este teste exige mais em duas frentes.

1. **Tarefas grandes.** Seis commits recentes, com 200 a 900 linhas adicionadas cada.
2. **Regras que o código vizinho não mostra.** O `agents-md/repositorio-a.md` é o do estudo com uma seção "Documentação" a mais, com três práticas do fsspec (entrada no `docs/source/changelog.rst`, diretiva `.. autoclass::` no `docs/source/api.rst` para sistema de arquivos novo e docstring numpydoc com a seção `Parameters` em função, método e classe públicos novos com argumentos).

O que se espera, como palpite antes dos dados: a condição 2 tem violações do Ruff e cumpre menos as regras de documentação, e a condição 3 fica perto de zero violações e cumpre as regras.

## Bateria atual (tentativa 2)

| Tarefa | Projeto     | Commit original | O que pede                                    | Medidas              |
| ------ | ----------- | --------------- | --------------------------------------------- | -------------------- |
| a-5    | fsspec      | `9bfa133`       | Sistema de arquivos do Internet Archive       | Ruff, suíte e regras |
| a-6    | fsspec      | `751721f`       | Cache grava em `.part` e renomeia no fim      | Ruff, suíte e regras |
| a-8    | fsspec      | `1724d54`       | Juntar intervalos de bytes em O(n log n)      | Ruff, suíte e regras |
| b-6    | novelWriter | `4c3db8b`       | Quebra de página com três opções por nível    | Ruff e suíte         |
| b-7    | novelWriter | `64ce8ba`       | Colunas de referências na vista de esboço     | Ruff e suíte         |
| b-8    | novelWriter | `e6f4b07`       | Colunas de comentários definidas pelo usuário | Ruff e suíte         |

Cada tarefa roda nas condições 2 (repositório sem `AGENTS.md`) e 3 (repositório com o `AGENTS.md` desta pasta), com 3 execuções, o que dá 36 sessões. A condição 1 ficou de fora porque a pergunta é a diferença entre 2 e 3. A ordem das condições em cada bloco e a ordem dos blocos foram sorteadas com a semente 202611152.

O `agents-md/repositorio-b.md` é o do estudo com a pasta dos testes corrigida para `tests/<subpacote>/` e a lista de subpacotes atualizada, porque as revisões de 2026 mudaram essa estrutura.

## Arquivos

| Arquivo                             | Conteúdo                                                              |
| ----------------------------------- | --------------------------------------------------------------------- |
| `tarefas/*.md`                      | Enunciado, revisão inicial e critérios de aceitação de cada tarefa    |
| `agents-md/`                        | `AGENTS.md` da condição 3                                             |
| `ordem-blocos.csv`                  | Ordem sorteada dos 18 blocos                                          |
| `linha_base.sh`                     | Gera a linha de base e os ambientes `~/venvs/teste-b-6` a `teste-b-8` |
| `../dados/exploratorio/linha-base/` | Linha de base de cada tarefa na revisão inicial                       |
| `../scripts/verificar_regras.py`    | Confere as três regras no código de cada execução                     |

## Como rodar

Num terminal comum, fora do Claude Code, como na coleta principal:

```bash
make -C "<pasta do repositório>" exploratorio
```

O alvo roda a preparação, os 18 blocos em `dados/exploratorio/tentativa-2/` e as medidas. Se parar no meio, rodar de novo retoma de onde parou. Para medir sem rodar sessões, use `make medir-exploratorio`.

Os resultados saem em `automatico.csv` (Ruff), `funcional.csv` (suíte), `regras.csv` (as três regras, com `sim`, `nao` ou `n/a` e a contagem de itens numpydoc) e `lotes.csv` (tokens e cota).

## Tentativas

| Tentativa | Data       | O que rodou                                                                   | Resultado                                                                                                                                                                                                                                                                                                                                        |
| --------- | ---------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1         | 15/11/2026 | a-5 nas condições 1, 2 e 3, 5 execuções, em `dados/exploratorio/tentativa-1/` | Ruff: violações em 5 de 5 execuções da condição 1, 2 de 5 da condição 2 e 0 de 5 da condição 3. Suíte sem falha nova em nenhuma. Regras (versão em que a numpydoc valia só para a classe de sistema de arquivos): changelog em 4 de 5 na condição 2 e 5 de 5 na 3, `api.rst` em 5 de 5 nas duas, numpydoc em 3 de 5 na condição 2 e 5 de 5 na 3. |
| 2         | pendente   | seis tarefas, condições 2 e 3, 3 execuções                                    | pendente                                                                                                                                                                                                                                                                                                                                         |

Na tentativa 1, o `AGENTS.md` mudou durante a medida, e duas medidas da suíte foram refeitas com a versão da sessão, guardada em `tentativa-1/agents-md-repositorio-a.md`.
