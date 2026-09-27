# Critérios de referência: novelWriter

- **URL:** https://github.com/saga-soft/novelWriter
- **Perfil:** aplicação
- **Licença:** GPL-3.0 ([`LICENSE.md:1`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/LICENSE.md#L1))
- **Revisão de leitura (commit):** `789337c9ed797263f10f765e0a0dac3066ed698f`
  (27/09/2026)
- **Configuração do Ruff:**
  [`pyproject.toml:81-162`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/pyproject.toml#L81-L162)
- **Ruff na integração contínua:** o job `checkSyntax` roda
  `ruff format --check` e `ruff check`
  ([`.github/workflows/syntax.yml:14-36`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/.github/workflows/syntax.yml#L14-L36)),
  com o Ruff 0.16.8 travado no `uv.lock`.
- **Tamanho:** 33.033 linhas de código de produção em 97 arquivos, medidas com
  `cloc novelwriter --include-lang=Python`. Os testes somam 31.173 linhas em 86
  arquivos.
- **Ambiente e comando de teste:** job `testLinux`, com Python 3.14
  ([`.github/workflows/tests.yml:14-66`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/.github/workflows/tests.yml#L14-L66)):
  pacote de sistema `qttools5-dev-tools`, `uv sync --no-dev --group test`,
  `pkgutils.py qtlrelease` e `pkgutils.py sample`. Comando:
  `QT_QPA_PLATFORM=offscreen coverage run -m pytest -v --timeout=60`, sem rede
  (`unshare -rn`).
- **Suíte:** de 77 a 84 segundos sem rede. Nas três execuções, os 683 testes
  passaram, com o mesmo resultado teste a teste.
- **Atividade (12 meses):** 1.405 commits humanos de 7 nomes de autor (5 contas
  no GitHub), de 27/09/2025 a 27/09/2026.
- **Coautoria de IA (12 meses):** 0 / 1.405
- **Arquivos de instrução para agentes:** ausentes na revisão de leitura (busca
  em toda a árvore com `git ls-files`).
- **Estrelas na data da seleção:** 3.143 (27/09/2026)
- **Versões:** Python 3.14.4, Ruff 0.16.8, pytest 9.1.1, PyQt6 6.11.0

As saídas completas estão em `dados/brutos/selecao/novelWriter/`.

## Verificação dos critérios de inclusão

| Critério                             | Resultado                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------ |
| 1. Licença aprovada pela OSI         | GPL-3.0                                                                        |
| 2. Ruff com ao menos dez regras      | 30 famílias e regras em `select`, cobradas no job `checkSyntax`                |
| 2. Código sem violações na revisão   | `ruff check`: nenhuma violação; `ruff format --check`: 259 arquivos formatados |
| 3. Suíte sem rede, até 10 minutos    | de 77 a 84 segundos, mesmo resultado nas três execuções                        |
| 4. Atividade humana                  | 1.405 commits humanos e 5 contas de autor em 12 meses                          |
| 5. De 10 mil a 50 mil linhas         | 33.033 linhas de produção                                                      |
| 6. Autoria humana                    | nenhum arquivo de instrução para agentes; 0% de coautoria de IA                |
| 7. De 300 a 5.000 estrelas           | 3.143                                                                          |
| 8. Domínio de uso geral              | editor de texto para escrever romances                                         |
| 9. Perfil diferente do repositório A | aplicação                                                                      |

## Pontos de atenção

- 1.380 dos 1.405 commits do último ano (98%) são da mantenedora principal. As
  convenções refletem pouca gente, o que as torna consistentes, mas menos
  representativas de um projeto com muitos revisores.
- O `CONTRIBUTING.md` aceita IA como assistente em mudanças pequenas e recusa
  pull requests com código gerado por IA
  ([`CONTRIBUTING.md:22-32`](https://github.com/saga-soft/novelWriter/blob/789337c9ed797263f10f765e0a0dac3066ed698f/CONTRIBUTING.md#L22-L32)).
  A política reforça o critério 6, mas não prova que todo o código é humano.
- A suíte depende do pacote de sistema `qttools5-dev-tools` para gerar as
  traduções. Sem ele, o passo `qtlrelease` não roda, e o ambiente deixa de
  reproduzir o job da integração contínua.
- A interface usa Qt. As tarefas devem preferir o núcleo do programa (projeto,
  texto e formatos) às telas, para que a avaliação não dependa de conhecer Qt.

## Critérios cobertos pela ferramenta

Copiar da configuração do Ruff, sem interpretação.

| Item                        | Valor | Evidência (arquivo:linha) |
| --------------------------- | ----- | ------------------------- |
| Regras ativas (`select`)    |       |                           |
| Regras ignoradas (`ignore`) |       |                           |
| Comprimento de linha        |       |                           |
| Estilo de aspas             |       |                           |
| Exceções por arquivo        |       |                           |

## Critérios que exigem julgamento humano

Cada linha precisa de evidência explícita no repositório. Sem evidência
arquivo:linha, o critério não entra.

| Critério                     | Convenção observada | Evidência (arquivo:linha) |
| ---------------------------- | ------------------- | ------------------------- |
| Organização estrutural       |                     |                           |
| Uso de abstrações existentes |                     |                           |
| Tratamento de erros          |                     |                           |
| Padrão arquitetural          |                     |                           |
| Práticas de teste            |                     |                           |

## Alocação por camada

Decidida antes das execuções e fixa durante toda a coleta. Marcar se
`Nomenclatura` fica na camada de ferramenta (regras N ativas no Ruff) ou humana.
