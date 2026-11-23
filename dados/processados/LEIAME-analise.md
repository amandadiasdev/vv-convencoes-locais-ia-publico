# Guia dos resultados da análise

Este guia explica cada arquivo que a análise grava, para quem escreve Resultados (#30), Discussão (#31), Conclusão (#32) e ameaças à validade (#33) sem abrir o código. Os arquivos saem de três scripts, `scripts/concordancia.py` (#20), `scripts/analise.py` (#21) e `scripts/tabelas.py` (#22). As regras vêm de `protocolo/protocolo.md`, e cada seção abaixo aponta a seção do protocolo que define o cálculo.

Em 17/11/2026 os arquivos de `concordancia.py` e `analise.py` já existem com os dados reais da coleta de 15/11/2026, e os números já contados estão em `resultados-parciais.md`, nesta pasta. As tabelas e a figura do `tabelas.py` ainda faltam (#22). As frases marcadas como **Exemplo (dados sintéticos)** usam os números dos testes (`scripts/tests/dados_sinteticos.py` e `scripts/tests/test_analise.py`). Elas mostram a forma do relato, e os números do artigo vêm dos dados reais. A forma de escrever o texto do artigo está na seção "Escrita" do `AGENTS.md` da raiz.

## O que os dados reais mudaram em 17/11/2026

As seções abaixo descrevem a regra geral de cada arquivo. Quatro resultados da coleta mudam a leitura delas.

- Nomenclatura (kappa 0,63) e Tratamento de erros (0,65) ficaram abaixo de 0,667 e saíram da análise (Seções 16 e 20). As medidas `nomenclatura` e `nomenclatura_norm` ficaram com `n/a` em todas as células.
- O `s_sup` passou a ser a média de `formatacao` e `lint_norm` (`n_componentes = 2`), e só o `lint_norm` em b-2 e b-4 (`n_componentes = 1`).
- A condição 1 ficou sem pontuação humana, porque o único critério humano dela era a nomenclatura. A medida `humano` vale `n/a` na condição 1, com a marca `avaliacoes_faltantes`, e nenhuma ficha falta.
- A nota de cada critério é a média das notas de P1 e P2. A conciliação saiu (Seção 25.4), e o arquivo manteve o nome `humano-conciliado.csv`.

As notas humanas ainda podem mudar, porque a P2 não respondeu à revisão de 20 notas pedida no PR #71. Se uma nota mudar, rode os scripts de novo e confira cada número de kappa, pontuação humana, T1 e T2.

## Como gerar

Os comandos rodam da raiz do repositório, nesta ordem. O `uv run` instala as versões exatas declaradas no cabeçalho de cada script. O `situacao_coleta.py` usa só a biblioteca padrão e roda depois da última execução da coleta.

```bash
python3 scripts/situacao_coleta.py --csv   # depois da coleta, grava tentativas-invalidas.csv
uv run scripts/concordancia.py   # notas originais de P1 e P2 (#20)
python3 scripts/media_notas.py   # média das notas, Seção 25.4, grava humano-conciliado.csv
uv run scripts/analise.py        # depois da média e do mapeamento cego (#16)
uv run scripts/tabelas.py
```

| Script               | Lê                                                                                                                                 | Grava                                                                                                               |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `situacao_coleta.py` | `dados/brutos/` e `ordem-blocos.csv`                                                                                               | `tentativas-invalidas.csv`                                                                                          |
| `concordancia.py`    | `humano-avaliador-1.csv` (X), `humano-avaliador-2.csv` (Y)                                                                         | `concordancia.csv`                                                                                                  |
| `media_notas.py`     | `humano-avaliador-1.csv`, `humano-avaliador-2.csv`                                                                                 | `humano-conciliado.csv`                                                                                             |
| `analise.py`         | `automatico.csv`, `humano-conciliado.csv`, `mapeamento-cego.csv`, `linha-base.csv`, `concordancia.csv`, `tentativas-invalidas.csv` | `resultados.csv`, `testes.csv`, `corte.csv`, `invalidas-por-condicao.csv`                                           |
| `tabelas.py`         | `resultados.csv`, `testes.csv`, `concordancia.csv`, `automatico.csv`, `invalidas-por-condicao.csv`                                 | `dados/processados/tabelas/*.csv`, `dados/processados/tabelas-tex/*.tex`, `dados/processados/figuras/dispersao.pdf` |

Os arquivos sem pasta indicada ficam em `dados/processados/`.

Bibliotecas usadas, com a versão que o protocolo pede para registrar (Seções 8.9, 8.11 e 11): NumPy 2.3.5, SciPy 1.16.3, statsmodels 0.14.6, scikit-learn 1.7.2, pandas 2.3.3, Jinja2 3.1.6 e Matplotlib 3.10.7. O `testes.csv` repete as versões do SciPy e do statsmodels em cada linha.

## Palavras e valores que aparecem em todos os arquivos

- **Célula:** uma combinação de repositório, tarefa, condição e agente. Cada célula tem 5 execuções na camada automática e 2 execuções avaliadas por pessoas.
- **Agente:** `claude-code` (Claude Code), o único agente do estudo (protocolo, Seção 25).
- **Condição:** `1` sem contexto, `2` com o repositório, `3` com o repositório e o `AGENTS.md`.
- **`n/a`:** não havia o que medir. Uma execução sem linha Python adicionada, uma execução com falha, a formatação nas tarefas b-2 e b-4 ou um critério pré-marcado como inaplicável. O `n/a` sai da conta e nunca vira 0, porque 0 quer dizer "mediu e deu zero" (Seções 8.6, 8.10 e 12.2).
- **Execução com falha:** `status` igual a `falha` ou `timeout` no `automatico.csv`, ou formatação igual a `erro_de_sintaxe`. A execução sai das duas medidas automáticas, e a célula é calculada com as execuções que sobraram (Seção 8.6). Com a repetição da Seção 19, a tentativa inválida é refeita e não entra no `automatico.csv`, e essa regra vale só para uma célula parada para revisão do grupo.
- **Sinalização:** marca uma célula que precisa de aviso na tabela. `formatacao_nao_cobrada` nas tarefas b-2 e b-4 (Seção 12.3), `execucoes_faltantes` quando a célula tem menos de 5 densidades válidas (Seção 8.6) e `avaliacoes_faltantes` quando tem menos de 2 avaliações humanas. Nas tabelas do artigo as marcas viram as letras `f`, `e` e `a`.
- **Números:** os CSVs de `dados/processados/` guardam 10 casas com ponto decimal. Os arquivos `.tex` mostram 2 casas com vírgula, e os valores p mostram 4.

## `concordancia.csv`: concordância entre X e Y (#20)

Uma linha por critério da ficha e uma linha `geral`, com todos os pares juntos. O cálculo usa as notas originais de cada avaliadora, antes da média das duas (Seções 7 e 25.4), com kappa de Cohen de pesos lineares na escala 0, 1 e 2.

| Coluna             | Significado                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------------- |
| `criterio`         | nome do critério como está na ficha, ou `geral`                                                   |
| `n_pares`          | pares (implementação, critério) com nota numérica nas duas avaliações                             |
| `kappa_linear`     | kappa de Cohen com pesos lineares, ou `indefinido`                                                |
| `taxa_divergencia` | fração dos pares com notas diferentes, sem desconto do acaso                                      |
| `n_na_divergente`  | pares em que uma avaliação deu nota e a outra marcou `n/a`. Eles ficam fora do kappa (Seção 8.10) |
| `leitura`          | `descartado`, `provisorio`, `confiavel` ou `indefinido`, pelos limiares da Seção 16               |
| `motivo`           | por que o kappa ficou indefinido, quando ficou                                                    |

**Como ler.** O kappa mede a concordância que sobra depois de descontar o acaso. Vale 1 com concordância perfeita e 0 quando a concordância é igual à do acaso. Abaixo de 0,667 o critério é **descartado da análise**, de 0,667 a 0,8 sustenta só conclusões provisórias e acima de 0,8 é confiável (Seção 16). O kappa fica indefinido quando as duas avaliações deram a mesma nota a todos os pares, porque o acaso já explica toda a concordância. O kappa de um critério com poucos pares muda muito com uma nota só, por isso `n_pares` aparece sempre ao lado. A taxa de divergências é o número fácil de explicar ao leitor, e o kappa é o número que decide.

**Efeito na análise.** O `analise.py` lê esta tabela e tira da pontuação humana todo critério com leitura `descartado`. A linha `geral` só informa e não descarta nada.

**Onde entra no artigo.** Tabela de concordância em Resultados (#30). Discussão (#31), quando um critério teve kappa baixo e o texto dele permite leituras diferentes. Ameaças à validade (#33), em validade de conclusão e de construto.

**Exemplo (dados sintéticos).** "No critério Nomenclatura, X e Y deram notas diferentes em 2 dos 4 pares (taxa de divergências de 0,50). O kappa linear foi de 0,43, abaixo do corte de 0,667, e o critério saiu da análise (Seção 16)."

## `resultados.csv`: medidas de cada célula (#21)

Uma linha por célula e medida. As colunas que não se aplicam a uma medida ficam com `n/a`.

| Coluna                                 | Significado                                                                             |
| -------------------------------------- | --------------------------------------------------------------------------------------- |
| `repo`, `tarefa`, `condicao`, `agente` | a célula                                                                                |
| `medida`                               | qual número a linha traz (tabela seguinte)                                              |
| `n`                                    | quantas observações válidas entraram                                                    |
| `valor`                                | o valor da célula, o número que segue para os testes e as tabelas                       |
| `mediana`, `q1`, `q3`, `iqr`           | só na densidade, sobre as execuções válidas, por interpolação linear (Seção 8.11)       |
| `valor_1`, `valor_2`, `diferenca_abs`  | só nas medidas humanas, as duas execuções avaliadas e a distância entre elas (Seção 10) |
| `n_componentes`                        | só em `s_sup`, quantos componentes entraram na média                                    |
| `sinalizacao`                          | as marcas da célula, separadas por `+`                                                  |

| `medida`            | O que é                                                                                                                                                    | Faixa e direção           | Seção             |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- | ----------------- |
| `densidade`         | violações do Ruff por 100 linhas adicionadas. `valor` é a mediana das execuções válidas                                                                    | 0 ou mais, menor é melhor | 6, 8.11, 12.2     |
| `formatacao`        | proporção de execuções conformes ao `ruff format` ($P_{form}$)                                                                                             | 0 a 1, maior é melhor     | 8.3, 12.3         |
| `humano`            | pontuação humana composta, soma obtida / soma máxima dos critérios aplicáveis. `valor` é a média das duas execuções. Na condição 1 só a nomenclatura conta | 0 a 1, maior é melhor     | 7, 8.2, 8.5, 13.2 |
| `nomenclatura`      | nota de nomenclatura. `valor` é a média das duas execuções                                                                                                 | 0 a 2, maior é melhor     | 8.1, 13.2         |
| `lint_norm`         | $D_{lint\_norm}$, a densidade mediana posta na faixa das 16 células do mesmo agente nas condições 1 e 2                                                    | 0 a 1, maior é melhor     | 13.1              |
| `nomenclatura_norm` | $N_{nom\_norm}$, a nota de nomenclatura dividida por 2                                                                                                     | 0 a 1, maior é melhor     | 8.1               |
| `s_sup`             | pontuação de superfície composta, a média de formatação, `lint_norm` e `nomenclatura_norm`                                                                 | 0 a 1, maior é melhor     | 8.1, 13.1         |

**Como ler.** A mediana e o IQR (amplitude interquartil) existem só para as 5 execuções automáticas. A célula humana tem 2 execuções, e por isso mostra os dois valores e a diferença absoluta, sem mediana nem IQR (Seção 10). Um IQR grande ou uma diferença absoluta grande dizem que o agente variou muito entre execuções da mesma célula. O `lint_norm` vale 1 na célula do agente com menos violações e 0 na célula com mais. Ele compara células do mesmo agente e só existe nas condições 1 e 2. Quando todas as células do agente têm a mesma densidade, ele vale 1 em todas. Uma célula com densidade muito alta empurra as outras para perto de 1, e por isso os três componentes aparecem separados ao lado de `s_sup` (Seção 13.1). Nas tarefas b-2 e b-4 a formatação é `n/a`, e `s_sup` é a média de dois componentes, com `n_componentes = 2` e a marca `formatacao_nao_cobrada`.

**Onde entra no artigo.** Tabelas descritivas por agente em Resultados (#30). Discussão (#31), para os exemplos de células que variaram muito. Ameaças à validade (#33), em validade interna, quando houver execuções faltantes.

**Exemplo (dados sintéticos), medida automática.** "No Claude Code, na tarefa a-2 e condição 1, a densidade mediana foi de 4,5 violações por 100 linhas (IQR 1,0, 5 execuções). Na tarefa a-1 e condição 2, uma execução esgotou o tempo, e a célula ficou com 4 execuções e mediana de 1,25."

**Exemplo (dados sintéticos), medida humana.** "No Claude Code, na tarefa a-3 e condição 2, as duas execuções avaliadas tiveram pontuação 0,50, com diferença absoluta 0."

**Exemplo (dados sintéticos), superfície.** "No Claude Code, na tarefa b-2 e condição 2, sem formatação cobrada, a pontuação de superfície foi de 0,74, média do lint normalizado (0,98) e da nomenclatura normalizada (0,50)."

## `testes.csv`: os dois testes (#21)

Uma linha por teste da Seção 8.8. T1 responde a QP1 (condição 1 contra 2, variável `s_sup`). T2 responde a QP2 (condição 2 contra 3, variável `humano`).

| Coluna                                         | Significado                                                                         |
| ---------------------------------------------- | ----------------------------------------------------------------------------------- |
| `teste`, `questao`, `agente`                   | qual teste                                                                          |
| `condicao_a`, `condicao_b`                     | as duas condições comparadas, da que vem antes para a que vem depois                |
| `variavel`                                     | `s_sup` ou `humano`, o `valor` da célula em `resultados.csv`                        |
| `n_tarefas`, `tarefas`                         | tarefas com valor nas duas condições. São 8 quando nada falta                       |
| `n_sem_empate`                                 | tarefas que sobraram depois de tirar os empates (`zero_method="wilcox"`, Seção 8.9) |
| `estatistica`                                  | estatística W do Wilcoxon pareado bilateral, a menor soma de postos                 |
| `p_bruto`                                      | valor p do Wilcoxon, exato com 8 tarefas                                            |
| `p_holm`                                       | valor p corrigido por Holm-Bonferroni sobre os 2 testes (Seção 8.8)                 |
| `rejeita_holm`                                 | `sim` quando `p_holm` fica em 0,05 ou abaixo                                        |
| `delta_cliff`                                  | delta de Cliff da condição b contra a condição a (Seção 11)                         |
| `magnitude_delta`                              | `desprezivel`, `pequeno`, `medio` ou `grande`, pelos limiares de Romano (Seção 15)  |
| `mediana_a`, `mediana_b`                       | mediana dos valores das tarefas em cada condição                                    |
| `metodo`, `versao_scipy`, `versao_statsmodels` | como o teste rodou e com quais versões                                              |

**Como ler o valor p.** Com 8 tarefas o teste é exploratório (Seção 8.9). O menor valor p possível é 0,0078, quando as 8 tarefas melhoram na mesma direção. Um empate tira uma tarefa do teste e sobe o mínimo para 0,0156. Com o Holm sobre 2 testes, o menor p precisa ficar em 0,025 ou abaixo. Uma tarefa empatada ainda deixa chegar lá (0,0156), e duas já impedem, porque o mínimo com 6 tarefas é 0,0312. Quando todas as tarefas empatam, o teste não roda, e `p_bruto` fica `n/a`. Ele continua contado entre os 2 testes da correção.

**Como ler o delta de Cliff.** O delta compara cada tarefa da condição b com cada tarefa da condição a e vai de -1 a 1. Nas duas variáveis, maior quer dizer mais aderente. Um delta positivo quer dizer que a condição b (2 na QP1, 3 na QP2) teve valores maiores. Um delta de 1 quer dizer que todo valor da condição b superou todo valor da condição a, e um delta perto de 0 quer dizer que as duas se misturam. A magnitude lê o módulo do delta. Abaixo de 0,147 o efeito é desprezível, de 0,147 a menos de 0,33 é pequeno, de 0,33 a menos de 0,474 é médio e de 0,474 para cima é grande (Seção 15). Como o teste tem pouco poder, o peso da evidência fica no delta e na descrição das células (Seção 11).

**Onde entra no artigo.** Tabela de testes em Resultados (#30), com p bruto e corrigido lado a lado. A primeira frase da Discussão (#31) para cada questão de pesquisa. Conclusão (#32). Ameaças à validade (#33), em validade de conclusão, pelo poder baixo do teste.

**Exemplo (dados sintéticos).** "No Claude Code (T1), a pontuação de superfície mediana subiu de 0,00 na condição 1 para 0,83 na condição 2. As 8 tarefas melhoraram, sem empate (W = 0, p bruto = 0,0078, p corrigido por Holm = 0,0156). O delta de Cliff foi de 1,00, um efeito grande."

## `corte.csv`: tarefas anteriores à data de corte (Seção 14)

Uma linha por grupo, condição e medida. O grupo `antes_do_corte` reúne as tarefas cujo commit de origem é anterior à data de corte do modelo (b-2, b-3 e b-4). O grupo `demais` reúne as outras. As colunas são `agente`, `grupo`, `condicao`, `medida` (`densidade`, `formatacao` ou `humano`), `n_tarefas`, `mediana` (dos valores das células) e `tarefas`.

**Como ler.** A análise é só descritiva e fica fora dos 2 testes. Compare a distância entre a condição 1 e as condições 2 e 3 nos dois grupos. Se a condição 1 das tarefas antigas ficar mais perto das outras condições do que nas demais tarefas, o modelo pode ter lembrado o projeto pelo treino. As três tarefas são do repositório B, e o efeito do corte se mistura com o do repositório. Na b-2 e na b-4 a formatação é `n/a`, e o grupo pode ficar com `n_tarefas = 0` nessa medida.

**Onde entra no artigo.** Ameaças à validade (#33), em validade interna. Discussão (#31), se houver sinal.

**Exemplo (dados sintéticos).** "No Claude Code, a pontuação humana mediana na condição 1 foi de 0,00 nas três tarefas anteriores ao corte (b-2, b-3 e b-4) e de 0,00 nas cinco demais. Na condição 3 foi de 1,00 nos dois grupos. A distância entre as condições é a mesma nos dois grupos, e a ameaça fica registrada como prevista e sem sinal nos dados."

## `invalidas-por-condicao.csv`: tentativas inválidas (Seção 19)

Toda célula termina a coleta com cinco execuções válidas, e cada tentativa inválida é repetida (Seção 19). Uma tentativa é inválida quando a sessão não terminou sozinha dentro do limite de tempo, quando o diff não acrescenta nem modifica nenhum arquivo `.py` ou `.pyi`, ou quando algum desses arquivos tem erro de sintaxe. O `analise.py` lê a lista das tentativas inválidas em `tentativas-invalidas.csv`, gravada pelo `scripts/situacao_coleta.py --csv` a partir de `dados/brutos/tentativas-invalidas/`, e conta as válidas no `automatico.csv`. Sem o `tentativas-invalidas.csv` a análise para com um aviso, porque o arquivo precisa existir mesmo quando não houve nenhuma tentativa inválida (nesse caso ele tem só o cabeçalho).

Uma linha por agente, condição e motivo, e mais uma linha `todos` por agente e condição, que soma os motivos.

| Coluna                 | Significado                                                                                                                                            |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `agente`, `condicao`   | o agente e a condição                                                                                                                                  |
| `motivo`               | `tempo_esgotado` (passou dos 30 minutos), `falha_da_sessao` (erro da ferramenta, da API ou do diff), `sem_codigo_python`, `erro_de_sintaxe` ou `todos` |
| `tentativas_invalidas` | quantas tentativas inválidas tiveram esse motivo                                                                                                       |
| `execucoes_afetadas`   | em quantas execuções (repositório, tarefa e número da execução) elas aconteceram                                                                       |
| `tentativas_validas`   | execuções válidas do agente na condição, que são 40 com a coleta completa (8 tarefas com 5 execuções)                                                  |
| `taxa_invalidas`       | `tentativas_invalidas` dividido por todas as tentativas do agente na condição, válidas e inválidas                                                     |

**Como ler.** A taxa da linha `todos` responde a pergunta "de cada 100 tentativas deste agente nesta condição, quantas precisaram ser repetidas?". As linhas de cada motivo mostram de onde vieram as repetições. Repetir até dar certo guarda só o código que deu certo, por isso as medidas de aderência não mostram as tentativas perdidas. Se uma condição tem taxa bem maior que outra, a condição muda também a chance de o agente entregar código Python legível, e a comparação das medidas fica condicionada às tentativas válidas. Compare as condições dentro de cada agente, como nas demais tabelas (Seção 8.7). Um valor de `execucoes_afetadas` menor que `tentativas_invalidas` indica a mesma execução falhando mais de uma vez, e três falhas seguidas param a célula para revisão do grupo.

**Onde entra no artigo.** Resultados (#30), como resultado próprio ao lado das medidas, com a tabela `tentativas-invalidas`. Ameaças à validade (#33), em validade interna e de conclusão, pelo viés de guardar só as tentativas válidas (risco registrado na Seção 19).

**Exemplo (dados sintéticos).** "No Claude Code, a condição 1 precisou de 2 tentativas a mais para chegar às 40 execuções válidas (taxa de 4,8%), uma por tempo esgotado e outra sem código Python, as duas na mesma execução. A condição 3 teve uma tentativa com erro de sintaxe (2,4%). As outras condições não tiveram tentativas inválidas."

## Tabelas para o artigo (#22)

O `tabelas.py` grava cada tabela duas vezes, com o mesmo nome. O CSV em `dados/processados/tabelas/` guarda os números sem arredondar. O `.tex` em `dados/processados/tabelas-tex/` tem só o miolo `tabular`, no padrão `booktabs`. A legenda e o rótulo ficam escritos à mão no `sigconf.tex`, e o miolo entra com `\input{tabelas/<nome>.tex}`. A coluna `Sinal` usa `f` (formatação não cobrada), `e` (execuções faltantes) e `a` (avaliação faltante), e a legenda da tabela precisa explicar as letras que aparecerem.

| Arquivo                | Colunas                                                                                                         | Origem                       | Seção do artigo                     |
| ---------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------- | ----------------------------------- |
| `automaticas-<agente>` | Tarefa, Condição, Densidade (mediana), IQR, Execuções, Formatação, Sinal                                        | `resultados.csv`             | Resultados (#30), descritiva da QP2 |
| `superficie-<agente>`  | Tarefa, Condição, Formatação, Lint, Nomenclatura, Composta, Componentes, Sinal                                  | `resultados.csv`             | Resultados (#30), QP1               |
| `humano-<agente>`      | Tarefa, Condição, Execução 1, Execução 2, Diferença, Média, Sinal                                               | `resultados.csv`             | Resultados (#30), QP2               |
| `testes`               | Teste, Questão, Agente, Condições, Tarefas, Sem empate, W, p bruto, p Holm, Delta de Cliff, Magnitude           | `testes.csv`                 | Resultados (#30) e Discussão (#31)  |
| `concordancia`         | Critério, Pares, Kappa, Leitura, Divergência, n/a divergente                                                    | `concordancia.csv`           | Resultados (#30)                    |
| `tentativas-invalidas` | Agente, Condição, Tempo esgotado, Falha da sessão, Sem código Python, Erro de sintaxe, Inválidas, Válidas, Taxa | `invalidas-por-condicao.csv` | Resultados (#30) e ameaças (#33)    |

Na tabela `superficie`, Lint e Nomenclatura já estão normalizados de 0 a 1, e Composta é o $S_{sup}$. Na tabela `humano`, a pontuação da condição 1 conta só a nomenclatura (Seção 8.5).

## Figura `dispersao.pdf` (#22)

Um painel por agente. Cada coluna é uma célula (rótulo `tarefa cN`), cada ponto é a densidade de violações de uma execução válida e o traço preto marca a mediana. A cor e o formato do ponto dizem a condição (círculo azul para 1, quadrado laranja para 2, triângulo verde para 3). Os pontos de uma célula ficam um pouco afastados na horizontal para que execuções com o mesmo valor apareçam todas. Uma coluna com pontos espalhados mostra uma célula em que o agente variou muito entre execuções. A figura não tem data de criação embutida, e rodar o script de novo com os mesmos dados dá o mesmo arquivo.

**Onde entra no artigo.** Resultados (#30), como figura de variabilidade da geração. Ameaças à validade (#33), em validade interna.

**Exemplo (dados sintéticos), legenda.** "Densidade de violações das execuções de cada célula, por agente. Na condição 1 as cinco execuções vão de 3,5 a 5,5 violações por 100 linhas, e nas condições 2 e 3 ficam abaixo de 2."

## O que ainda não está aqui

O `funcional.csv` já existe, e a tabela de correção funcional ainda falta no `tabelas.py`. Ela é parte da #22 e fica à parte da aderência (Seção 5).
