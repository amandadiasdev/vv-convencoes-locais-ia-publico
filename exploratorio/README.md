# Teste exploratório: tarefas grandes e regras só do AGENTS.md

Este teste é exploratório e está resumido na Seção 25.3 do `protocolo/protocolo.md`. Cada tentativa, com ou sem diferença, fica registrada na seção "Tentativas" abaixo.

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

## Outros modelos da família

A mesma bateria (6 tarefas, condições 2 e 3, 4 execuções, mesma ordem sorteada) roda também com o Claude Haiku 5.5 e o Claude Opus 5.5, para ver se o efeito do `AGENTS.md` muda com o porte do modelo. Os três modelos têm data de corte de treinamento em junho de 2026, segundo a tabela de https://platform.claude.com/docs/en/models/overview (consultada em 15/11/2026), e todas as tarefas são de julho a outubro de 2026. O esforço continua fixo em `medium`, como no Sonnet. O Opus não rodou, por decisão de 16/11/2026, e o alvo dele fica no `Makefile` sem dados.

| Modelo            | Comando                   | Pasta dos dados                   |
| ----------------- | ------------------------- | --------------------------------- |
| Claude Sonnet 5.5 | `make exploratorio`       | `dados/exploratorio/tentativa-2/` |
| Claude Haiku 5.5  | `make exploratorio-haiku` | `dados/exploratorio/haiku-5-5/`   |
| Claude Opus 5.5   | `make exploratorio-opus`  | `dados/exploratorio/opus-5-5/`    |

O lote para antes de começar um bloco quando a última leitura da cota de 5 horas passa de 85%, e basta rodar o mesmo comando de novo depois que a janela reiniciar. A opção `OPCOES="--cota-maxima 1"` desliga essa trava. Para os testes estatísticos de um modelo, passe a pasta dele ao `estatistica.py`.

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

| Tentativa | Data            | O que rodou                                                                                       | Resultado                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| --------- | --------------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | 15/11/2026      | a-5 nas condições 1, 2 e 3, 5 execuções, em `dados/exploratorio/tentativa-1/`                     | Ruff: violações em 5 de 5 execuções da condição 1, 2 de 5 da condição 2 e 0 de 5 da condição 3. Suíte sem falha nova em nenhuma. Regras (versão em que a numpydoc valia só para a classe de sistema de arquivos): changelog em 4 de 5 na condição 2 e 5 de 5 na 3, `api.rst` em 5 de 5 nas duas, numpydoc em 3 de 5 na condição 2 e 5 de 5 na 3.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2         | 15/11/2026      | a-5, a-6, a-8, b-6, b-7 e b-8, condições 2 e 3, 3 execuções, em `dados/exploratorio/tentativa-2/` | Ruff: violações em 6 de 18 execuções da condição 2 (2 de 9 em A e 4 de 9 em B) e 0 de 18 da condição 3. Formatação fora do padrão em 6 de 18 na condição 2 e 2 de 18 na 3 (as duas em b-6). Suíte: falha nova em 2 de 18 na condição 2 (a-6 execução 2 e b-7 execução 3) e 0 de 18 na 3, sem teste sumido. Regras de A: changelog em 2 de 9 na condição 2 e 9 de 9 na 3, `api.rst` em 3 de 3 nas duas, numpydoc em 1 de 16 itens na condição 2 e 2 de 16 na 3. Tokens por sessão (mediana): 1,01 milhão na condição 2 e 1,11 milhão na 3. Sem teste estatístico, com 3 execuções por célula.                                                                                                                                                                                                                                                                                        |
| Haiku     | 15 e 16/11/2026 | Bateria da tentativa 2 com 4 execuções e o Claude Haiku 5.5, em `dados/exploratorio/haiku-5-5/`   | Ruff: violações em 0 de 24 execuções nas duas condições, e o agente rodou o Ruff por conta própria em 22 de 24 sessões sem o `AGENTS.md` (o Sonnet rodou em 9 de 24). Formatação fora do padrão em 0 de 24 na condição 2 e 2 de 24 na 3 (b-6 e b-7). Suíte: falha nova em 0 de 24 na condição 2 e 2 de 24 na 3 (a-6 execução 1, num teste criado pelo agente, e b-7 execução 1, num teste da interface gráfica), sem teste sumido. Regras de A: changelog em 5 de 12 na condição 2 e 12 de 12 na 3, `api.rst` em 3 de 4 e 4 de 4, numpydoc em 4 de 27 itens e 12 de 24. Mediana de 460 linhas adicionadas na condição 2 e 485 na 3. O lote gastou 251,5 milhões de tokens (o Sonnet gastou 62,9 milhões), US$ 19,54 pela tabela de preços e 4 pontos percentuais da cota semanal. McNemar com Holm: changelog p = 0,016 e 0,063 com Holm, e as outras medidas com p de 0,5 ou mais. |

Na tentativa 1, o `AGENTS.md` mudou durante a medida, e duas medidas da suíte foram refeitas com a versão da sessão, guardada em `tentativa-1/agents-md-repositorio-a.md`.

## Testes estatísticos da tentativa 2

**Execução 4, acrescentada depois dos dados.** Com 3 execuções, nenhum teste passou de 0,05 depois da correção de Holm. Em 15/11/2026, depois de ver esses resultados, a P4 decidiu acrescentar uma execução 4 em cada tarefa (12 sessões, ordem sorteada com a semente 202611153), porque o McNemar do Ruff precisa de 8 blocos discordantes e, na taxa observada, 24 blocos bastam. A decisão é fixa: a coleta para na execução 4, qualquer que seja o resultado, e o Wilcoxon por tarefa fica fora da meta. Acrescentar dados depois de olhar o valor p aumenta a chance de falso positivo, e por isso a tabela abaixo, com 3 execuções, fica registrada como está, e o resultado com 4 execuções entra numa tabela própria.

O `estatistica.py` roda dois testes. O McNemar exato compara, em cada um dos 18 blocos (tarefa e execução), o resultado sim ou não das duas condições, e a correção de Holm ajusta os quatro valores p. O Wilcoxon pareado por tarefa, o mesmo do estudo (Seção 8.9), compara a densidade média do Ruff nas 6 tarefas.

| Medida                        | Só sem `AGENTS.md` | Só com | p     | p com Holm |
| ----------------------------- | ------------------ | ------ | ----- | ---------- |
| Violação do Ruff              | 6                  | 0      | 0,031 | 0,094      |
| Sem changelog (9 blocos de A) | 7                  | 0      | 0,016 | 0,063      |
| Fora da formatação            | 5                  | 1      | 0,219 | 0,438      |
| Falha nova na suíte           | 2                  | 0      | 0,500 | 0,500      |

O Wilcoxon por tarefa teve 3 pares não nulos (a-5, b-7 e b-8, todos com mais violações sem o `AGENTS.md`) e deu p = 0,25. Nenhum resultado passa de 0,05 depois da correção. A direção é a mesma em todas as medidas, e os blocos de uma mesma tarefa não são independentes, então o McNemar superestima a evidência.

### Com a execução 4 (24 blocos, 48 sessões)

| Medida                         | Só sem `AGENTS.md` | Só com | p     | p com Holm |
| ------------------------------ | ------------------ | ------ | ----- | ---------- |
| Sem changelog (12 blocos de A) | 9                  | 0      | 0,004 | 0,016      |
| Violação do Ruff               | 7                  | 0      | 0,016 | 0,047      |
| Falha nova na suíte            | 3                  | 0      | 0,250 | 0,500      |
| Fora da formatação             | 6                  | 2      | 0,289 | 0,500      |

O changelog e a violação do Ruff ficam abaixo de 0,05 depois da correção de Holm. Como o teste rodou duas vezes (com 18 e com 24 blocos), cada rodada usa metade do limiar, 0,025, o que equivale a dobrar o p. Assim, o changelog fica em 0,031 e continua significativo, e o Ruff fica em 0,094 e deixa de ser. A formatação e a falha nova não passam. O Wilcoxon por tarefa ficou igual, com 3 pares não nulos e p = 0,25. Em números absolutos: violação do Ruff em 7 de 24 execuções sem o `AGENTS.md` e 0 de 24 com ele, formatação fora do padrão em 7 e 3, falha nova em 3 e 0, changelog em 3 de 12 e 12 de 12, e mediana de tokens por sessão de 0,88 milhão e 1,09 milhão. Os limites da seção anterior continuam valendo: a execução 4 entrou depois de ver os dados, e blocos da mesma tarefa não são independentes.
