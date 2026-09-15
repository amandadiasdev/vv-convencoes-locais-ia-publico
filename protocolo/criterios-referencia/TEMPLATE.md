# Critérios de referência: <nome do repositório>

- **URL:**
- **Licença:**
- **Revisão de leitura (commit):**
- **Configuração do Ruff:** arquivo e linhas
- **Comando de teste:**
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
