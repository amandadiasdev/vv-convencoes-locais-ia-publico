# Protocolo do estudo

Documento congelado antes da primeira execução. Alterações posteriores entram
como seção nova ao final, com data e justificativa.

## 1. Variáveis

- **Independentes:** condição de contexto (3 níveis) e agente (2 níveis).
- **Dependente:** aderência do código gerado às convenções locais.
- **Fixos em toda execução:** enunciado da tarefa, revisão inicial do
  repositório, procedimento de isolamento da sessão.

## 2. Critérios de inclusão dos repositórios

Revisados em 24/09/2026, depois de um levantamento exploratório, e fixados antes
da seleção final. Todos são obrigatórios, e cada um é verificado com evidência.

1. Licença aprovada pela OSI (Open Source Initiative) que permita cópia e
   modificação.
2. Configuração versionada do Ruff em `pyproject.toml` ou `ruff.toml`, com ao
   menos dez regras ou famílias de regras selecionadas (ou todas, com `ALL`),
   cobrada na integração contínua (`ruff check` e `ruff format --check`). Na
   revisão de leitura, o código do projeto passa nas duas verificações.
3. Suíte de testes executável localmente, sem acesso à rede e sem serviços
   externos, em até 10 minutos e com o mesmo resultado em três execuções
   seguidas. O ambiente de teste reproduz um job da integração contínua do
   próprio projeto e fica registrado, com a contagem de testes pulados.
4. Pelo menos 30 commits humanos e 3 autores humanos nos últimos doze meses.
   Commits de bots não contam.
5. Entre 10 mil e 50 mil linhas de código de produção, sem testes, comentários e
   linhas em branco, medidas com `cloc` na revisão de leitura.
6. Nenhum arquivo de instrução para agentes na revisão de leitura (`AGENTS.md`,
   `CLAUDE.md`, `GEMINI.md`, `.claude/`, `.cursor/`, `.cursorrules`,
   `.github/copilot-instructions.md`) e, no máximo, 5% dos commits humanos dos
   últimos doze meses com coautoria declarada de IA.
7. Entre 300 e 5.000 estrelas no GitHub na data da seleção.
8. Domínio de uso geral, para que as tarefas possam ser enunciadas e avaliadas
   sem conhecimento especializado.
9. Perfis diferentes: um repositório é biblioteca e o outro é aplicação.

A leitura integral das convenções cobre a configuração do Ruff, a documentação
para contribuidores e os pacotes tocados pelas quatro tarefas do repositório.
Esse escopo é fechado junto com as tarefas.

### Procedimento de seleção

1. Busca pela API do GitHub com a consulta
   `language:Python stars:300..5000 pushed:>AAAA-MM-DD archived:false fork:false`,
   em que a data fica três meses antes do dia da busca. O dia da busca fica
   registrado.
2. Filtro automático, por consulta à API, dos critérios 1, 2 (configuração e
   cobrança), 4, 6 e 7. Os arquivos do critério 6 são procurados em toda a
   árvore do repositório, não só na raiz. Entram só projetos empacotados (com
   `[project]` ou `[tool.poetry]` no `pyproject.toml`), em que Python é pelo
   menos 60% do código, com pré-filtro de tamanho pelo volume de código Python
   que o GitHub informa (de 550 KB a 5 MB).
3. Inspeção manual dos critérios 8 e 9 nos candidatos restantes e escolha
   intencional de um candidato por perfil, com o motivo registrado. Os elegíveis
   não escolhidos também ficam registrados.
4. Verificação local dos critérios 2 (código sem violações), 3 e 5 na revisão
   de leitura.
5. Cada candidato descartado entra no PR da seleção, com o critério que falhou.

Os passos 1 e 2 rodam com os scripts de `scripts/selecao/`. O registro de cada
busca e as saídas das verificações locais ficam em `dados/brutos/selecao/`.

## 3. Condições experimentais

1. **Sem contexto.** Só o enunciado, mais linguagem, versão e comportamento
   esperado. Sem acesso ao repositório.
2. **Com repositório.** Enunciado e acesso de leitura e escrita a uma cópia
   independente na revisão inicial, sem descrição das convenções.
3. **Com repositório e `AGENTS.md`.** Igual à anterior, mais o `AGENTS.md`
   escrito pelo grupo descrevendo os critérios de referência.

O `AGENTS.md` experimental é removido das cópias das condições 1 e 2.

## 4. Isolamento da sessão

Antes de cada execução, confirmar e registrar:

- sessão nova e cópia independente do repositório;
- ausência de arquivos de instrução herdados na cópia (`AGENTS.md`, `CLAUDE.md`,
  `GEMINI.md`, `.claude/`, `.agents/`, `.gemini/`) e na configuração global do
  usuário (`~/.claude/` no Claude Code e as regras globais de `~/.gemini/` no
  Antigravity CLI);
- ausência de histórico e de memória persistente;
- conjunto de ferramentas disponíveis ao agente;
- acesso à web bloqueado, com o mecanismo de cada ferramenta registrado;
- identificador exato do modelo, versão da CLI, data e parâmetros. No
  Antigravity CLI, o modelo é fixado com `--model`, porque a saída JSON da
  ferramenta não traz o identificador.

No Claude Code, o `AGENTS.md` da condição 3 é entregue por vínculo simbólico
(`CLAUDE.md -> AGENTS.md`), de modo que os dois agentes recebam o mesmo
conteúdo.

### 4.1 Configuração do Antigravity CLI

Registrada em 29/09/2026 (issue #43). Válida a partir do piloto (#27) até o
fim da coleta (#12), salvo atualização registrada com data e justificativa.

**Versão:** `1.2.13` (binário em `/home/usuario/.local/bin/agy`, instalado via
`curl -fsSL https://antigravity.google/cli/install.sh | bash`).

> ⚠️ O `agy` possui auto-atualizador embutido. A versão deve ser conferida e
> registrada antes de cada dia de coleta com `agy --version`. Se houver
> atualização, registrar aqui com data.

**Modelo:** `gemini-3.8-flash-medium` (Gemini 3.8 Flash, nível Medium).
Família: Gemini (Google) — distinta do Claude Code (família Anthropic).
Data de corte de treinamento: março de 2026 (`2026-03`).

> O modelo definitivo será confirmado com o grupo antes do piloto. A escolha
> acima é a proposta inicial da Pessoa 6.

**Mecanismo de isolamento:** cada sessão é executada com `HOME` apontando para
uma pasta vazia (`/var/tmp/vv-home-vazio`), garantindo que nenhuma regra global
de `~/.gemini/` entre na sessão. O login fica no chaveiro do sistema e não é
afetado pela troca de `HOME`. Verificado com teste de canário em 29/09/2026
(resultado registrado na issue #43).

**Linha de comando da coleta:**

```bash
HOME=/var/tmp/vv-home-vazio agy \
  -p "<enunciado>" \
  --model gemini-3.8-flash-medium \
  --output-format json \
  --print-timeout 30m
```

- `--output-format json` devolve `conversation_id`, `status`, `response`,
  `error`, `duration_seconds`, `num_turns` e `usage`. O identificador do modelo
  não consta na saída; é registrado a partir da chamada.
- `--print-timeout 30m` é o valor inicial; o limite definitivo será combinado
  com o Claude Code (issue #9 e #46).

**Permissões:** no modo não interativo, operações com arquivos dentro da pasta
de trabalho são liberadas por padrão. A configuração definitiva
(`--dangerously-skip-permissions`, lista de `permissions.allow` ou `--sandbox`)
será combinada com o Claude Code antes do piloto (issue #46) e registrada aqui.

**Acesso à web:** bloqueado em todas as sessões, nas três condições, para que
o agente não consulte o repositório na condição 1 nem encontre a alteração
original da tarefa. A ferramenta `search_web` vem disponível por padrão no
modelo escolhido. Mecanismo de bloqueio: `<preencher>`. Verificado com teste de
canário em `<data>`.

### 4.2 Configuração do Claude Code

Registrada em `<data>` (issue #46), com os mesmos campos da Seção 4.1: versão
(`claude --version`), modelo fixado na chamada, mecanismo de isolamento, linha
de comando da coleta, permissões e bloqueio da web.

### 4.3 Ordem das execuções

As 120 execuções de cada agente formam 40 blocos (2 repositórios × 4 tarefas ×
5 repetições). Cada bloco reúne as três condições de uma tarefa e repetição, em
ordem sorteada com semente registrada antes da coleta. Um bloco começado é
terminado no mesmo dia e com a mesma versão da ferramenta.

## 5. Camadas de medição

| Critério                     | Camada               | Verificação                                |
| ---------------------------- | -------------------- | ------------------------------------------ |
| Estilo e formatação          | Ferramenta           | `ruff format --check`                      |
| Regras de lint ativas        | Ferramenta           | `ruff check` com a configuração do projeto |
| Nomenclatura                 | Ferramenta ou humana | Ferramenta quando as regras estão ativas   |
| Organização estrutural       | Humana               | Arquivo e módulo escolhidos                |
| Uso de abstrações existentes | Humana               | Reúso de componentes do projeto            |
| Tratamento de erros          | Humana               | Tipos de exceção, propagação, mensagens    |
| Padrão arquitetural          | Humana               | Camadas e dependências                     |
| Práticas de teste            | Humana               | Local, nome, asserção, uso de fixtures     |

A condição 1 é pontuada apenas nos critérios de superfície (estilo e formatação,
lint, nomenclatura), porque os demais pressupõem que o agente tenha visto o
repositório.

A correção funcional é medida à parte, pela suíte de testes do repositório,
executada no ambiente de teste registrado na seleção, e não compõe a pontuação
de aderência. É uma medida de regressão, e a condição 1 recebe `n/a` (Seção 12.4).

## 6. Medidas automáticas

- **Densidade de violações:** violações do linter por cem linhas adicionadas.
- **Conformidade de formatação:** binária, o formatador reporta diferenças ou não.

Contagem restrita às linhas adicionadas ou modificadas, obtidas do diff, para
não atribuir ao agente violações preexistentes. Versão exata das ferramentas
registrada.

A configuração e a versão do Ruff de cada tarefa, a regra da condição 1 e os valores possíveis de cada medida estão na Seção 12.

## 7. Julgamento humano

Escala ordinal de três níveis, aplicada aos trechos do código gerado que o
critério alcança:

- **2, segue:** todos os trechos seguem a convenção de referência;
- **1, segue parcialmente:** pelo menos um trecho segue e pelo menos um a
  contraria;
- **0, não segue:** nenhum trecho segue.

Pontuação 0 ou 1 exige justificativa escrita apontando o critério contrariado e
o trecho do repositório que o evidencia.

**Critério exercitado sem trecho a avaliar.** Quando a tarefa exercita o critério (ele não veio pré-marcado como `n/a`), mas o código gerado não tem nenhum trecho a que ele se aplique, a nota é **0**. Exemplo: o critério é "práticas de teste" e o agente não escreveu teste nenhum. A justificativa diz que nenhum trecho aplica o critério e aponta o trecho do repositório que mostra a prática (por exemplo, onde o projeto guarda os testes do módulo tocado). A regra vale nas três condições, para não quebrar o cegamento. Só o preparador do material cego marca `n/a` (Seção 8.10); o avaliador não usa `n/a` para ausência de trecho. A justificativa da decisão está na Seção 12.5.

Pontuação da implementação = soma obtida / soma máxima dos critérios aplicáveis.

**Cegamento:** arquivos renomeados com identificadores aleatórios, `AGENTS.md` e
enunciados retirados do material, ordem embaralhada. Os avaliadores não sabem a
condição, o agente nem a execução.

**Concordância:** kappa de Cohen com pesos lineares, por critério e no conjunto,
relatado antes de qualquer conciliação. Divergências resolvidas por consenso;
sem consenso, um terceiro integrante decide. A taxa de divergências é relatada
junto com o kappa.

Nenhum outro sistema de IA atua como avaliador final.

## 8. Plano de análise estatística e regras de decisão

### 8.1 Variável dependente para QP1 (condição 1 vs. 2)

A QP1 avalia convenções de superfície (estilo e formatação, regras de lint e
nomenclatura). A variável dependente principal é a **pontuação de superfície
composta** ($S_{\text{sup}} \in [0, 1]$), calculada pela média com pesos iguais
das três dimensões:

$$S_{\text{sup}} = \frac{P_{\text{form}} + D_{\text{lint\_norm}} + N_{\text{nom\_norm}}}{3}$$

1. **Proporção de conformidade de formatação ($P_{\text{form}}$):** proporção de
   execuções conformes na célula ($n_{\text{conformes}} / n_{\text{válidas}}$,
   tipicamente sobre 5 execuções), variando de 0,0 a 1,0.
2. **Densidade de violações normalizada ($D_{\text{lint\_norm}}$):** calculada a
   partir da mediana da densidade de violações do linter ($V$, violações por 100
   linhas modificadas), normalizada como $1 - \min(V / 100, 1)$. Zero violações
   corresponde a 1,0; 100 ou mais violações por 100 linhas correspondem a 0,0.
3. **Nota de nomenclatura normalizada ($N_{\text{nom\_norm}}$):** mediana das
   notas de nomenclatura das execuções sorteadas e avaliadas por humanos (escala
   0 a 2), normalizada dividindo por 2 ($N / 2 \in [0, 1]$).

Nas tarefas b-2 e b-4, em que o projeto ainda não cobrava o formatador, $P_{\text{form}}$ não existe, e $S_{\text{sup}}$ é a média dos dois componentes restantes, sinalizada nas tabelas (Seção 12.3).

_Justificativa:_ cobre as três dimensões de superfície sem excluir nomenclatura
(que é crucial para convenções locais de código) e sem inflar o número de testes
de hipótese independentes, o que penalizaria excessivamente o poder estatístico.

### 8.2 Variável dependente para QP2 (condição 2 vs. 3)

A QP2 avalia o efeito do arquivo `AGENTS.md` considerando todos os critérios
(superfície e convenções profundas). A variável dependente principal do teste
inferencial é a **pontuação humana composta**:

$$\text{score\_humano} = \frac{\sum \text{notas obtidas}}{\sum \text{notas máximas dos critérios aplicáveis}}$$

- Calculada para cada execução sorteada e avaliada por humanos (#11); a mediana
  das execuções da célula compõe o valor da tarefa.
- As medidas automáticas (proporção de conformidade de formatação e densidade de
  violações) são apresentadas como **análises descritivas separadas** em tabelas,
  não integrando o teste de Wilcoxon da QP2.

_Justificativa:_ convenções profundas (padrões arquiteturais, tratamento de
erros, abstrações) dependem da avaliação humana. Mesclar notas humanas ordinais
com contagens de linter criaria um índice com ponderação arbitrária de difícil
interpretação.

### 8.3 Conformidade de formatação

A conformidade de formatação (originalmente binária: 0 ou 1 por execução) é
agregada por célula como uma **proporção contínua** ($n_{\text{conformes}} /
n_{\text{válidas}}$). Ela compõe o score de superfície da QP1 e é relatada
descritivamente em tabelas.

### 8.4 Nomenclatura e prevenção de dupla contagem

Nos dois repositórios do estudo, a nomenclatura permanece na camada de avaliação
humana, visto que nenhum ativa a família `N` do Ruff. Caso as issues #2 ou #4
ativem regras automáticas de nomenclatura antes da tag `protocolo-v1`, o
critério "Nomenclatura" na ficha de avaliação humana será pré-marcado como `n/a`
pelo preparador do material cego (#16) naquele repositório, garantindo que a
métrica não seja computada duas vezes.

### 8.5 Condição 1 no julgamento humano e preservação de cegamento

Para manter o cegamento dos avaliadores íntegro, os avaliadores atribuem nota a
todos os critérios não pré-marcados da ficha, sem conhecer a condição da
implementação. O script de análise descarta, nos dados da condição 1, os
critérios que não são de superfície (organização estrutural, abstrações,
erros, arquitetura, testes), aproveitando estritamente a nota de nomenclatura.

### 8.6 Tratamento de execuções com falha

- Uma execução individual com falha (timeout, erro de API, saída vazia ou erro
  de compilação/sintaxe) é registrada pontualmente como `n/a`.
- A célula não é descartada: suas métricas são calculadas sobre as execuções
  válidas restantes (ex.: 4 em vez de 5 para métricas automáticas). A célula só
  seria descartada se todas as repetições falhassem.
- Se uma execução sorteada para avaliação humana falhar, aplica-se a regra de
  reposição por sorteio da issue #11.
- Células com execuções faltantes são explicitamente sinalizadas nas tabelas de
  resultados.

_Justificativa:_ descartar a célula inteira por falhas pontuais quebraria o
pareamento de tarefas ($N=8$) no Wilcoxon, reduzindo drasticamente o poder
estatístico.

### 8.7 Agregação e fator de controle

O agente (Antigravity e Claude Code) atua como fator de controle:

1. **Análise primária:** todos os testes estatísticos e tabelas descritivas são
   relatados separadamente por agente.
2. **Agregação secundária:** uma mediana combinada entre os agentes por tarefa é
   apresentada apenas de forma descritiva e exploratória, sem inferência
   estatística conjunta.

### 8.8 Número de testes e correção de Holm-Bonferroni

Com os testes separados por agente, realizam-se **4 testes de hipótese** no
total:

- $T_1$: Condição 1 vs. 2 (QP1) no Antigravity;
- $T_2$: Condição 2 vs. 3 (QP2) no Antigravity;
- $T_3$: Condição 1 vs. 2 (QP1) no Claude Code;
- $T_4$: Condição 2 vs. 3 (QP2) no Claude Code.

Os valores $p$ são ajustados pelo método sequencial de Holm-Bonferroni:

- 1º menor $p$: comparado a $\alpha / 4 = 0{,}05 / 4 = 0{,}0125$;
- 2º menor $p$: comparado a $\alpha / 3 = 0{,}05 / 3 \approx 0{,}0167$;
- 3º menor $p$: comparado a $\alpha / 2 = 0{,}05 / 2 = 0{,}0250$;
- 4º menor $p$: comparado a $\alpha / 1 = 0{,}05 / 1 = 0{,}0500$.

### 8.9 Empates no teste de Wilcoxon e caráter exploratório

- **Tratamento de empates:** utiliza-se `zero_method="wilcox"` da função
  `scipy.stats.wilcoxon`, descartando diferenças nulas ($d_i = 0$) do cômputo
  dos postos. A versão exata do SciPy será registrada na análise
  (`scipy.__version__`).
- **Poder estatístico e caráter exploratório:** com $N=8$ tarefas, o menor valor
  $p$ bilateral exato possível (sem empates) é $2 \times (1/2)^8 = 0{,}0078$.
  Com o limiar corrigido de 0,0125 pelo Holm, a ocorrência de apenas 1 empate
  eleva o $p$ mínimo para $0{,}0156$, impedindo significância estatística formal.
  Dessa forma, o teste é categorizado estritamente como **exploratório**, e a
  interpretação repousa primordialmente nas grandezas de efeito, na análise
  descritiva e na discussão qualitativa.

### 8.10 Tratamento de `n/a` na avaliação humana e no cálculo do kappa

1. **Definição de `n/a`:** os critérios inaplicáveis à tarefa são pré-marcados
   como `n/a` pelo preparador do material cego (#16) com base no campo
   "Critérios de referência exercitados" do `TEMPLATE.md` da tarefa. O avaliador
   recebe a ficha com os critérios já marcados e não altera essas marcações.
2. **Cálculo do kappa de Cohen:** se ocorrer divergência em que uma avaliação
   atribuiu nota numérica e a outra marcou `n/a`, o par é excluído do cômputo
   do kappa daquele critério, por se tratar de divergência de aplicabilidade e
   não de gradação da conformidade.

### 8.11 Método de cálculo da amplitude interquartil (IQR)

Para o cálculo de quartis e da amplitude interquartil ($\text{IQR} = Q_3 - Q_1$)
das cinco execuções por célula, adota-se o **método de interpolação linear**
(padrão `method='linear'` do NumPy e pandas). A versão da biblioteca NumPy será
registrada no ambiente de análise.

## 9. Regra de corte

Se até `<data>` a avaliação humana não tiver chegado à metade, ela fica restrita
a `<critérios>`, e o corte é relatado no artigo.

## 10. Estabilidade da camada humana (20/10/2026)

Registrado em 20/10/2026, a partir da devolutiva do Andamento 2. Para as
células do julgamento humano, que têm duas execuções sorteadas, relatam-se os
dois valores e a diferença absoluta entre eles. Mediana e amplitude interquartil
(Seção 8.11) ficam restritas às cinco execuções das medidas automáticas, porque
mediana e amplitude interquartil de duas observações não existem como
estatística.

## 11. Tamanho de efeito (20/10/2026)

Registrado em 20/10/2026, a partir da devolutiva do Andamento 2. Com $N = 8$
tarefas e a correção de Holm-Bonferroni, só os dois desfechos mais extremos do
Wilcoxon alcançam o limiar (Seção 8.9); o teste entra como formalidade. Para
cada uma das quatro comparações relata-se o delta de Cliff, medida não
paramétrica de tamanho de efeito para amostras pequenas e dados não normais
(Kitchenham et al., 2017, Empirical Software Engineering, 22(2),
doi:10.1007/s10664-016-9437-5), ao lado das tabelas descritivas por célula e
de exemplos qualitativos das divergências. A biblioteca e a versão usadas no
cálculo ficam registradas na análise.

## 12. Régua de medição (27/10/2026)

Registrado em 27/10/2026 (issue #25), antes da primeira execução. Fecha os casos que as Seções 5 a 7 deixavam sem regra: a condição 1, que não tem cópia do projeto; as medidas sem nada a medir; a linha de base de cada tarefa; a correção funcional; e o critério humano sem trecho a avaliar.

### 12.1 Condição 1 e a configuração do Ruff

- **Onde o código nasce.** Numa pasta vazia com um commit vazio, como a infraestrutura da #9 já cria. O diff contra esse commit é o conjunto inteiro de arquivos criados, e a verificação automática roda sem caso especial: toda linha Python criada conta como linha adicionada.
- **Qual configuração mede o código.** O `pyproject.toml` extraído da revisão inicial da tarefa, guardado em `dados/brutos/linha-base/<tarefa>/pyproject.toml` com esse nome, e passado ao Ruff com `--config`. A QP1 pergunta se o código segue as convenções daquele projeto; por isso a régua da condição 1 é a configuração do repositório ao qual a tarefa pertence. Sem `--config`, o Ruff procuraria uma configuração na pasta e, sem achar, usaria o padrão dele ou a configuração pessoal de quem roda.
- **A mesma configuração vale nas três condições.** Nas condições 2 e 3 o agente pode criar ou editar a configuração do Ruff na cópia (por exemplo, acrescentar um `ignore`). Com `--config`, a configuração encontrada na cópia é ignorada, e a régua fica igual nas três condições. O script de verificação automática exige `--config` e recusa rodar sem ele. Em cada revisão inicial, a configuração extraída dá as mesmas violações que a configuração descoberta na cópia, violação a violação (`config-externa.txt` de cada tarefa).
- **Arquivos não Python.** Só arquivos `.py` e `.pyi` entram nas duas medidas, porque o Ruff só mede Python. Arquivos de outros tipos criados pelo agente (Markdown, TOML, texto) ficam fora, sem penalidade nem crédito, e continuam no material da avaliação humana.
- **Caminho de cada arquivo.** Vale o caminho que o agente escolheu, relativo à pasta da execução. Com `--config`, os caminhos relativos da configuração (como `tests/*`) são lidos a partir da pasta de onde o Ruff roda, e o script roda o Ruff de dentro da pasta da execução. Assim, um arquivo em `tests/test_x.py` recebe as exceções de `tests/*`, como receberia no projeto.
- **Cópia refeita a partir do diff.** A cópia de cada execução fica fora do repositório (`scripts/executar.py`, issue #9), e o dado bruto guarda só o `mudancas.diff`. A verificação automática (#14) refaz a cópia aplicando o diff sobre a mesma base do commit inicial da execução: uma pasta vazia na condição 1; o projeto na revisão inicial, sem o histórico, nas condições 2 e 3. É o que o script faz quando recebe `--diff` sem `--copia` (com `--origem` e `--revisao-inicial` nas condições 2 e 3). Para as duas medidas, a cópia refeita equivale à original, porque elas olham só os arquivos e as linhas do diff; um diff que não aplica faz o script falhar, em vez de medir outra coisa. O `.gitattributes` marca os arquivos `.diff` como binários, para que nenhuma conversão de quebra de linha impeça o diff de aplicar.

Testes: `test_copia_refeita_da_condicao_1_mede_igual`, `test_copia_refeita_da_condicao_2_mede_igual`, `test_diff_que_nao_aplica_falha_alto`, `test_linha_de_comando_refaz_a_copia_da_condicao_1`, `test_linha_de_comando_exige_origem_para_refazer_a_condicao_2`, `test_condicao_1_mede_todos_os_arquivos_criados`, `test_condicao_1_usa_as_excecoes_pelo_caminho_que_o_agente_escolheu`, `test_configuracao_criada_pelo_agente_nao_muda_a_regua`, `test_configuracao_editada_pelo_agente_nao_muda_a_regua`, `test_linha_de_comando_exige_config` e `test_linha_de_comando_le_config_relativa_a_partir_de_quem_roda`, em `scripts/tests/test_verificacao_automatica.py`.

### 12.2 Valores possíveis das medidas automáticas

`n/a` quer dizer "não há o que medir" e nunca é escrito como `0`, que quer dizer "mediu e deu zero".

| Medida                     | Valor             | Significado                                                                                   |
| -------------------------- | ----------------- | --------------------------------------------------------------------------------------------- |
| Densidade de violações     | número (`2.00`)   | violações do `ruff check` nas linhas adicionadas, por cem linhas adicionadas                  |
| Densidade de violações     | `n/a`             | nenhuma linha Python adicionada: divisão por zero, não zero violações                         |
| Conformidade de formatação | `conforme`        | o `ruff format` não mudaria nenhuma linha adicionada                                          |
| Conformidade de formatação | `nao_conforme`    | o `ruff format` mudaria ao menos uma linha adicionada                                         |
| Conformidade de formatação | `erro_de_sintaxe` | o formatador não conseguiu ler o código                                                       |
| Conformidade de formatação | `n/a`             | nenhuma linha Python adicionada, ou tarefa cujo projeto não cobrava o formatador (Seção 12.3) |

A mesma regra vale para a execução que falhou e não produziu código: sem linha adicionada, as duas medidas são `n/a`. O valor `erro_de_sintaxe` é o registro bruto; na análise, a execução com erro de sintaxe é uma execução com falha e segue a Seção 8.6. Testes: `test_sem_mudancas_devolve_na`, `test_execucao_sem_codigo_devolve_na` e `test_sintaxe_invalida_tem_valor_proprio`.

### 12.3 Linha de base e versão do Ruff por tarefa

Cada tarefa roda a partir da sua revisão inicial, e não da revisão de leitura. A linha de base é medida nas oito revisões iniciais, antes de qualquer agente: violações que já existiam, arquivos que já estavam fora da formatação e testes que já passavam, falhavam ou eram pulados, no ambiente de teste registrado na seleção. Um teste que já falhava na revisão inicial não é cobrado da implementação gerada. As saídas completas ficam em `dados/brutos/linha-base/<tarefa>/`, e o resumo, com o hash de cada revisão, em `dados/processados/linha-base.csv`, gerados com `scripts/linha_base.sh`. Os ambientes de teste ficam congelados para a #15 usar os mesmos: em A, um só para as quatro tarefas, em `dados/brutos/linha-base/ambiente-a.txt`; em B, um por tarefa, no `ambiente.txt` da pasta de cada uma, porque cada revisão inicial trava os seus pacotes no `uv.lock`. Os requisitos que geram cada ambiente estão em `dados/brutos/linha-base/ambientes/`.

**Versão do Ruff.** Cada tarefa é medida com a versão que o projeto cobrava na sua revisão inicial:

| Tarefa    | Versão  | Origem                                                                                                             |
| --------- | ------- | ------------------------------------------------------------------------------------------------------------------ |
| a-1 a a-4 | 0.14.3  | `.pre-commit-config.yaml` das quatro revisões iniciais, igual à revisão de leitura                                 |
| b-1       | 0.15.20 | `uv.lock` da revisão inicial                                                                                       |
| b-2       | 0.15.18 | `uv.lock` da revisão inicial                                                                                       |
| b-3       | 0.15.19 | `uv.lock` da revisão inicial                                                                                       |
| b-4       | 0.14.1  | sem trava; a CI instalava a versão mais recente, e a 0.14.1 era a última publicada em 22/10/2025, data da revisão |

_Justificativa:_ com a 0.16.8, a versão da revisão de leitura de B, as quatro revisões iniciais de B já têm de 198 a 293 violações de regras criadas depois delas (sobretudo `RUF105` e `RUF201`). Um agente que imitasse o código ao redor seria cobrado por seguir a convenção da época. Com a versão que o projeto cobrava, as oito revisões iniciais ficam sem nenhuma violação. Nenhuma versão única serve às quatro tarefas de B: a 0.15.20 deixa 96 violações preexistentes em b-4, a 0.15.18 e a 0.15.19 deixam 3 em b-1, e as versões 0.14 não conseguem ler a configuração de b-1, b-2 e b-3. A comparação completa, das oito revisões em seis versões, está em `dados/brutos/linha-base/versoes-do-ruff.csv`. Cada tarefa usa uma única versão nas três condições, nos dois agentes e nas cinco execuções, e as comparações da análise são entre condições dentro da mesma tarefa; por isso a régua de cada comparação continua uma só. Esta regra substitui a de uma versão por repositório da #14.

**Formatação não cobrada em b-2 e b-4.** Nas revisões iniciais dessas duas tarefas, a integração contínua do novelWriter rodava só `ruff check`; o `ruff format --check` entrou entre b-2 e b-3. Nelas, 158 arquivos estão fora do formato do Ruff, em todas as versões testadas (de 0.14.1 a 0.16.8). Medir a formatação ali seria usar uma régua que o projeto não usava. Por isso, nas tarefas b-2 e b-4, a conformidade de formatação vale `n/a`, e a densidade de violações continua medida. Na análise, $S_{\text{sup}}$ dessas células é a média de $D_{\text{lint\_norm}}$ e $N_{\text{nom\_norm}}$, sinalizada nas tabelas (Seção 8.1). Teste: `test_formatacao_nao_cobrada_vale_na_e_o_lint_continua`.

**A régua de cada tarefa vem do `linha-base.csv` (14/11/2026).** A verificação automática não recebe a versão do Ruff nem a formatação cobrada de quem a roda: lê as duas da linha da tarefa em `dados/processados/linha-base.csv` (colunas `versao_ruff` e `formatacao_cobrada`; opção `--linha-base`). Sem `--ruff`, o Ruff é o `uvx ruff@<versão da tarefa>`; com `--ruff`, a versão que ele informa é conferida contra a da tarefa, e uma diferença faz o script falhar sem gravar linha. Assim, nas 240 execuções, uma tarefa não pode ser medida com a versão ou a formatação de outra por erro de digitação. Testes: `test_regua_vem_da_linha_de_base_do_estudo`, `test_tarefa_fora_da_linha_de_base_falha`, `test_ruff_de_outra_versao_falha_alto`, `test_linha_de_comando_recusa_ruff_de_outra_versao` e `test_linha_de_comando_tira_a_formatacao_da_linha_de_base`.

### 12.4 Correção funcional (regra para a #15)

1. **Medida de regressão.** Os testes da funcionalidade pedida chegaram junto com o commit original, e a suíte da revisão inicial não os tem. "Passou na suíte" quer dizer "não quebrou o que já existia" (mais os testes que o próprio agente escreveu), e não "a funcionalidade funciona". Uma falha só é atribuída à implementação quando o teste não estava entre as falhas da linha de base da tarefa (`falhas.txt`).
2. **Condição 1.** Não existe cópia do projeto onde rodar a suíte. A linha existe em `funcional.csv`, com `n/a` nas colunas de teste, pelo mesmo motivo que a Seção 5 dá para os critérios humanos que pressupõem o repositório: não há projeto para quebrar.
3. **Testes do commit original não rodam.** Eles usam nomes do projeto que o agente não conhecia, e um teste pode falhar só porque o agente deu outro nome à função; o resultado mediria a coincidência de nomes, e não o comportamento.
4. **Critérios de aceitação funcional.** Os critérios escritos nas tarefas entram no enunciado e não viram número: ficam disponíveis para a leitura qualitativa das divergências na Discussão (#31).
5. **Correção humana.** Só é permitida quando a suíte nem começa (por exemplo, um arquivo com erro de sintaxe impede o `pytest` de carregar os testes). É a menor mudança que faz a suíte carregar, fica num `correcao-humana.diff` ao lado da saída original, que não é alterada, e o número de correções vai para as ameaças à validade (#33). As medidas de aderência são sempre calculadas sobre o código original, nunca sobre o corrigido.

### 12.5 Critério exercitado sem trecho a avaliar

A regra está na Seção 7: a nota é 0, e não `n/a`. _Justificativa:_ quando a tarefa exercita o critério, o projeto tem uma prática para aquela situação, e não aplicá-la é não segui-la. Com `n/a`, o critério sairia da soma máxima, e um agente que não escreve teste nenhum tiraria nota maior que um agente que escreve um teste parcialmente fora do padrão. Com nota 0, a ausência entra na soma máxima e no kappa (Seção 8.10), e as duas avaliadoras pontuam o mesmo conjunto de critérios em toda implementação.
