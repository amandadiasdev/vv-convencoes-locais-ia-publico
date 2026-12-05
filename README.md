# Convenções de codificação locais e IA generativa

Protocolo, dados e _scripts_ do estudo sobre aderência de agentes de codificação às convenções locais de um repositório.

Esta é uma cópia pública do repositório de trabalho, que continua privado. Os números de _issue_ (#N) e os _hashes_ de _commit_ citados no protocolo e nos arquivos se referem a esse repositório de trabalho. As pessoas aparecem só pelo papel (P1 a P6).

A versão citada no artigo é a _tag_ `v1.0.0`, arquivada no Zenodo com o DOI [10.5281/zenodo.24869907](https://doi.org/10.5281/zenodo.24869907). O DOI [10.5281/zenodo.24869906](https://doi.org/10.5281/zenodo.24869906) aponta sempre para a versão mais recente.

## Questões de pesquisa

- **QP1:** ao gerar código para um projeto existente, a IA generativa aplica as
  convenções locais do repositório ou reproduz padrões genéricos, isto é, os
  mesmos padrões que produz sem acesso ao projeto?
- **QP2:** de que forma a explicitação das convenções influencia a aderência?

## Desenho do estudo

Experimento com três condições de contexto e um agente, o Claude Code. A unidade de
análise é uma implementação gerada: o conjunto de arquivos que um agente produz
para uma tarefa, em uma condição, em uma execução independente.

| Fator       | Níveis                                                                                                         |
| ----------- | -------------------------------------------------------------------------------------------------------------- |
| Repositório | 2 projetos Python (biblioteca e aplicação), de 10 mil a 50 mil linhas, com Ruff cobrado na integração contínua |
| Tarefa      | 4 por repositório, derivadas de commits reais                                                                  |
| Condição    | 1 sem contexto, 2 com repositório, 3 com repositório e `AGENTS.md`                                             |
| Execução    | 5 repetições independentes por célula                                                                          |
| Agente      | Claude Code                                                                                                    |

2 × 4 × 3 × 5 = **120 implementações geradas**. Todas passam pela
verificação automática. O julgamento humano cobre uma subamostra estratificada
de 2 das 5 execuções por célula, ou seja, **48 implementações** avaliadas por
dois integrantes de forma cega e independente.

## Estrutura

```
protocolo/                 protocolo congelado antes da coleta
  criterios-referencia/    critérios de cada repositório, com evidência arquivo:linha
  tarefas/                 enunciados e critérios de aceitação funcional
  avaliacao/               ficha de julgamento humano e regra de cegamento
  agents-md/               AGENTS.md experimental de cada repositório (condição 3)
scripts/                   seleção, execução isolada, verificação automática, análise
dados/brutos/              saídas completas das 120 execuções
  selecao/                 busca e verificações locais da seleção dos repositórios
dados/processados/         tabelas derivadas e resultados da análise
```

O artigo (LaTeX, formato sigconf da ACM) é editado no Overleaf e fica fora deste repositório. O material do teste exploratório com tarefas grandes (protocolo, Seção 25.3) também fica fora.

Nos arquivos de `dados/brutos/`, o nome de usuário e o nome da máquina de quem rodou as sessões foram trocados em 22/11/2026 por `usuario` e `maquina`. O restante de cada arquivo está como a execução gravou.

## Rodar a coleta com um comando

O `Makefile` da raiz roda blocos inteiros com um comando só, pelo `scripts/rodar_bloco.py` (protocolo, Seção 24). Abra um terminal comum, fora de qualquer agente, e rode de qualquer pasta, com `-C` apontando para o repositório:

```bash
make -C "<pasta do repositório>" tudo
make -C "<pasta do repositório>" piloto-do-zero
make -C "<pasta do repositório>" piloto
make -C "<pasta do repositório>" bloco BLOCOS=3
make -C "<pasta do repositório>" situacao
make -C "<pasta do repositório>" medir
```

O `tudo` roda a suíte dos scripts, a preparação, a coleta inteira do agente e as medidas, e retoma de onde parou se for interrompido. A preparação (`make preparar`) confere os clones, a CLI do agente, a credencial, o `uv` e os pacotes do sistema, cria os ambientes da suíte que faltam em `~/venvs/` e gera os enunciados, sem gastar cota. O `piloto-do-zero` apaga `dados/piloto` e roda o piloto e as medidas dele.

No Ubuntu 24.04 em diante, rode uma vez por máquina `make -C "<pasta do repositório>" liberar-unshare`, que pede `sudo`. A suíte de cada tarefa roda sem rede com `unshare -rn`, e o AppArmor do Ubuntu bloqueia esse comando num terminal comum. Sem a liberação, o `make preparar` aponta o problema e a medida da suíte para sem gravar linha (protocolo, Seção 24, item 8).

O alvo `bloco` faz, nesta ordem:

1. Confere o terminal e gera os enunciados em `/var/tmp/vv-enunciados/`.
2. Roda as três condições do próximo bloco da ordem sorteada, com origem, revisão inicial, enunciado, `AGENTS.md` e modelo montados sozinhos. Pula a condição que já tem execução válida.
3. Repete na hora a tentativa inválida, até dar válida ou a célula parar com três inválidas.
4. Grava uma linha em `<saída>/lotes.csv` (blocos, sessões, tokens, custo pela tabela da API e a cota de 5 horas e da semana) e mostra a situação da coleta.

A cota sai sozinha do trace do Claude Code, que a informa no início de cada sessão. A coluna da última leitura, por isso, não inclui o gasto da última sessão do lote. Para anotar a cota à mão antes e depois do lote, passe `OPCOES=--perguntar-cota`. `BLOCOS=n` roda n blocos em sequência, e `TAREFA=a-1 EXECUCAO=2` pede um bloco específico. Um Ctrl+C grava a tentativa em curso como interrompida e para o lote. O `piloto` é o bloco a-1, execução 1, em `dados/piloto`. O `medir` roda o Ruff e a suíte do projeto em toda execução válida ainda sem linha em `dados/processados/automatico.csv` e `funcional.csv`, e o `medir-piloto` faz o mesmo em `dados/piloto`. Ele extrai sozinho o `pyproject.toml` da revisão inicial e usa os ambientes `~/venvs/teste-a` e `~/venvs/teste-<tarefa>` da seção abaixo. O `make ajuda` lista os alvos. Os clones dos projetos ficam por padrão em `../repositorios-experimento/` (`filesystem_spec` e `novelWriter`), e a pasta de configuração do Claude Code, em `~/vv-config/claude`.

## Rodar uma execução

Uma execução é uma rodada de um agente numa tarefa, numa condição. O
`scripts/executar.py` prepara a cópia, roda a sessão sem intervenção humana e
grava os seis arquivos da execução em
`dados/brutos/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/`.

```bash
python scripts/executar.py \
  --repo a --tarefa a-1 --condicao 3 --agente claude-code --execucao 3 \
  --executor P4 \
  --origem ~/clones/filesystem_spec \
  --revisao-inicial fadea95319b2eeeb87dd78e84a63fc56b2595dff \
  --enunciado /var/tmp/vv-enunciados/a-1.txt \
  --agents-md protocolo/agents-md/repositorio-a.md \
  --modelo <identificador exato do modelo>
```

- Rode de um terminal comum, fora do Claude Code. Com agente de verdade, o script se recusa a rodar quando o ambiente de quem roda tem variável que começa com `CLAUDE` ou `ANTHROPIC`, e lista os nomes, sem os valores. Confira antes com `env | grep -E '^(ANTHROPIC|CLAUDE)'`, que precisa sair vazio. A conferência fica no `contexto.txt`.
- `--executor` é o papel de quem roda a sessão (`P4`, `P5` ou `P6`), nunca o nome. Ele vai para `executor`, no `metadados.json`, e para o `contexto.txt`.
- `--enunciado` é um arquivo com o texto exato enviado ao agente. Gere os 16 arquivos das 8 tarefas com `python3 scripts/gerar_enunciados.py`, que grava em `/var/tmp/vv-enunciados/` o `<tarefa>.txt` (condições 2 e 3, bloco "Enunciado entregue ao agente") e o `<tarefa>-condicao-1.txt` (condição 1, o mesmo bloco seguido do bloco "Informações mínimas da condição 1"). O script imprime o sha256 de cada arquivo (protocolo, Seção 21).
- `--origem` é um clone local do projeto. A cópia é criada sem o histórico do
  git, para que o commit original da tarefa, que é a resposta humana, não exista
  dentro dela.
- `--condicao 1` não tem projeto: não leva `--origem` nem `--revisao-inicial`.
- `--condicao 3` leva o `AGENTS.md` experimental, entregue ao Claude Code pelo
  vínculo `CLAUDE.md -> AGENTS.md`.
- As cópias moram em `/var/tmp/vv-execucoes/` por padrão (`--base`), fora da
  pasta pessoal, para que nenhuma pasta acima delas tenha arquivo de instrução.
- O script cancela a execução quando acha arquivo de instrução acima da cópia ou
  regra global do agente, e se recusa a gravar numa pasta de saída que já existe.
  Dado bruto é imutável.
- O Claude Code roda sempre com esforço médio (`--effort medium`) e com a atualização automática desligada (`DISABLE_AUTOUPDATER=1`), passados pelo script (Seção 4.2 do protocolo).
- O Claude Code roda com `--dangerously-skip-permissions`, que libera tudo sem pedir aprovação (Seção 4.2 do protocolo). A opção fica em `modo_de_permissao`, nos metadados.
- A sessão tem 30 minutos (`--limite-min`, Seção 4.6 do protocolo) e roda sem a
  configuração global do usuário: `CLAUDE_CONFIG_DIR` numa pasta limpa e
  `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. Se a pasta limpa deixar a sessão sem credencial,
  aponte `--config-claude` para uma pasta que só tenha a credencial.
- As ferramentas de busca e de leitura de páginas ficam desligadas (Seção 4.4 do
  protocolo) com `--disallowedTools`. Qualquer chamada que escape do bloqueio vai
  para `chamadas_de_web`, nos metadados.
- No fim, a pasta de trabalho da execução, com a cópia, é apagada (Seção 4.7 do
  protocolo), e o estado da sessão em `projects/` também sai. Rode uma execução
  por vez em cada máquina. `--manter-copia` serve só para depurar o script.
- O script só roda em Linux (ou WSL): usa `/var/tmp`, grupos de processo e
  vínculos simbólicos.
- Para testar a preparação sem gastar cota, troque `--modelo` por
  `--agente-falso`: um agente de mentira que só cria um arquivo Python na cópia.

### O que aparece no terminal

No fim de cada sessão, o script mostra um resumo entre linhas de `=====`, com a tarefa, a condição, a execução e a tentativa, o resultado (`VÁLIDA` em verde, `INVÁLIDA` em vermelho), a duração, os arquivos Python alterados, os comandos de rede, os tokens gastos, a cota do plano no início da sessão, as sobras em `/tmp`, onde os arquivos foram gravados, o contador da coleta e o próximo passo. As cores só aparecem num terminal, e `--sem-cor` ou a variável `NO_COLOR` as desligam. O `metadados.json` completo continua na pasta da execução, e `--mostrar-metadados` também o imprime.

Para ver a coleta inteira, com contadores, cores e o comando da próxima execução:

```bash
python3 scripts/situacao_coleta.py --agente claude-code
```

### Sobras fora da cópia

O agente pode criar pastas fora da cópia, como o `/tmp/venv` que apareceu no piloto. O script guarda a lista de `/tmp` e `/var/tmp` antes da sessão e compara depois (protocolo, Seção 22). Uma entrada nova que aparece nos comandos do agente, do mesmo dono e direto numa dessas pastas, é apagada e vai para `sobras_apagadas`. As outras entradas novas não são apagadas, porque podem ser de outro programa, e vão para `sobras_fora_da_copia`. As duas listas ficam nos metadados e no `contexto.txt`. Desde a Seção 24, a sessão tem uma pasta temporária própria (`TMPDIR`) dentro da pasta de trabalho, apagada no fim, e os caches `__pycache__`, `.pytest_cache`, `.ruff_cache` e `.mypy_cache` novos em `/tmp` também saem.

### Repetir a tentativa inválida

Toda célula termina com cinco execuções válidas (Seção 19 do protocolo). No fim da sessão, antes de apagar a cópia, o script confere três pontos. A sessão precisa ter terminado sozinha dentro do limite de tempo (`status` `concluida`), o diff precisa acrescentar ou modificar ao menos um arquivo `.py` ou `.pyi`, e todos esses arquivos precisam passar no `ast.parse` do Python que roda o script. A versão desse Python fica em `versao_python_conferencia`, nos metadados.

- Tentativa válida: os seis arquivos vão para `dados/brutos/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/`, como antes, com `"valida": true`.
- Tentativa inválida: os seis arquivos vão para `dados/brutos/tentativas-invalidas/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/tentativa-<n>/`, com `valida` e `motivo_invalida` no `metadados.json`, e a pasta da execução não é criada. O motivo é `tempo_esgotado`, `falha_da_sessao`, `sem_codigo_python` ou `erro_de_sintaxe`. Ctrl+C, `kill` ou terminal fechado no meio da sessão dão `falha_da_sessao`, com `status` `interrompida` (protocolo, Seção 23). O resumo no fim da sessão mostra `INVÁLIDA (<motivo>)` em vermelho e o próximo passo, e o script termina com código 1.
- Rode de novo o mesmo comando, com o mesmo `--execucao`, logo em seguida, no mesmo bloco, no mesmo dia e com a mesma versão da ferramenta.
- Com três tentativas inválidas na mesma execução, a coleta da célula fica parada para revisão do grupo. O aviso da terceira diz isso, e o script se recusa a começar outra sessão daquela execução até a decisão ser registrada no protocolo.
- Um cancelamento antes do enunciado (arquivo de instrução acima da cópia, por exemplo) não conta como tentativa e não deixa registro.

Para ver o que já foi rodado e a próxima execução de cada agente na ordem sorteada dos blocos (`dados/processados/ordem-blocos.csv`):

```bash
python3 scripts/situacao_coleta.py                       # a coleta inteira
python3 scripts/situacao_coleta.py --csv                 # grava dados/processados/tentativas-invalidas.csv
```

O relatório mostra cada bloco com a situação de cada condição (`válida`, `N inválida(s)`, `PARADA` ou `pendente`), as células paradas para revisão e a opção `--repo ... --execucao ...` da próxima execução. Ao fim da coleta, o `--csv` grava a lista das tentativas inválidas que o `analise.py` usa.

Antes do piloto, o canário do Claude Code confere o isolamento com a mesma linha de comando da coleta (Seção 4.2 do protocolo). Ele mexe por alguns minutos no `~/.claude/CLAUDE.md` de quem roda e devolve o arquivo no fim:

```bash
python3 scripts/canario_claude.py --executor P4 \
  --relatorio ~/vv-canario-relatorios \
  --config-claude <pasta que só tenha a credencial>
```

## Medir a correção funcional

O `scripts/rodar_suite.py` roda a suíte de testes do próprio projeto sobre uma implementação e acrescenta uma linha em `dados/processados/funcional.csv` (Seções 12.4 e 18 do protocolo). Primeiro, crie o ambiente da tarefa uma vez, numa pasta persistente.

```bash
# A, igual nas quatro tarefas
uv venv --python 3.13.15 ~/venvs/teste-a
uv pip install --python ~/venvs/teste-a/bin/python -r dados/brutos/linha-base/ambiente-a.txt
# B, um por tarefa, sem a linha -e da cópia
grep -v '^-e ' dados/brutos/linha-base/b-1/ambiente.txt > /var/tmp/requisitos-b-1.txt
uv venv --python 3.14.4 ~/venvs/teste-b-1
uv pip install --python ~/venvs/teste-b-1/bin/python -r /var/tmp/requisitos-b-1.txt
```

Depois, rode uma implementação a partir da pasta da execução.

```bash
python3 scripts/rodar_suite.py --pasta dados/brutos/a/a-1/2/claude-code/3 \
  --origem ~/clones/filesystem_spec --ambiente ~/venvs/teste-a
```

- Sem `--pasta`, passe `--diff` e `--repo`, `--tarefa`, `--condicao`, `--agente` e `--execucao`.
- A cópia é refeita a partir do `mudancas.diff` numa pasta nova em `/var/tmp/vv-suite/` (`--base`) e apagada no fim. O script não escreve em `dados/brutos/`.
- O script confere que o pacote importado vem da cópia e que o Python, o pytest e os pacotes do ambiente são os da linha de base da tarefa. Se algo não bater, ele para sem gravar linha.
- A condição 1 não leva `--origem` nem `--ambiente`, e a linha sai com `n/a` nas colunas de teste.
- Em B, a máquina precisa dos pacotes do sistema listados em `dados/brutos/linha-base/README.md` (entre eles `qttools5-dev-tools`, `libenchant-2-2` e `hunspell-en-us`).
- Quando a suíte nem carrega, o status é `suite_nao_carregou`. A correção humana, quando a Seção 12.4 permite, é um `correcao-humana.diff` com um `correcao-humana.txt` escritos por uma pessoa na pasta da execução. Rodar de novo aplica a correção e troca a linha.
- Depois da medida, o ambiente fica com a instalação `-e` apontando para a cópia apagada. A próxima medida reinstala a cópia nova.

Os testes rodam com `pytest scripts/tests -v`.

## Preparar o material cego

Depois da coleta, quem não avalia (issue #16) monta o material do julgamento humano com `scripts/preparar_material_cego.py`. O pacote e a chave ficam fora deste repositório, e o script se recusa a gravar dentro dele.

```bash
python3 scripts/preparar_material_cego.py \
  --origem a=~/clones/filesystem_spec --origem b=~/clones/novelWriter \
  --saida ~/vv-cego/material --chave ~/vv-cego-chave
```

- Em cada célula entram as duas primeiras execuções da `ordem_sorteio` do `dados/processados/subamostra.csv` que produziram código (status `concluida` e diff que muda algum arquivo depois da limpeza). As 6 de treino da calibração (#24) saem de fora dessas 96, 3 por repositório.
- `--saida` recebe `pacote-cego/` (96 pastas e `ordem.txt`) e `pacote-treino/` (6 pastas e `ordem-treino.txt`). Cada pasta tem `tarefa.txt`, `revisao.txt`, `mudancas.diff`, `arquivos/` e `ficha.md`, com os `n/a` já marcados.
- `--chave` recebe `mapeamento-cego.csv`, `registro-limpeza.csv` (o que saiu do material e o que falta revisar à mão) e `preparo.json`, com a semente e as substituições feitas pela regra de falha. Ela vai para `dados/processados/` só depois da conciliação (#19).
- Sem `--semente`, o script sorteia uma com `secrets` e a grava em `preparo.json`. Para refazer o mesmo material, passe essa semente. Ela é segredo até a conciliação, porque com ela, o script e os dados brutos qualquer pessoa refaz o mapeamento.
- Antes de enviar o pacote, revise cada linha `revisar` do `registro-limpeza.csv`. Compacte com `zip -r -X`, mande o treino primeiro e as 96 depois da calibração.

## Rodar a análise

Três scripts, nesta ordem, leem os CSVs de `dados/processados/` e seguem as Seções 7, 8 e 10 a 16 do protocolo. Cada um declara as bibliotecas com a versão exata no próprio cabeçalho (PEP 723), e o `uv run` instala essas versões sozinho.

```bash
uv run scripts/concordancia.py   # #20: kappa linear de X e Y, antes da conciliação
uv run scripts/analise.py        # #21: resultados, testes e corte
uv run scripts/tabelas.py        # #22: tabelas em CSV e LaTeX e a figura de dispersão
```

- `concordancia.py` lê `humano-avaliador-1.csv` (X) e `humano-avaliador-2.csv` (Y) e grava `concordancia.csv`.
- `analise.py` lê `automatico.csv`, `humano-conciliado.csv`, `mapeamento-cego.csv`, `linha-base.csv`, `concordancia.csv` e `tentativas-invalidas.csv` (gravado por `python3 scripts/situacao_coleta.py --csv`) e grava `resultados.csv`, `testes.csv`, `corte.csv` e `invalidas-por-condicao.csv`.
- `tabelas.py` grava o CSV de cada tabela em `dados/processados/tabelas/`, o miolo LaTeX em `dados/processados/tabelas-tex/` e `dispersao.pdf` em `dados/processados/figuras/`.

O que cada arquivo de saída contém, como ler cada coluna e onde ele entra no artigo está em `dados/processados/LEIAME-analise.md`.

Os testes da análise usam dados sintéticos e são pulados quando faltam as bibliotecas científicas. Para rodar a suíte inteira com elas:

```bash
uv run --with pytest --with ruff --with numpy==2.3.5 --with scipy==1.16.3 \
  --with statsmodels==0.14.6 --with scikit-learn==1.7.2 --with pandas==2.3.3 \
  --with jinja2==3.1.6 --with matplotlib==3.10.7 \
  python -m pytest scripts/tests -q -p no:cacheprovider
```

## Regra que não pode ser quebrada

Tudo que define o experimento (critérios de referência, enunciados, alocação de
critério por camada, semente do sorteio da subamostra) é fixado **antes** da
primeira execução e registrado em commit. Mudança posterior vira um registro
novo, com a justificativa, e nunca uma reescrita silenciosa do protocolo.

## Divisão do trabalho

Seis pessoas, uma por etapa do pipeline. As atribuições estão nas _issues_, com
o rótulo `pessoa-1` a `pessoa-6` e o marco (_milestone_) da fase.

| Papel    | Responsabilidade principal                                                                               |
| -------- | -------------------------------------------------------------------------------------------------------- |
| Pessoa 1 | Repositório A: seleção e critérios de referência. Avaliadora 1                                           |
| Pessoa 2 | Repositório B: seleção e critérios de referência. Avaliadora 2                                           |
| Pessoa 3 | Tarefas: derivação, enunciados, revisões iniciais. Desempate na avaliação                                |
| Pessoa 4 | `AGENTS.md` experimental, execução das 120 sessões do Claude Code, sorteio da subamostra e material cego |
| Pessoa 5 | Verificação automática: Ruff sobre o diff e suíte de testes                                              |
| Pessoa 6 | Análise estatística, tabelas e figuras                                                                   |

A Pessoa 4 escreve o `AGENTS.md` e, por isso, não pode avaliar (exigência da
Seção de julgamento humano do artigo).

## Licença

O código, os dados e os documentos deste repositório estão sob a licença MIT, descrita no arquivo `LICENSE`. Os trechos dos projetos fsspec e novelWriter que aparecem nos dados mantêm as licenças dos projetos de origem.
