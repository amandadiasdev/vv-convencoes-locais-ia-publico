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

**Acesso à web:** a ferramenta `search_web` está disponível por padrão no
modelo escolhido. A decisão sobre permitir ou bloquear acesso à web durante as
sessões de coleta é da issue #9 e será registrada aqui após combinado com o
grupo.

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
de aderência.

## 6. Medidas automáticas

- **Densidade de violações:** violações do linter por cem linhas adicionadas.
- **Conformidade de formatação:** binária, o formatador reporta diferenças ou não.

Contagem restrita às linhas adicionadas ou modificadas, obtidas do diff, para
não atribuir ao agente violações preexistentes. Versão exata das ferramentas
registrada.

## 7. Julgamento humano

Escala ordinal de três níveis: 0 não segue, 1 segue parcialmente, 2 segue.
Pontuação 0 ou 1 exige justificativa escrita apontando o critério contrariado e
o trecho do repositório que o evidencia.

Pontuação da implementação = soma obtida / soma máxima dos critérios aplicáveis.

**Cegamento:** arquivos renomeados com identificadores aleatórios, `AGENTS.md` e
enunciados retirados do material, ordem embaralhada. Os avaliadores não sabem a
condição, o agente nem a execução.

**Concordância:** kappa de Cohen com pesos lineares, por critério e no conjunto,
relatado antes de qualquer conciliação. Divergências resolvidas por consenso;
sem consenso, um terceiro integrante decide. A taxa de divergências é relatada
junto com o kappa.

Nenhum outro sistema de IA atua como avaliador final.

## 8. Análise

- Mediana e amplitude interquartil das cinco execuções por célula.
- Teste de postos sinalizados de Wilcoxon pareado sobre as medianas por tarefa.
- Duas comparações (condição 1 contra 2, condição 2 contra 3) com correção de
  Holm-Bonferroni.
- Com oito tarefas, o teste é tratado como exploratório.
- Resultados relatados separadamente por agente antes de qualquer agregação.

QP1 é respondida pela comparação 1 contra 2. QP2, pela comparação 2 contra 3.
