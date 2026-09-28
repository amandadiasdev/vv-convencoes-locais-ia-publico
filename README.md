# Convenções de codificação locais e IA generativa

Repositório de trabalho do Squad 04 (AL0342, Verificação e Validação, Unipampa)
para o estudo sobre aderência de agentes de codificação às convenções locais de
um repositório.

## Questões de pesquisa

- **QP1:** ao gerar código para um projeto existente, a IA generativa aplica as
  convenções locais do repositório ou reproduz padrões genéricos, isto é, os
  mesmos padrões que produz sem acesso ao projeto?
- **QP2:** de que forma a explicitação das convenções influencia a aderência?

## Desenho do estudo

Estudo de caso comparativo com múltiplas unidades de análise. A unidade de
análise é uma implementação gerada: o conjunto de arquivos que um agente produz
para uma tarefa, em uma condição, em uma execução independente.

| Fator       | Níveis                                                                                                         |
| ----------- | -------------------------------------------------------------------------------------------------------------- |
| Repositório | 2 projetos Python (biblioteca e aplicação), de 10 mil a 50 mil linhas, com Ruff cobrado na integração contínua |
| Tarefa      | 4 por repositório, derivadas de commits reais                                                                  |
| Condição    | 1 sem contexto, 2 com repositório, 3 com repositório e `AGENTS.md`                                             |
| Execução    | 5 repetições independentes por célula                                                                          |
| Agente      | Antigravity CLI, Claude Code                                                                                   |

2 × 4 × 3 × 5 × 2 = **240 implementações geradas**. Todas passam pela
verificação automática. O julgamento humano cobre uma subamostra estratificada
de 2 das 5 execuções por célula, ou seja, **96 implementações** avaliadas por
dois integrantes de forma cega e independente.

## Estrutura

```
protocolo/                 protocolo congelado antes da coleta
  criterios-referencia/    critérios de cada repositório, com evidência arquivo:linha
  tarefas/                 enunciados e critérios de aceitação funcional
  avaliacao/               ficha de julgamento humano e regra de cegamento
scripts/                   seleção, execução isolada, verificação automática, análise
dados/brutos/              saídas completas das 240 execuções, sem edição
  selecao/                 busca e verificações locais da seleção dos repositórios
dados/processados/         tabelas derivadas e resultados da análise
artigo/                    fonte LaTeX do paper (formato sigconf da ACM)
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
| Pessoa 6 | Execução das 120 sessões do Antigravity CLI. Análise estatística, tabelas e figuras                      |

A Pessoa 4 escreve o `AGENTS.md` e, por isso, não pode avaliar (exigência da
Seção de julgamento humano do artigo).
