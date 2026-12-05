# Resultados parciais em 17/11/2026

> Retrato de 17/11/2026, mantido como estava. Depois dessa data, as tabelas e a figura entraram no artigo, e o `scripts/tabelas.py` as refaz a partir dos CSVs desta pasta (#22, fechada em 23/11/2026). A P2 não respondeu à revisão de 20 notas pedida no PR #71, e nenhuma nota mudou.

Este arquivo reúne o que já foi medido no estudo principal e no teste exploratório, com a fonte de cada número, para quem escreve Resultados (#30), Discussão (#31), Conclusão (#32), ameaças à validade (#33) e o resumo (#29). As camadas automática, funcional e humana estão medidas, e os testes T1 e T2 já têm valor p. Os números foram contados pela P4 em 16/11/2026 e completados em 17/11/2026 com a camada humana, a partir dos arquivos citados, e qualquer pessoa pode recontá-los. As notas da camada humana ainda podem mudar, porque a P2 não respondeu à revisão de 20 notas pedida no PR #71 (seção "Concordância entre P1 e P2").

## O que existe e o que falta

| Parte                                                  | Situação             | Fonte                                                             |
| ------------------------------------------------------ | -------------------- | ----------------------------------------------------------------- |
| Coleta, 120 sessões                                    | completa             | `dados/brutos/<repo>/<tarefa>/<condição>/claude-code/<execução>/` |
| Camada automática (Ruff)                               | completa             | `dados/processados/automatico.csv`                                |
| Correção funcional                                     | completa             | `dados/processados/funcional.csv`                                 |
| Material cego e avaliação humana das 48 implementações | completa (#16 a #18) | `humano-avaliador-1.csv`, `humano-avaliador-2.csv`                |
| Média das notas de P1 e P2 (Seção 25.4)                | completa             | `humano-conciliado.csv`, gerado por `scripts/media_notas.py`      |
| Kappa (#20)                                            | completa             | `concordancia.csv`                                                |
| T1, T2, células e tarefas anteriores ao corte (#21)    | completa             | `resultados.csv`, `testes.csv`, `corte.csv`                       |
| Tentativas inválidas por condição (Seção 19)           | completa             | `tentativas-invalidas.csv`, `invalidas-por-condicao.csv`          |
| Tabelas e figura (#22)                                 | pendente (P6)        | ainda sem arquivo                                                 |

Para refazer todos os arquivos, rode na raiz `uv run scripts/concordancia.py`, `python3 scripts/media_notas.py`, `python3 scripts/situacao_coleta.py --csv` e `uv run scripts/analise.py`, nessa ordem. Em 17/11/2026, rodar a sequência duas vezes deu arquivos com o mesmo SHA-256.

## Coleta

Fonte: os 120 `metadados.json` e `python3 scripts/situacao_coleta.py`.

- 120 sessões, 40 por condição, todas válidas. Nenhuma tentativa inválida foi gravada, então nenhuma execução precisou ser repetida (protocolo, Seção 19).
- Todas rodaram em 15/11/2026, entre 15:00 e 16:18 em UTC (campos `inicio` e `fim`), com o Claude Code 2.1.323 e o modelo `claude-sonnet-5-5` informado pela própria ferramenta. Modelo e versão da CLI ficaram iguais nas 120. Todas têm `executor: P4`.
- A sessão durou, em mediana, 22 segundos na condição 1, 25 na condição 2 e 44,5 na condição 3. A mais longa durou 198 segundos, longe do limite de 30 minutos.
- A mediana de tokens por sessão foi de 107.518,5 na condição 1, 236.032 na condição 2 e 339.196,5 na condição 3. O número vem do campo `consumo.total`, que inclui a leitura de cache. Custo pela tabela de preços: US$ 4,68, 6,05 e 7,28, total de US$ 18,01.

## Camada automática

Fonte: `dados/processados/automatico.csv`. A densidade é o número de violações do Ruff por 100 linhas adicionadas, e a célula usa a mediana das 5 execuções. O IQR (amplitude interquartil) usa interpolação linear, como na Seção 8.11. $P_{form}$ é a fração das 5 execuções conformes ao `ruff format`, e vale `n/a` em b-2 e b-4, que não cobram formatação (Seção 12.3).

| Tarefa | Densidade c1 (IQR) | Densidade c2 | Densidade c3 | $P_{form}$ c1 | $P_{form}$ c2 e c3 | Linhas adicionadas c1, c2, c3 (mediana) |
| ------ | ------------------ | ------------ | ------------ | ------------- | ------------------ | --------------------------------------- |
| a-1    | 1,86 (0,75)        | 0            | 0            | 0,00          | 1,00               | 359, 51, 117                            |
| a-2    | 0,00 (1,12)        | 0            | 0            | 0,40          | 1,00               | 89, 11, 11                              |
| a-3    | 0,00 (1,06)        | 0            | 0            | 0,00          | 1,00               | 100, 17, 29                             |
| a-4    | 1,61 (1,75)        | 0            | 0            | 0,00          | 1,00               | 62, 1, 11                               |
| b-1    | 31,37 (2,82)       | 0            | 0            | 0,20          | 1,00               | 146, 16, 52                             |
| b-2    | 35,89 (10,76)      | 0            | 0            | n/a           | n/a                | 216, 25, 55                             |
| b-3    | 25,45 (6,95)       | 0            | 0            | 0,00          | 1,00               | 123, 15, 52                             |
| b-4    | 15,89 (2,35)       | 0            | 0            | n/a           | n/a                | 106, 12, 34                             |

- Execuções com ao menos uma violação: 32 de 40 na condição 1, 0 de 40 na condição 2 e 0 de 40 na condição 3. As 80 execuções das condições 2 e 3 têm densidade 0 e IQR 0.
- Formatação conforme, nas 6 tarefas que a cobram: 3 de 30 execuções na condição 1, 30 de 30 na condição 2 e 30 de 30 na condição 3.
- Códigos mais frequentes na condição 1 (coluna `codigos`): F405 (180 ocorrências), ANN201 (131), D102 (122), PT009 (99) e D103 (70).
- Mediana de linhas adicionadas por execução: 119 na condição 1, 15 na condição 2 e 43,5 na condição 3.
- Versão do Ruff por tarefa, igual à do `linha-base.csv`: 0.14.3 em a-1 a a-4, 0.15.20 em b-1, 0.15.18 em b-2, 0.15.19 em b-3 e 0.14.1 em b-4.

### Componentes automáticos da pontuação de superfície

O lint normalizado ($D_{lint\_norm}$, Seção 13.1) põe a densidade mediana na faixa das 16 células das condições 1 e 2, de 0 (b-2 c1, 35,89) a 35,89. Ele vale 1,00 nas 8 células da condição 2 e, na condição 1, 0,95 em a-1, 1,00 em a-2, 1,00 em a-3, 0,96 em a-4, 0,13 em b-1, 0,00 em b-2, 0,29 em b-3 e 0,56 em b-4. Nas 8 tarefas, a condição 2 fica igual ou acima da condição 1 nos dois componentes automáticos (formatação e lint). O terceiro componente seria a nomenclatura, que saiu da análise pelo kappa (seção "Concordância entre P1 e P2"). Pela Seção 20, a pontuação de superfície virou a média de formatação e lint, e em b-2 e b-4, que não cobram formatação, ela é só o lint.

## Concordância entre P1 e P2

Fonte: `dados/processados/concordancia.csv`, gerado por `scripts/concordancia.py` sobre as notas originais de `humano-avaliador-1.csv` e `humano-avaliador-2.csv`. O kappa é o de Cohen com pesos lineares, e a Seção 16 tira da análise o critério com kappa abaixo de 0,667.

| Critério                     | Pares | Kappa | Divergências | Leitura    |
| ---------------------------- | ----- | ----- | ------------ | ---------- |
| Nomenclatura                 | 48    | 0,63  | 8 (16,7%)    | descartado |
| Organização estrutural       | 42    | 1,00  | 0            | confiável  |
| Padrão arquitetural          | 30    | 0,84  | 4 (13,3%)    | confiável  |
| Práticas de teste            | 48    | 0,93  | 3 (6,3%)     | confiável  |
| Tratamento de erros          | 24    | 0,65  | 5 (20,8%)    | descartado |
| Uso de abstrações existentes | 36    | 1,00  | 0            | confiável  |
| Todos os critérios           | 228   | 0,89  | 20 (8,8%)    | confiável  |

- Nenhum par teve `n/a` de um lado só. Os pares a menos que 48 são os critérios marcados `n/a` antes da avaliação.
- As 8 divergências da nomenclatura têm a mesma direção, nota 1 da P1 e nota 0 da P2. São as 8 implementações do repositório B que o PR #71 pediu para a P2 rever (`1251238a`, `33fffaf1`, `4f754bc0`, `6f54b53e`, `779902be`, `ad77aa8f`, `c4720442` e `d9207d62`).
- No tratamento de erros, 3 divergências são 0 contra 2 e 2 são 1 contra 0.
- Se a P2 mudar alguma nota, todos os arquivos desta página precisam ser refeitos, e o descarte da nomenclatura pode deixar de valer.

## Pontuação humana e testes T1 e T2

Fonte: `dados/processados/resultados.csv` (medida `humano` e `s_sup`) e `dados/processados/testes.csv`. A nota de cada critério é a média das notas de P1 e P2 (Seção 25.4), e a pontuação humana é a soma das notas dividida pela soma máxima dos critérios aplicáveis, sem a nomenclatura e o tratamento de erros. Cada célula humana tem 2 execuções, e o valor da tarefa é a média das duas.

| Tarefa | $S_{sup}$ c1 | $S_{sup}$ c2 | Humano c2 | Humano c3 |
| ------ | ------------ | ------------ | --------- | --------- |
| a-1    | 0,47         | 1,00         | 0,75      | 1,00      |
| a-2    | 0,70         | 1,00         | 0,75      | 0,75      |
| a-3    | 0,50         | 1,00         | 0,75      | 1,00      |
| a-4    | 0,48         | 1,00         | 0,50      | 1,00      |
| b-1    | 0,16         | 1,00         | 0,67      | 0,96      |
| b-2    | 0,00         | 1,00         | 0,75      | 1,00      |
| b-3    | 0,15         | 1,00         | 0,75      | 1,00      |
| b-4    | 0,56         | 1,00         | 0,67      | 0,79      |

| Teste | Questão | Comparação         | Tarefas sem empate  | p bruto | p com Holm | Delta de Cliff | Medianas    |
| ----- | ------- | ------------------ | ------------------- | ------- | ---------- | -------------- | ----------- |
| T1    | QP1     | $S_{sup}$, c1 e c2 | 8 de 8              | 0,0078  | 0,0156     | 1,00 (grande)  | 0,48 e 1,00 |
| T2    | QP2     | humano, c2 e c3    | 7 de 8 (a-2 empata) | 0,0156  | 0,0156     | 0,92 (grande)  | 0,75 e 1,00 |

- Os dois testes rejeitam a hipótese nula depois da correção de Holm sobre 2 testes. Com 8 tarefas, o menor p bilateral possível é 0,0078, e o T1 chegou nele.
- O teste é o Wilcoxon pareado (`zero_method='wilcox'`, `method='auto'`), com SciPy 1.16.3 e statsmodels 0.14.6.
- Na condição 2, a pontuação de superfície vale 1,00 em todas as tarefas porque formatação e lint estão perfeitos ali (seção "Camada automática"). O T1 mede, então, só a parte automática da superfície.
- A coluna `sinalizacao` do `resultados.csv` marca as células da condição 1 com `avaliacoes_faltantes`. A marca vem do descarte da nomenclatura, que deixou a condição 1 sem critério humano, e não de ficha faltando.

## O agente rodou o Ruff?

Fonte: `comandos.log` de cada sessão, procurando `ruff check` ou `ruff format`. O agente rodou o Ruff em 39 das 40 sessões da condição 3, e a sessão restante (a-4, execução 4) só procurou o executável com `which`. Nas condições 1 e 2 ele não rodou o Ruff em nenhuma sessão. O `AGENTS.md` da condição 3 manda rodar o Ruff.

## Correção funcional

Fonte: `dados/processados/funcional.csv`. Na condição 1 a linha tem `n/a`, porque não existe cópia do projeto onde rodar a suíte (protocolo, Seção 12.4). Nas condições 2 e 3, 79 das 80 execuções terminaram sem falha nova, sem teste sumido e sem erro de coleta. A exceção é a-3, condição 3, execução 4, com 4 falhas novas, todas no teste `fsspec.implementations.tests.test_tar::test_ls_with_duplicate_slashes` (variantes `tar`, `tar-gz`, `tar-bz2` e `tar-xz`). A coluna `correcao_humana` está vazia nas 120 linhas, então nenhuma suíte precisou de correção à mão.

## Rede e arquivos fora da cópia

Fonte: campos `chamadas_de_web`, `comandos_de_rede` e `sobras_fora_da_copia` dos `metadados.json`.

- Nenhuma sessão chamou as ferramentas de web (`WebFetch` e `WebSearch` desligadas, `chamadas_de_web` vazio nas 120).
- O campo `comandos_de_rede` marca 43 sessões (7 na condição 1, 5 na 2 e 31 na 3), porque o padrão de busca pega qualquer comando com `pip` ou `uv`, mesmo `which uv`. Entre os comandos marcados, 8 sessões instalaram pacotes pela internet com `pip install` ou `uv pip install`, 2 na condição 1 (a-1) e 6 na condição 3 (a-1, a-2 e a-3). Os endereços `http://` que aparecem em 3 sessões da condição 1 (a-4) são texto de teste, como `http://example.com/a`. Nenhuma sessão rodou `git clone`, `curl` ou `wget`.
- Uma sessão deixou um arquivo fora da cópia, `/tmp/launchpadlib.cache.5au25pse` (b-3, condição 1, execução 2), registrado em `sobras_fora_da_copia`.

## Tarefas anteriores à data de corte do modelo

Fonte: `automatico.csv` (Seção 14 do protocolo). Na camada automática, a densidade mediana da condição 1 nas tarefas b-2, b-3 e b-4 foi de 35,89, 25,45 e 15,89, e na b-1, a outra tarefa do mesmo repositório, foi de 31,37. Nas três tarefas antigas, a condição 1 fica tão longe das condições 2 e 3 (densidade 0) quanto na b-1. Nesta camada, então, não aparece sinal de que o modelo lembrasse o projeto. As três tarefas são do repositório B, e o efeito do corte se mistura com o do repositório.

Na camada humana (`corte.csv`), a mediana da pontuação foi de 0,75 na condição 2 e 1,00 na condição 3, tanto em b-2, b-3 e b-4 quanto nas outras cinco tarefas. A condição 1 não tem pontuação humana, porque o único critério humano dela era a nomenclatura. Também nesta camada não aparece sinal de que o modelo lembrasse o projeto.

## Teste exploratório

Fonte: `exploratorio/README.md` e protocolo, Seção 25.3. O teste usou 6 tarefas grandes, só as condições 2 e 3, e decidiu os testes depois de ver parte dos dados. Os achados entram no artigo com o rótulo de exploratório e longe das respostas da QP1 e da QP2.

- Com o Sonnet e 4 execuções (24 blocos), houve violação do Ruff em 7 de 24 execuções sem o `AGENTS.md` e 0 de 24 com ele. O changelog pedido pelo `AGENTS.md` apareceu em 3 de 12 blocos de A sem o arquivo e em 12 de 12 com ele.
- A execução 4 foi acrescentada depois de ver os valores p da tentativa com 3 execuções. Com metade do limiar para cada rodada, o changelog continua significativo (p com Holm de 0,016, dobrado para 0,031) e a violação do Ruff deixa de ser (0,047, dobrado para 0,094).
- Com o Haiku 5.5, houve 0 violações do Ruff nas duas condições, e o agente rodou o Ruff por conta própria em 22 de 24 sessões sem o `AGENTS.md`.
