# Critérios de referência: <nome do repositório>

- **URL:**
- **Perfil:** biblioteca ou aplicação
- **Licença:**
- **Revisão de leitura (commit):**
- **Configuração do Ruff:** arquivo e linhas
- **Ruff na integração contínua:** workflow e linha que rodam `ruff check` e
  `ruff format --check`
- **Tamanho:** linhas de código de produção medidas com `cloc` (comando e total)
- **Ambiente e comando de teste:** job da integração contínua reproduzido e
  comando usado
- **Suíte:** tempo sem rede, testes pulados e resultado das três execuções
- **Atividade (12 meses):** commits humanos e autores humanos
- **Coautoria de IA (12 meses):** commits com coautoria declarada / commits
  humanos
- **Arquivos de instrução para agentes:** ausentes na revisão de leitura
- **Estrelas na data da seleção:**
- **Versões:** Python, Ruff, pytest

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
