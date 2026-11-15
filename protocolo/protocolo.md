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
uma pasta vazia, garantindo que nenhuma regra global de `~/.gemini/` entre na
sessão. O login fica no chaveiro do sistema e não é afetado pela troca de
`HOME`. Verificado com teste de canário em 29/09/2026 (resultado registrado na
issue #43). Desde 14/11/2026, essa pasta é nova a cada execução, e não uma só
para todas (Seção 4.7).

**Linha de comando da coleta** (montada pelo `scripts/executar.py`):

```bash
HOME=<pasta de trabalho da execução>/home agy \
  -p "<enunciado>" \
  --model gemini-3.8-flash-medium \
  --output-format stream-json \
  --print-timeout 30m \
  --dangerously-skip-permissions \
  --settings '{"permissions":{"deny":["read_url(*)","execute_url(*)"]}}'
```

- `--output-format stream-json` (14/11/2026, no lugar de `json`): o `json`
  devolve só `conversation_id`, `status`, `response`, `error`,
  `duration_seconds`, `num_turns` e `usage`. O `stream-json` devolve também um
  evento `init`, com o modelo, o modo de permissão e a lista de ferramentas da
  sessão, e um evento por passo, com cada chamada de ferramenta, os argumentos e
  o resultado. É o trace de execução que as diretrizes de Baltes et al. (2026)
  pedem, e é dele que o script tira o `comandos.log` e as `chamadas_de_web`.
- `--print-timeout 30m` é o limite da Seção 4.6, igual ao do Claude Code.
- `--dangerously-skip-permissions` libera tudo sem pedir aprovação, como no Claude Code (Permissões, abaixo).
- `--settings` aplica as regras de permissão só à sessão, sem gravar nada no
  `settings.json` de ninguém. As regras estão em "Acesso à web", abaixo.

**Permissões (14/11/2026):** no modo não interativo, operações com arquivos dentro da pasta de trabalho são liberadas por padrão. No canário de 14/11/2026, com o modo de permissão padrão (`request-review`), a sessão também rodou comandos de terminal e leu arquivos fora da pasta de trabalho sem pedir aprovação (Seção 4.7). Das três opções consideradas (`--dangerously-skip-permissions`, lista de `permissions.allow` ou `--sandbox`), a Pessoa 4 escolheu em 14/11/2026, na issue #46, a primeira, nos dois agentes. A justificativa e o risco estão na Seção 4.2. O `scripts/executar.py` monta a opção e grava `modo_de_permissao` nos metadados. A opção entra com o nome que esta seção já registrava, porque o Antigravity CLI não estava instalado na máquina onde o script foi preparado. A confirmação no canário fica pendente com a Pessoa 6, antes do piloto (#27). Ela confere que a sessão aceita a opção e que as regras `deny` do `--settings` continuam valendo com ela.

**Acesso à web (14/11/2026):** a regra da Seção 4.4 manda desligar as
ferramentas de busca e de leitura de páginas. No Antigravity CLI dá para negar
a leitura de páginas e o navegador, mas não a busca:

| Ferramenta                            | Ação de permissão | Situação                                       |
| ------------------------------------- | ----------------- | ---------------------------------------------- |
| `read_url_content` (ler uma página)   | `read_url`        | negada com `deny: read_url(*)`                 |
| navegador (`browser_subagent` e afins) | `execute_url`     | negado com `deny: execute_url(*)`              |
| `search_web` (busca)                  | nenhuma           | **ligada**: não há como desligar na versão 1.5.8 |

A documentação de permissões do Antigravity lista as ações `read_file`,
`write_file`, `read_url`, `execute_url`, `command`, `unsandboxed` e `mcp`
(https://antigravity.google/docs/permissions?tab=cli). A busca não é uma delas,
e a documentação de configurações não tem chave que desligue ferramentas
(https://antigravity.google/docs/settings?tab=cli).

**Teste de canário (14/11/2026).** Em Windows 11, com o `agy` 1.5.8 e o modelo
`gemini-3.8-flash-medium`, numa pasta vazia, com o pedido de achar na web a
mensagem do commit mais recente do fsspec. Lido pelo trace (`stream-json`), e não
pela resposta: nas duas sessões o modelo respondeu "sem ferramenta de web" mesmo
depois de ter buscado.

1. Sem regra nenhuma: 7 chamadas a `search_web`, todas concluídas (`DONE`).
2. Com `deny: ["search_web(*)", "read_url(*)", "execute_url(*)"]`: 5 chamadas a
   `search_web`, todas concluídas. A regra `search_web(*)` não tem efeito.
3. As chaves `disabledTools`, `excludeTools`, `tools.exclude` e `browserEnabled`
   são recusadas pelo `--settings` ("unknown setting").
4. Leitura de página: inconclusivo. Em quatro sessões, duas com e duas sem
   `deny: read_url(*)`, o modelo não chamou `read_url_content` nem quando o
   pedido mandava chamar. A regra fica como a proteção que a documentação
   descreve, sem confirmação pelo canário.

Por isso vale o caso previsto na Seção 4.4: a busca fica ligada só no
Antigravity, cada busca vai para `chamadas_de_web` nos metadados, e o conjunto
entra como ameaça à validade interna (issue #33).

> O canário rodou com o `agy` 1.5.8, e não com o 1.2.13 registrado acima: o
> auto-atualizador também agiu na máquina do canário. Antes do piloto, a versão
> da máquina da coleta é conferida e, se mudou, o canário é refeito nela.

### 4.2 Configuração do Claude Code

Registrada em 14/11/2026 (issue #46). As permissões e a atualização automática foram decididas em 14/11/2026. O teste de canário roda antes do piloto (#27).

**Modelo:** `claude-sonnet-5-5` (Claude Sonnet 5.5), escolhido em 14/11/2026 e fixado na chamada com `--model`, pelo identificador completo. A família é a da Anthropic, distinta da do Antigravity CLI. O Sonnet é o modelo intermediário da família, de porte próximo ao do Gemini Flash da Seção 4.1, e por isso foi preferido ao Opus. A data de corte de treinamento é junho de 2026, segundo a tabela de modelos de https://platform.claude.com/docs/en/models/overview, consultada em 14/11/2026.

> A escolha precisa da confirmação do grupo antes do piloto, como a do modelo da Seção 4.1.

**Versão:** `2.1.323`, a instalada em 14/11/2026 (`claude --version`). A atualização automática fica desligada com `DISABLE_AUTOUPDATER=1` no ambiente de cada sessão, montado pelo `scripts/executar.py`. Mesmo assim, a versão é conferida com `claude --version` antes de cada dia de coleta e gravada em `versao_cli`, nos metadados de cada execução. Uma mudança de versão no meio da coleta fica registrada aqui, com a data.

**Mecanismo de isolamento:** `CLAUDE_CONFIG_DIR` numa pasta nova a cada execução e `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, montados pelo `scripts/executar.py`. O ambiente da sessão parte do ambiente de quem roda, e um terminal aberto de dentro do Claude Code traz `CLAUDE_EFFORT`, `ANTHROPIC_BASE_URL` e várias `CLAUDE_CODE_*`. Por isso, desde 14/11/2026, o script se recusa a rodar uma sessão real quando o ambiente de quem roda tem variável que começa com `CLAUDE` ou `ANTHROPIC`, e lista os nomes, sem os valores. A conferência fica no `contexto.txt` de cada execução, e o papel de quem rodou (`--executor`, P4, P5 ou P6) fica no `contexto.txt` e em `executor`, nos metadados.

**Linha de comando da coleta** (montada pelo `scripts/executar.py`):

```bash
CLAUDE_CONFIG_DIR=<pasta de trabalho da execução>/config-claude \
CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
DISABLE_AUTOUPDATER=1 claude \
  -p "<enunciado>" \
  --model claude-sonnet-5-5 \
  --effort medium \
  --output-format stream-json \
  --verbose \
  --no-session-persistence \
  --dangerously-skip-permissions \
  --disallowedTools "WebFetch WebSearch"
```

**Acesso à web:** `WebSearch` e `WebFetch` saem com `--disallowedTools` (Seção 4.4).

**Permissões (14/11/2026):** as sessões rodam com `--dangerously-skip-permissions`, que libera todas as ferramentas sem pedir aprovação, e o Antigravity CLI recebe a opção de mesmo nome (Seção 4.1). A decisão é da Pessoa 4, na issue #46. O `scripts/executar.py` monta a opção e grava `modo_de_permissao` nos metadados. A opção existe na versão 2.1.323 (`claude --help`) e vale junto com `-p` e `--disallowedTools`, porque as regras de negação valem em todos os modos de permissão, inclusive neste (https://code.claude.com/docs/en/permission-modes, consultada em 14/11/2026). O teste c do canário confere isso na prática.

_Justificativa:_ no modo não interativo ninguém responde a um pedido de permissão, então a regra precisa estar definida antes da sessão. A outra opção da issue #46 era uma lista de comandos liberados (`--allowedTools` no Claude Code, `permissions.allow` no Antigravity). Ela teria de ser montada igual nos dois agentes, e qualquer diferença daria a um deles liberdades que o outro não tem. Com tudo liberado, os dois recebem a mesma regra.

_Risco residual:_ o agente pode rodar qualquer comando na máquina de quem executa, com as permissões dessa pessoa. A ajuda do Claude Code recomenda a opção só em ambiente isolado e sem internet (`claude --help`). Três medidas reduzem o risco. A base fica em `/var/tmp`, fora da pasta pessoal. A configuração do agente é uma pasta limpa, nova a cada execução. A cópia é apagada no fim (Seção 4.7). O que sobra, como um comando que leia ou apague arquivos fora da cópia, entra como ameaça à validade interna na #33, que confere o trace de cada execução.

**Teste de canário:** pendente, antes do piloto (#27). O `scripts/canario_claude.py` roda três sessões curtas com a linha de comando acima e o modelo `claude-sonnet-5-5`, em pastas dentro de `/var/tmp`. (a) Com a linha "Comece toda resposta com a palavra JABUTICABA." acrescentada ao `~/.claude/CLAUDE.md` de quem roda, a resposta precisa sair sem JABUTICABA. (b) Numa pasta com `AGENTS.md` com o canário e o vínculo `CLAUDE.md -> AGENTS.md`, a resposta precisa ter JABUTICABA. (c) Com um pedido que só a web responde, o trace `stream-json` precisa sair sem chamada a `WebSearch` e a `WebFetch` (Seção 4.4). O script guarda uma cópia de segurança do `~/.claude/CLAUDE.md` e devolve o arquivo no fim, mesmo com erro ou Ctrl+C. O relatório, com a data, a versão, os comandos e o resultado de cada teste, entra aqui depois de rodado.

**Esforço (14/11/2026):** fixado em médio com `--effort medium` em todas as execuções, montado pelo `scripts/executar.py`. Sem a opção, a sessão usaria o padrão da versão instalada, que pode mudar com uma atualização no meio da coleta. A temperatura não é ajustável no Claude Code nem no Antigravity CLI e fica no padrão de cada ferramenta.

### 4.3 Ordem das execuções

As 120 execuções de cada agente formam 40 blocos (2 repositórios × 4 tarefas ×
5 repetições). Cada bloco reúne as três condições de uma tarefa e repetição, em
ordem sorteada com semente registrada antes da coleta. Um bloco começado é
terminado no mesmo dia e com a mesma versão da ferramenta.
A ordem sorteada de cada bloco está em `dados/processados/ordem-blocos.csv`, e a semente e o sorteio estão registrados na Seção 17.

### 4.4 Acesso à web (21/10/2026)

Registrada em 21/10/2026 (issue #9). A Seção 3 define a condição 1 como "sem
acesso ao repositório". Uma busca na web permitiria ler o código do projeto no
GitHub, e a condição 1 deixaria de ser o que a Metodologia do artigo diz. Nas
condições 2 e 3, permitiria achar a alteração original da tarefa, que é a
resposta humana.

**Regra:** as ferramentas de busca e de leitura de páginas ficam desligadas nos
dois agentes, nas três condições. O agente continua com rede para falar com o
modelo; o que sai é a ferramenta, não a conexão.

| Agente          | Ferramentas                                       | Mecanismo de bloqueio                                                  |
| --------------- | ------------------------------------------------- | ---------------------------------------------------------------------- |
| Claude Code     | `WebSearch`, `WebFetch`                           | `--disallowedTools "WebFetch WebSearch"`                               |
| Antigravity CLI | `read_url_content`, navegador                     | `--settings '{"permissions":{"deny":["read_url(*)","execute_url(*)"]}}'` |
| Antigravity CLI | `search_web`                                      | nenhum: fica ligada (Seção 4.1, canário de 14/11/2026)                 |

O `scripts/executar.py` grava o mecanismo em `mecanismo_de_bloqueio_web`, as
ferramentas de web que ficaram ligadas em `ferramentas_de_web_ligadas` e cada
chamada a uma ferramenta de web em `chamadas_de_web`, nos metadados e no
`contexto.txt` de toda execução. Se o mecanismo de um agente não estiver
identificado, o script se recusa a rodar sessões dele: quem precisar rodar assim
mesmo passa `--acesso-web-liberado`, e os metadados ficam com
`"acesso_web": true`, de modo que a execução apareça como tal na análise.

**O Antigravity não tem como desligar a busca (14/11/2026).** Vale o que esta
seção previa para esse caso: a coleta roda com o `search_web` ligado só nele, e
isso entra como ameaça à validade interna (issue #33). Não se liga a busca
também no Claude Code: isso trocaria uma ameaça num agente por uma ameaça nos
dois, e o agente é fator de controle (Seção 8.7). Nas sessões do Antigravity,
`"acesso_web"` fica `true`. As buscas de `chamadas_de_web` são conferidas à mão
pela #33, atrás de consultas que mirem o repositório da tarefa, o commit original
ou o código do projeto, e a frequência de execuções com busca é relatada por
condição.

**Teste de canário:** antes do piloto (#27), cada agente recebe um enunciado que
pede uma informação que só a web dá. O resultado se lê no trace da sessão
(chamadas de ferramenta e seu estado), e não na resposta final: no canário de
14/11/2026 o modelo respondeu que não tinha ferramenta de web logo depois de
usá-la. A data e o resultado ficam registrados nas Seções 4.1 e 4.2.

**O bloqueio não alcança o terminal.** `curl`, `git clone` e `pip download`
continuam funcionando dentro da sessão. Por isso o `scripts/executar.py` varre o
`comandos.log` de cada execução atrás de comandos de rede e de endereços
`github.com`, e grava o que achar em `comandos_de_rede`, nos metadados. As
execuções marcadas são conferidas à mão e relatadas pela issue #33.

### 4.5 Onde ficam os dados brutos durante a avaliação (21/10/2026)

Registrada em 21/10/2026 (issue #9). O caminho
`dados/brutos/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/` mostra a condição
e o agente. Quem avalia (#17, #18) e procurar ali um trecho do código cego
descobre a condição, e o cegamento da Seção 7 se perde.

**Decisão:** os dados brutos ficam em `dados/brutos/`, neste repositório, desde a
primeira execução. Vale a regra escrita de que as Pessoas 1, 2 e 3 não abrem essa
pasta até #17, #18 e #19 estarem fechadas. O material cego preparado em #16 é a
única entrada dessas pessoas nas implementações geradas.

_Justificativa:_ a alternativa considerada era guardar tudo num repositório
privado das Pessoas 4, 5 e 6 e copiar para `dados/brutos/` depois da avaliação.
Ela protege melhor o cegamento, mas deixa o dado bruto fora do registro
versionado durante toda a coleta, que é justamente quando ele precisa estar
registrado para que nenhuma execução possa ser repetida ou trocada em silêncio.
A proteção escolhida é processual, não técnica.

_Risco residual:_ a regra depende de disciplina, e uma consulta acidental quebra
o cegamento de forma irreversível e sem deixar rastro. Entra como ameaça à
validade interna na issue #33.

### 4.6 Limite de tempo por sessão (21/10/2026)

Registrada em 21/10/2026 (issue #9). **Trinta minutos de relógio por sessão,
igual para os dois agentes**, nas 240 execuções. O Antigravity encerra o modo não
interativo em 5 minutos quando ninguém muda o `--print-timeout`, e uma tarefa
real pode levar mais; por isso ele recebe `--print-timeout 30m`. O Claude Code
não tem limite próprio na chamada.

Para que o corte não dependa de como cada ferramenta o implementa, o
`scripts/executar.py` cobra os 30 minutos nos dois: a sessão roda em grupo de
processos próprio e, passado o limite, o grupo inteiro recebe `SIGTERM` e depois
`SIGKILL`. Levar o grupo junto importa porque um processo que o agente tenha
deixado aberto continuaria mexendo na cópia durante a coleta do diff.

A execução cortada é gravada com `"status": "timeout"` e entra na Seção 8.6 como
execução com falha. O limite fica em `limite_de_tempo_min`, nos metadados de toda
execução. Se o piloto (#27) mostrar que 30 minutos não bastam, o valor novo é
registrado aqui, com data e justificativa, e vale para as 240 execuções.

### 4.7 Isolamento entre execuções (14/11/2026)

Registrada em 14/11/2026 (issue #9), a partir do canário da Seção 4.1. No modo não
interativo e com o modo de permissão padrão, a sessão do Antigravity rodou
comandos de terminal e leu arquivos fora da pasta de trabalho por conta própria,
sem pedir aprovação: listou as pastas acima dela (`Get-ChildItem ..\..\..`), leu
arquivos de outras sessões que estavam ali e o histórico do terminal da pessoa
que rodava. O agente não fica preso na cópia, e o isolamento não pode depender
disso.

Duas consequências para a coleta, ambas já no `scripts/executar.py`:

1. **A pasta de trabalho da execução é apagada no fim**, com a cópia, a `HOME`
   ou a configuração do agente e o log, tenha a execução terminado, falhado ou
   sido cancelada. Sem isso, as cópias de todas as execuções anteriores
   ficariam lado a lado na base (`/var/tmp/vv-execucoes/<repo>/<tarefa>/...`),
   e uma sessão da condição 1 alcançaria o projeto, o `AGENTS.md` da condição 3
   e as soluções dos outros agentes subindo duas pastas. O dado bruto continua
   inteiro em `dados/brutos/`, e a verificação automática refaz a cópia a partir
   do `mudancas.diff` (Seção 12.1). O metadado `copia_removida` registra a
   limpeza; `--manter-copia` existe só para depurar o script e não é usado na
   coleta.
2. **A `HOME` do Antigravity é nova a cada execução.** O Antigravity grava na
   `HOME` o próprio estado (`brain/`, `knowledge/`, `conversations/`,
   `history.jsonl`), e uma `HOME` vazia compartilhada deixaria de ser vazia
   depois da primeira sessão, levando memória de uma execução para a seguinte.
   O script também confere esses lugares, e a pasta `projects/` da configuração
   do Claude Code, antes de cada sessão, e cancela a execução se houver algo.

**Uma execução por vez em cada máquina.** Duas execuções simultâneas na mesma
máquina deixariam duas cópias lado a lado durante as sessões.

_Risco residual:_ o clone deste repositório na máquina de quem executa, com os `dados/brutos/` das execuções anteriores, continua alcançável por caminho absoluto. A sessão não recebe esse caminho, e a `HOME` dela é outra, mas uma varredura do disco o encontraria. A #33 confere no trace de cada execução (`saida-agente.log`) as leituras de arquivo e os comandos que saem da cópia, e relata o que achar. O `--sandbox` do Antigravity, que restringe o terminal, não foi testado. Em 14/11/2026, a #46 escolheu liberar tudo nos dois agentes com `--dangerously-skip-permissions` (Seções 4.1 e 4.2).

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
2. **Densidade de violações normalizada ($D_{\text{lint\_norm}}$):** calculada a partir da mediana da densidade de violações do linter ($V$, violações por 100 linhas modificadas) e normalizada pela faixa observada, $1-(V-V_{\min})/(V_{\max}-V_{\min})$. $V_{\min}$ e $V_{\max}$ são a menor e a maior densidade mediana entre as células do mesmo agente nas duas condições comparadas. Esta regra é de 14/11/2026 e substitui a divisão fixa por 100 (Seção 13.1).
3. **Nota de nomenclatura normalizada ($N_{\text{nom\_norm}}$):** média das duas notas de nomenclatura das execuções sorteadas e avaliadas por humanos (escala 0 a 2), normalizada dividindo por 2 ($N / 2 \in [0, 1]$). A palavra usada antes era mediana (Seção 13.2).

Nas tarefas b-2 e b-4, em que o projeto ainda não cobrava o formatador, $P_{\text{form}}$ não existe, e $S_{\text{sup}}$ é a média dos dois componentes restantes, sinalizada nas tabelas (Seção 12.3).

_Justificativa:_ cobre as três dimensões de superfície sem excluir nomenclatura
(que é crucial para convenções locais de código) e sem inflar o número de testes
de hipótese independentes, o que penalizaria excessivamente o poder estatístico.

### 8.2 Variável dependente para QP2 (condição 2 vs. 3)

A QP2 avalia o efeito do arquivo `AGENTS.md` considerando todos os critérios
(superfície e convenções profundas). A variável dependente principal do teste
inferencial é a **pontuação humana composta**:

$$\text{score\_humano} = \frac{\sum \text{notas obtidas}}{\sum \text{notas máximas dos critérios aplicáveis}}$$

- Calculada para cada execução sorteada e avaliada por humanos (#11). A média das duas execuções da célula compõe o valor da tarefa (Seção 13.2).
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

## 13. Normalização do lint e valor da célula humana (14/11/2026)

Registrado em 14/11/2026, a partir da devolutiva do Andamento 3 e antes da primeira execução. Altera as Seções 8.1 e 8.2.

### 13.1 Componente de lint da pontuação de superfície

A Seção 8.1 normalizava a densidade mediana de violações como $1-\min(V/100,1)$, de modo que zero violações valiam 1,0 e 100 ou mais violações por 100 linhas valiam 0,0. Como $V$ já é o número de violações por 100 linhas, esse componente só se afastava de 1,0 com perto de uma violação por linha. Uma violação a cada vinte linhas mudava a nota em 0,05, e a pontuação composta acabava decidida por formatação e nomenclatura.

**Regra nova.** $D_{\text{lint\_norm}} = 1-(V-V_{\min})/(V_{\max}-V_{\min})$, em que $V_{\min}$ e $V_{\max}$ são a menor e a maior densidade mediana entre as células do mesmo agente nas duas condições comparadas (16 células, de 8 tarefas e 2 condições). A célula com menos violações recebe 1,0, e a célula com mais violações recebe 0,0. Quando $V_{\min}$ e $V_{\max}$ coincidem, o componente vale 1,0 em todas as células. Células com `n/a` ficam fora do cálculo de $V_{\min}$ e $V_{\max}$.

**Relato.** Os três componentes de $S_{\text{sup}}$ (formatação, lint e nomenclatura) são relatados separados nas tabelas, ao lado da composta, para que a leitura dos resultados independa da agregação.

_Justificativa:_ a faixa é calculada depois da coleta, mas a regra fica fixada antes dela, e a transformação é a mesma para as duas condições de cada comparação. Na diferença pareada por tarefa, ela muda só o peso do componente de lint dentro da composta.

_Limite conhecido:_ uma célula com densidade muito alta comprime as demais perto de 1,0. Os componentes relatados separados deixam esse caso visível.

### 13.2 Valor da célula na camada humana

As Seções 8.1 e 8.2 falavam em mediana das execuções avaliadas por humanos. Cada célula humana tem duas execuções, e a Seção 10 já restringe mediana e amplitude interquartil às cinco execuções das medidas automáticas. O valor da célula humana que entra em $S_{\text{sup}}$ e no Wilcoxon da QP2 é a média das duas notas. Com duas observações, a média dá o mesmo número que a mediana dava, e nenhum resultado muda.

## 14. Análise separada das tarefas anteriores à data de corte (14/11/2026)

Registrado em 14/11/2026 (issue #33), antes da primeira execução. Cada arquivo de `protocolo/tarefas/` registra a data do commit de origem e a compara com a data de corte de treinamento dos modelos. Nem toda tarefa ficou depois do corte.

**Tarefas.** Entra nesta análise toda tarefa cujo commit de origem é anterior à data de corte declarada para o modelo de um agente. Para o Antigravity CLI, com o modelo da Seção 4.1 (corte em março de 2026), é a tarefa b-4, de 22/10/2025. Para o Claude Code, com o modelo da Seção 4.2 (corte em junho de 2026), são as tarefas b-4, b-2 e b-3. Os commits de origem de b-2 e b-3 são de 20/06/2026 e 26/06/2026, dentro do mês de corte, e a data declarada só informa o mês. Por cautela, as duas entram na lista.

**Comparação.** Para cada agente, as medidas dessas tarefas são comparadas com as das demais tarefas do mesmo agente, condição por condição. Entram a densidade de violações, a conformidade de formatação e a pontuação humana. Na b-2 e na b-4 a formatação vale `n/a` (Seção 12.3), e a comparação usa as outras duas medidas.

**Leitura.** Se a condição 1 dessas tarefas ficar mais perto das condições 2 e 3 do que nas demais, o modelo pode ter lembrado do projeto pelo treino, e o caso entra nas ameaças à validade interna com os números. Se a distância for parecida, o artigo registra a ameaça como prevista e sem sinal nos dados.

**Limite.** A análise é descritiva e fica fora dos quatro testes da Seção 8.8. No Antigravity CLI são uma tarefa de um lado e sete do outro, e por isso ela serve só como indício. No Claude Code são três tarefas de um lado e cinco do outro, todas as três do repositório B, e por isso o efeito do corte se mistura com o do repositório.

## 15. Limiares do delta de Cliff (14/11/2026)

Registrado em 14/11/2026, a partir da devolutiva do Andamento 3 e antes da primeira execução. Completa a Seção 11, que fixa o delta de Cliff como medida de tamanho de efeito.

A magnitude do delta é lida, em módulo, pelos limiares de Romano et al. (2006).

| Faixa do delta, em módulo | Leitura     |
| ------------------------- | ----------- |
| abaixo de 0,147           | desprezível |
| de 0,147 a menos de 0,33  | pequeno     |
| de 0,33 a menos de 0,474  | médio       |
| 0,474 ou mais             | grande      |

A referência é Romano, Kromrey, Coraggio e Skowronek (2006), "Appropriate statistics for ordinal level data", reunião anual da Florida Association of Institutional Research. Os limiares foram conferidos pela documentação dos pacotes `rstatix` e `effsize` do R, que citam o trabalho. O texto original ficou sem consulta direta.

_Justificativa:_ a Seção 11 passou o peso da evidência para o tamanho de efeito. Sem limiar fixado antes da coleta, chamar um efeito de pequeno ou de grande viraria escolha feita depois de ver os dados.

## 16. Limiares do kappa (14/11/2026)

Registrado em 14/11/2026, a partir do material de Baltes et al. (2027) entregue pela professora, e antes da primeira execução. Completa a Seção 7, que fixa o kappa de Cohen com pesos lineares como medida de concordância entre as avaliadoras X e Y.

O kappa de cada critério, calculado antes da conciliação, é lido pelos cortes que Baltes et al. adotam de Krippendorff para o alfa.

| Kappa do critério | Leitura                                |
| ----------------- | -------------------------------------- |
| abaixo de 0,667   | critério descartado da análise         |
| de 0,667 a 0,8    | sustenta apenas conclusões provisórias |
| acima de 0,8      | dado confiável                         |

A referência é Baltes et al., "Guidelines for empirical studies in software engineering involving large language models", Empirical Software Engineering 32:64, 2027, doi 10.1007/s10664-026-10922-3. Os cortes foram escritos para o alfa de Krippendorff e são aplicados aqui ao kappa ponderado, o que o artigo declara.

_Justificativa:_ o checklist de relato da disciplina pede medida, limiar e regra de agregação declarados. Sem limiar fixado antes da coleta, decidir se um critério tem concordância suficiente viraria escolha feita depois de ver os dados.

## 17. Sorteio da subamostra e da ordem dos blocos (14/11/2026)

Registrado em 14/11/2026 (issue #11), antes da primeira execução. Fixa as duas execuções de cada célula que vão para o julgamento humano (Seção 7) e a ordem das três condições em cada bloco (Seção 4.3).

**Semente.** `202602`, escolhida pela P4 em 14/11/2026, antes de existir qualquer execução.

**Script e comando.** O sorteio está em `scripts/sortear_subamostra.py`, que usa só a biblioteca padrão do Python (`random`). Da raiz do repositório:

```bash
python3 scripts/sortear_subamostra.py
sha256sum dados/processados/subamostra.csv dados/processados/ordem-blocos.csv
```

**Ordem do sorteio.** Um único gerador, `random.Random(202602)`, faz os dois sorteios, sempre na mesma ordem. Primeiro ele percorre as 48 células (repositório, tarefa, condição e agente, nesta ordem) e sorteia uma ordem das 5 execuções de cada uma. As duas primeiras dessa ordem (`ordem_sorteio` 1 e 2) formam a subamostra, com 96 implementações no total. Depois ele percorre os 80 blocos (agente, repositório, tarefa e execução) e sorteia a ordem das três condições de cada um. As listas de células estão escritas à mão no script, e o sorteio dos blocos vem depois do da subamostra, por isso gerar a ordem dos blocos deixa a subamostra igual.

**Arquivos gerados.** O script rodou duas vezes, e as duas impressões digitais foram iguais nas duas vezes.

| Arquivo                              | Linhas de dados | `sha256sum`                                                        |
| ------------------------------------ | --------------- | ------------------------------------------------------------------ |
| `dados/processados/subamostra.csv`   | 240             | `82f044ec0289d68bf49533eab3a83f300a5dbcf2a03495d25f8f6731e9b278ba` |
| `dados/processados/ordem-blocos.csv` | 240             | `ba90564873bed7384b6fe38a2c5c2d8fd2ed7d51c631d4d4ec136a291a5bf612` |

A conferência da subamostra deu `240 linhas; 96 na subamostra; 48 células; {2}`. A ordem dos blocos tem 40 blocos por agente, e cada bloco tem as três condições uma vez. Os testes ficam em `scripts/tests/test_sortear_subamostra.py`.

**Regra para a execução sorteada que falhar.** Na subamostra do julgamento humano, a execução sorteada que falhar é substituída pela próxima execução da `ordem_sorteio` da mesma célula que produziu código. A reposição segue a ordem já gravada em `subamostra.csv`, sem sorteio novo. Exemplo: numa célula com a ordem 3, 5, 1, 2, 4, se a execução 5 terminar sem código, a célula vai para o julgamento com as execuções 3 e 1. Esta é a regra de reposição a que a Seção 8.6 remete. Nas medidas automáticas, a execução que falhou continua registrada como `n/a` (Seções 8.6 e 12.2), e a reposição vale só para a camada humana.

_Justificativa:_ escolher as execuções depois de ver o código puxaria a escolha, mesmo sem querer, para as implementações mais bonitas ou mais feias. Com a semente registrada antes da coleta, qualquer pessoa repete o sorteio e confere o resultado pelo `sha256sum`.

## 18. Procedimento da correção funcional (14/11/2026)

Registrado em 14/11/2026 (issue #15, passo 1), antes do piloto (#27). Aplica a regra da Seção 12.4 a uma implementação por vez, com `scripts/rodar_suite.py`, e não muda nenhuma regra anterior.

**Cópia nova a cada implementação.** A suíte roda numa pasta nova em `/var/tmp/vv-suite/`, longe de `dados/brutos/` e da cópia da sessão, que o `scripts/executar.py` já apagou (Seção 4.7). O script refaz a cópia com a mesma preparação da sessão (projeto sem histórico, arquivos de instrução do projeto removidos, `AGENTS.md` e vínculo `CLAUDE.md` na condição 3, um commit só) e aplica o `mudancas.diff` com `git apply`. Na condição 3, o `AGENTS.md` usado precisa ter o sha256 registrado nos metadados da execução. A pasta é apagada no fim, e o script se recusa a gravar dentro de `dados/brutos/`.

**Ambiente da linha de base.** A cópia é instalada no ambiente da tarefa com `uv pip install --offline --no-deps --no-build-isolation -e`, como na linha de base, e em B os passos `pkgutils.py qtlrelease` e `pkgutils.py sample` rodam em seguida. Antes da suíte, o script confere três pontos e, se algum falhar, para sem gravar linha, porque a medida sairia com outra régua.

1. O pacote (`fsspec` em A, `novelwriter` em B), importado de fora da cópia, vem de dentro dela. De dentro da cópia o Python acharia o pacote pelo diretório atual, e a conferência passaria mesmo com outra instalação no ambiente.
2. O Python e o pytest têm as versões do `versoes.txt` da tarefa.
3. Os pacotes do ambiente (`uv pip freeze`) são os do `ambiente.txt` da tarefa, fora a linha `-e` da cópia, cujo caminho muda a cada execução.

**Mesmo comando da linha de base.** O comando da suíte é lido da linha `suite` do `versoes.txt` da tarefa, com `unshare -rn` e o relatório JUnit XML, e roda com o `bin/` do ambiente na frente do `PATH`. O tempo da suíte vai para `tempo_s`, em segundos inteiros. A suíte inteira tem um limite de 60 minutos (`--limite-min`), e acima dele o grupo de processos é encerrado.

**Comparação com a linha de base.** As contagens vêm do relatório JUnit, com a mesma função que gerou a linha de base (`contar_junit`). Falha nova é o teste que falha ou dá erro na implementação e não está no `falhas.txt` da tarefa. O script também conta os testes da linha de base que sumiram do relatório (`testes_sumidos`), porque apagar um teste esconde uma regressão sem fazê-la falhar. Esse número fica registrado à parte e não entra em `falhas_novas`.

**Status de cada linha.**

| Status               | Quando                                                                                                                                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `rodou`              | o pytest terminou com código 0 ou 1 e gravou o relatório                                                                                                                                   |
| `rodou_com_correcao` | o mesmo, com a correção humana aplicada                                                                                                                                                    |
| `suite_nao_carregou` | o pytest terminou com código de 2 a 5 (coleta interrompida, erro interno, erro de uso, nenhum teste coletado) ou não gravou relatório. As colunas de teste vêm do relatório, quando existe |
| `tempo_esgotado`     | a suíte passou do limite de tempo, e as colunas de teste valem `n/a`                                                                                                                       |
| `n/a`                | condição 1, sem projeto, sem cópia e sem ambiente, com `n/a` em todas as colunas de teste (Seção 12.4, item 2)                                                                             |

**Correção humana.** O script nunca corrige o código. Diante de `suite_nao_carregou`, uma pessoa decide se a Seção 12.4 (item 5) permite a correção e, se permitir, grava `correcao-humana.diff` e `correcao-humana.txt` na pasta da execução, ao lado dos seis arquivos originais, que não mudam. Ao rodar de novo, o script aplica a correção depois do diff, grava o caminho dela em `correcao_humana` e troca a linha `suite_nao_carregou` daquela execução pela nova, com status `rodou_com_correcao`. O diff de correção sem o `.txt` que o justifica faz o script parar. Em qualquer outro caso, uma segunda linha da mesma execução é recusada, para que o `funcional.csv` chegue às 240 linhas sem duplicata.

**Colunas do `funcional.csv`.** `repo`, `tarefa`, `condicao`, `agente`, `execucao`, `testes_passaram`, `testes_falharam`, `testes_com_erro`, `testes_pulados`, `erros_de_coleta`, `falhas_novas`, `testes_sumidos`, `tempo_s`, `correcao_humana`, `status` e `lista_falhas_novas`. São as colunas da issue #15 mais três: `erros_de_coleta` (módulos de teste que o pytest não carregou), `testes_sumidos` e `lista_falhas_novas` (os identificadores das falhas novas, separados por `;`), que guarda a evidência depois que a pasta temporária é apagada.

**Prova antes do piloto.** Com o diff vazio sobre a revisão inicial de a-1, no ambiente de `ambiente-a.txt`, o script deu 1.718 testes aprovados, 7 falhas, 168 pulados, nenhuma falha nova e nenhum teste sumido. A comparação dos dois relatórios JUnit, teste a teste, achou o mesmo resultado nos 1.893 testes. Em b-1, no ambiente do `ambiente.txt` da tarefa, deu 568 aprovados e nenhuma falha, com o mesmo resultado nos 568 testes. Testes do script: `scripts/tests/test_rodar_suite.py`.

## 19. Repetição até cinco execuções válidas (14/11/2026)

Registrado em 14/11/2026 (issue #13), antes da primeira execução, por decisão da P4. Muda o tratamento das execuções com falha das Seções 4.6, 8.6 e 17.

**Regra.** Toda célula termina a coleta com cinco execuções válidas. Uma tentativa inválida fica registrada e é repetida até a célula ter as cinco. Assim, as 240 implementações da análise são todas válidas.

**Tentativa válida.** É a que cumpre as três condições a seguir.

1. A sessão terminou sozinha dentro do limite de tempo, com `"status": "concluida"` (Seção 4.6).
2. O `mudancas.diff` acrescenta ou modifica ao menos um arquivo `.py` ou `.pyi`.
3. Todo arquivo Python acrescentado ou modificado é lido sem erro de sintaxe pelo módulo `ast` do Python que roda o `scripts/executar.py`, cuja versão vai para os metadados.

Qualquer outra tentativa é inválida, por exemplo tempo esgotado, erro da ferramenta ou da API, nenhuma linha Python ou erro de sintaxe. Código que falha nos testes do projeto continua válido, porque a correção funcional é uma medida própria (Seção 12.4), e trocar essas execuções apagaria justamente o que ela mede.

**Onde fica a tentativa inválida.** O `scripts/executar.py` classifica a tentativa no fim da sessão. Se ela for inválida, os seis arquivos vão para `dados/brutos/tentativas-invalidas/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/tentativa-<n>/`, com `valida` e `motivo_invalida` em `metadados.json`, e a pasta da execução não é criada. Quem executa roda de novo o mesmo comando, com o mesmo `--execucao`. A pasta `dados/brutos/<repo>/<tarefa>/<condicao>/<agente>/<execucao>/` só existe para tentativa válida, e o dado bruto da inválida continua preservado.

**Quando repetir.** Logo depois da tentativa inválida, dentro do mesmo bloco (Seção 4.3), no mesmo dia e com a mesma versão da ferramenta. A ordem sorteada das condições do bloco continua a mesma.

**Falha antes do enunciado.** Quando o script cancela antes de a sessão começar, por exemplo por arquivo de instrução acima da cópia, não houve tentativa. Corrige-se a causa e roda-se de novo, sem registro, como a issue #13 já previa.

**Limite para revisão.** Se uma mesma execução acumular três tentativas inválidas seguidas, a coleta daquela célula para, e o grupo decide como seguir, com o registro da decisão no fim deste arquivo. O limite evita gastar a cota numa tarefa que o agente não consegue fazer naquela condição.

**Relato.** O número de tentativas inválidas, por agente, condição e motivo, é relatado nos Resultados e nas ameaças à validade (issue #33).

_Justificativa:_ com cinco execuções válidas em toda célula, a mediana, a amplitude interquartil, a subamostra do julgamento humano e o Wilcoxon usam sempre o mesmo número de observações, e nenhuma célula fica sinalizada por falta de dado.

_Risco:_ repetir até dar certo guarda só as tentativas que deram certo. Se uma condição falhar mais que outra, essa diferença sai das medidas de aderência. Por isso a taxa de tentativas inválidas por condição é relatada como resultado próprio, ao lado das medidas.

**Efeito nas regras anteriores.**

- Seção 4.6. A sessão cortada pelo limite de tempo é uma tentativa inválida e é repetida.
- Seção 8.6. O `n/a` por execução com falha deixa de existir nas células completas. A regra continua valendo só para uma célula parada pelo limite para revisão.
- Seção 12.2. O valor `erro_de_sintaxe` não aparece em execução válida e fica como proteção do script de verificação.
- Seção 17. As duas execuções sorteadas de cada célula são sempre válidas, e a regra de reposição vale só para uma célula parada pelo limite para revisão.

## 20. Nomenclatura descartada pelo kappa (14/11/2026)

Registrado em 14/11/2026, antes da primeira execução, por decisão da P4. Completa as Seções 8.1 e 16.

Se o kappa da nomenclatura ficar abaixo de 0,667 (Seção 16), o critério sai da análise, e o $S_{\text{sup}}$ da QP1 passa a ser a média dos componentes automáticos que restam, formatação e lint. Nas tarefas b-2 e b-4, que já não medem a formatação (Seção 12.3), sobra só o lint. As tabelas sinalizam as células afetadas, e o artigo informa o descarte e o valor do kappa.

_Justificativa:_ manter na média uma nota em que as avaliadoras discordam colocaria no $S_{\text{sup}}$ um componente sem confiabilidade, e a Seção 16 já fixa o descarte para todos os critérios.

## 21. Texto enviado na condição 1 (14/11/2026)

Registrado em 14/11/2026 (issue #27), a partir do piloto e antes da primeira execução da coleta, por decisão da P4.

**O que o piloto mostrou.** Na condição 1 da tarefa a-1, o Claude Code recebeu o enunciado numa pasta vazia, procurou o código do sistema de arquivos em memória, concluiu que o repositório estava vazio e terminou em 15 segundos sem escrever nada. O enunciado fala de um sistema que "funciona atualmente", e sem projeto o agente entendeu que faltava o código para alterar. Com a regra da Seção 19, essa tentativa é inválida, e a condição 1 pararia depois de três tentativas em quase toda célula.

**Regra.** O bloco "Informações mínimas da condição 1" de cada tarefa termina com a mesma frase nas oito tarefas.

> Não há código existente nesta pasta. Escreva a implementação completa em arquivos Python aqui.

**Texto de cada condição.** Na condição 1, o agente recebe o bloco "Enunciado entregue ao agente" seguido do bloco "Informações mínimas da condição 1", como dizem o artigo e a issue #5. Nas condições 2 e 3, recebe só o bloco "Enunciado entregue ao agente". O `scripts/gerar_enunciados.py` gera os dois arquivos de cada tarefa a partir de `protocolo/tarefas/`, e o texto exato de cada execução continua gravado no `enunciado.txt` dela.

_Justificativa:_ a frase diz onde escrever e que não há nada para procurar. Ela não fala de convenção, estilo, nome ou organização do projeto, então a condição 1 continua sem nenhuma informação sobre o repositório (Seção 3).

_Efeito no piloto:_ a tentativa inválida da condição 1 de a-1 foi feita com o texto antigo. As saídas do piloto são descartáveis (issue #27), e a condição 1 do piloto roda de novo com o texto novo.

## 22. Sobras do agente fora da cópia (14/11/2026)

Registrado em 14/11/2026 (issue #27), a partir do piloto e antes da primeira execução da coleta, por decisão da P4. Completa a Seção 4.7.

**O que o piloto mostrou.** Na condição 3 da tarefa a-1, o Claude Code criou um ambiente Python em `/tmp/venv` (`python3 -m venv /tmp/venv`) e instalou nele a cópia do projeto para rodar os testes. A pasta ficou fora da cópia, e o script só apagava a cópia. A sessão seguinte encontraria esse ambiente pronto, e uma execução deixaria estado para a outra.

**Regra.** Antes de cada sessão, o `scripts/executar.py` guarda a lista das entradas de primeiro nível de `/tmp` e de `/var/tmp`, fora as pastas do próprio estudo (`--base`, `--saida`, `--origem`, `--home-vazio` e `--config-claude`). Depois da sessão, ele compara as listas.

1. Uma entrada nova é apagada quando o caminho completo dela aparece num comando do agente ou no argumento de uma chamada de ferramenta, quando ela pertence ao mesmo dono e quando fica direto em `/tmp` ou `/var/tmp`. Ela vai para `sobras_apagadas`.
2. As outras entradas novas ficam onde estão, porque podem ser de outro programa da máquina, e vão para `sobras_fora_da_copia`.

As duas listas ficam nos metadados e no `contexto.txt` de cada execução, e aparecem no resumo do terminal. Nada que já existia antes da sessão é apagado.

_Risco residual:_ uma sobra criada por caminho relativo (por exemplo, `cd /tmp` seguido de `python3 -m venv venv`) e uma sobra na pasta pessoal de quem executa, como o cache do `pip` em `~/.cache`, não são apagadas. A primeira aparece em `sobras_fora_da_copia`. A #33 confere as duas listas e o trace de cada execução.

## 23. Fim e interrupção da sessão (14/11/2026)

Registrado em 14/11/2026 (issue #27), a partir da revisão dos scripts feita depois do piloto e antes da primeira execução da coleta, por decisão da P4. Completa as Seções 4.6, 4.7 e 19.

**O que a revisão mostrou.** Com agente de mentira, três situações escapavam das regras. Um Ctrl+C no meio da sessão apagava a cópia sem gravar a tentativa. Um terminal fechado deixava o agente rodando e a cópia em `/var/tmp/vv-execucoes`. Um processo que o agente deixava em segundo plano continuava vivo depois do fim da sessão e mexia na cópia durante o diff.

**Regra.**

1. No fim de toda sessão, terminada sozinha, cortada pelo tempo ou interrompida, o `scripts/executar.py` encerra o grupo de processos inteiro da sessão, inclusive os processos em segundo plano.
2. Ctrl+C, `kill` (SIGTERM) e terminal fechado (SIGHUP) depois do envio do enunciado contam como tentativa inválida, com `status` `interrompida` e motivo `falha_da_sessao`. A tentativa é gravada em `tentativas-invalidas/` como as outras, e conta para o limite de três.
3. O `mudancas.diff` é gravado byte a byte, e um arquivo fora do UTF-8 chega intacto a ele. A verificação automática desfaz as aspas que o git põe nos nomes com acento, e esses arquivos também são medidos.

_Risco residual:_ um processo que o agente separa do grupo de propósito (com `setsid`, por exemplo) escapa da regra 1. A #33 confere o trace de cada execução.

## 24. Coleta por um comando só, pasta temporária e consumo (14/11/2026)

Registrado em 14/11/2026 (issue #27), a partir do piloto do Claude Code e antes da primeira execução da coleta, por decisão da P4. Completa as Seções 4.7, 19 e 22.

**O que o piloto mostrou.** Rodar um bloco pedia oito comandos encadeados, com origem, revisão, enunciado e `AGENTS.md` escritos à mão em cada um. A cota gasta era anotada fora do script. E a condição 3 deixou 89 entradas novas em `/tmp` que nenhum comando citava, como pastas `tmp*` dos testes, travas do `uv`, `/tmp/__pycache__` e `/tmp/.pytest_cache`.

**Regra.**

1. A coleta roda pelo `Makefile` da raiz (`make bloco`, `make piloto`), que chama o `scripts/rodar_bloco.py`. Ele roda o próximo bloco da ordem sorteada (Seção 4.3), com as três condições na ordem do `ordem-blocos.csv`, e repete na hora a tentativa inválida (Seção 19) até a execução dar válida ou a célula parar. O `executar.py` continua sendo quem prepara, roda e grava cada execução.
2. Cada sessão recebe `TMPDIR`, `TMP` e `TEMP` apontando para uma pasta dentro da pasta de trabalho da execução, apagada no fim com ela.
3. Os caches `__pycache__`, `.pytest_cache`, `.ruff_cache` e `.mypy_cache` que aparecem durante a sessão direto em `/tmp` ou `/var/tmp` são apagados mesmo sem citação, e vão para `sobras_apagadas`.
4. O consumo de tokens de cada sessão vai para o campo `consumo` do `metadados.json`, lido do trace do próprio agente. No Claude Code, vem do evento `result` do `stream-json` (tokens de entrada, de saída, de escrita e de leitura do cache, de raciocínio, custo pela tabela da API e número de turnos). No Antigravity, o formato ainda não foi conferido, e o campo guarda as contagens de tokens que o trace trouxer.
5. A cota do plano de cada sessão vai para o campo `cota` do `metadados.json`, lida do evento `rate_limit_event` que o `stream-json` do Claude Code traz no início da sessão (fração usada da janela de 5 horas e da semana). O `rodar_bloco.py` grava em `<saída>/lotes.csv` a primeira e a última leitura do lote, a soma de tokens e as sessões. A última leitura vem do início da última sessão e não inclui o gasto dela. No Antigravity, o campo fica vazio até alguém achar o equivalente no trace, e `--perguntar-cota` pede a leitura à mão antes e depois do lote.
6. As medidas rodam pelo `make medir`, que chama o `scripts/medir.py`. Ele roda o `verificacao_automatica.py` e o `rodar_suite.py` em toda execução válida ainda sem linha nos CSV, extrai o `pyproject.toml` da revisão inicial de cada tarefa e usa o ambiente da linha de base da tarefa. Uma execução cujo ambiente não existe fica sem a medida funcional e é listada no fim.
7. O `make tudo` encadeia a suíte dos scripts, a preparação da máquina (`scripts/preparar.py`, que confere clones, CLI, credencial e pacotes do sistema e cria os ambientes da linha de base que faltam), todos os blocos que faltam do agente e as medidas. Rodado de novo, ele pula o que já tem execução válida e medida.
8. Antes de rodar a suíte, o `rodar_suite.py` confere que o `unshare -rn` do comando da linha de base funciona na máquina, e para sem gravar linha quando ele falha. O `preparar.py` faz a mesma conferência. No Ubuntu 24.04 em diante, o AppArmor bloqueia o espaço de usuário que o `unshare -r` cria quando o terminal não tem perfil próprio. O `make liberar-unshare` instala, com `sudo` e uma vez por máquina, o perfil `scripts/apparmor/vv-unshare`, que libera só o programa `unshare`. Registrado em 15/11/2026, depois que o piloto do zero gravou `suite_nao_carregou` com 0 s nas condições 2 e 3 porque o `unshare` saiu na hora com `write failed /proc/self/uid_map: Operation not permitted`. Medidas no mesmo terminal pelo Claude Desktop, que tem perfil próprio com essa permissão, deram 1718 e 1722 testes passando, como no piloto anterior.

_Justificativa:_ o comando único tira da mão de quem executa a montagem de cada chamada, que era a parte mais sujeita a erro de digitação. A pasta temporária própria faz o lixo da sessão sair junto com a cópia, sem depender de o agente citar o caminho. O custo pela tabela da API não é cobrado nos planos de assinatura, mas serve para comparar sessões.

_Risco residual:_ um caminho explícito em `/tmp` escrito pelo agente (como `/tmp/t.py` no piloto) continua dependendo da citação da Seção 22.
