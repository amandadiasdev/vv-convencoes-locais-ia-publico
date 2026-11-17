# AGENTS.md

Regras para qualquer agente de IA que trabalhe neste repositório (Claude Code, Codex, Gemini CLI e outros). Valem para texto do artigo, issues, protocolo e código.

## Antes de escrever qualquer parte do artigo

Leia nesta ordem, cada arquivo inteiro.

1. `artigo/sigconf.tex`, a cópia de leitura do artigo (`artigo/LEIAME.md` diz a data da cópia). O texto novo usa os mesmos termos, rótulos `\label` e números que o artigo já usa.
2. O corpo e os comentários da issue da sua parte, com `gh issue view <número> --json body,comments --jq '.body, .comments[].body'`. Quando os dois divergem, vale o comentário mais recente. No corpo, a seção "Arquivos com os resultados" diz de qual arquivo sai cada número, e a seção "Escrita acadêmica e científica" diz como escrever. O comentário "Resultados para esta seção" mais recente traz os números já conferidos da sua parte.
3. `dados/processados/resultados-parciais.md`, com os números já medidos e a fonte de cada um, e `dados/processados/LEIAME-analise.md`, que explica cada arquivo de resultado.
4. As seções do `protocolo/protocolo.md` que a issue cita. A Seção 25 registra o que mudou depois da coleta.

## O estudo hoje

- O estudo tem um agente, o Claude Code 2.1.323 com o modelo `claude-sonnet-5-5` e esforço `medium`. O Antigravity CLI saiu do estudo (protocolo, Seção 25.1). Texto novo fala de um agente e de 120 execuções, sem comparação entre agentes.
- São 8 tarefas (a-1 a a-4 no fsspec, b-1 a b-4 no novelWriter), 3 condições e 5 execuções por célula, num total de 120 sessões, todas válidas.
- A avaliação humana cobriu 48 implementações, 2 por célula, e está completa (PR #74). A nota de cada critério é a média das notas de P1 e P2 (protocolo, Seção 25.4).
- Nomenclatura (kappa 0,63) e Tratamento de erros (0,65) ficaram abaixo de 0,667 e saíram da análise (protocolo, Seções 16 e 20). Com isso a pontuação de superfície é a média de formatação e lint, só o lint em b-2 e b-4, e a condição 1 ficou sem pontuação humana.
- Os testes T1 (QP1) e T2 (QP2) já têm valor p, em `dados/processados/testes.csv`. Com 8 tarefas, o texto trata os dois como exploratórios (protocolo, Seção 8.9).
- As notas humanas ainda podem mudar, porque a P2 não respondeu à revisão de 20 notas pedida no PR #71. Antes de usar um número de kappa, pontuação humana, T1 ou T2, confira o valor no arquivo.
- O teste exploratório com tarefas grandes (`exploratorio/README.md`, protocolo Seção 25.3) fica separado do estudo principal. A #75 (item 9) pede ao grupo a decisão de mantê-lo no artigo, e, se ele ficar, entra com o rótulo de exploratório.

## Números

- Todo número do texto sai de um arquivo do repositório. Ao entregar, liste cada número com o arquivo de onde veio.
- Nenhum número, citação, data ou resultado pode ser inventado. Quando um dado ainda não existe, escreva que ele está pendente, o que falta e qual issue fecha a pendência.
- Resultado nulo, negativo ou inconclusivo entra no texto como os outros.
- Antes de entregar, releia o texto procurando números e confira cada um na fonte.

## Onde o texto entra

- O fonte oficial do artigo é o projeto do Squad 04 no Overleaf, e o texto novo entra lá. A pasta `artigo/` é cópia de leitura, e só a P4 a atualiza.
- Texto novo ou alterado fica dentro de `\textcolor{red}{...}` até o grupo aprovar.
- O artigo tem de 8 a 12 páginas sem contar as referências. Compile e confira a contagem antes de entregar.

## Escrita

- Português do Brasil, em frases diretas.
- Baseie o texto na escrita acadêmica e científica, a dos artigos científicos de Engenharia de Software. Os modelos são as seções já escritas do `artigo/sigconf.tex` e os artigos citados em `artigo/sample-base.bib`.
- Dois artigos publicados servem de exemplo da forma do texto, o FLeet (Middleware '20, DOI `10.1145/3423211.3425685`) e o de detecção de sensores anômalos (Measurement, 2020, DOI `10.1016/j.measurement.2020.108042`). A seção "Escrita acadêmica e científica" de cada issue traz trechos dos dois com a página. Os dois estão em inglês e usam "we", e o texto do artigo segue em português e na forma impessoal.
- Use a forma impessoal que o artigo já usa, como em "Adotou-se um experimento controlado". Relate no passado o que foi feito e medido, e use o presente para o que uma tabela mostra.
- Apoie toda afirmação em um número com a tabela ou figura dele, ou em uma citação com `\cite{...}`. Adjetivo sem número, como "expressivo", fica de fora.
- Separe o fato da interpretação. Para uma explicação que os dados não testaram, use "sugere" ou "é compatível com".
- Escreva em parágrafos, com uma ideia em cada um, e cada sigla por extenso na primeira vez.
- Use vírgula decimal, com 2 casas nas medidas e 4 nos valores p.
- A #76 lista o tempo verbal e os termos que o grupo ainda vai unificar (itens A4 e C1 a C7).
- Resultados só descrevem e apontam a tabela ou a figura de cada número. Explicação e causa ficam na Discussão.
- Use os termos do artigo: condição 1, 2 e 3, célula, execução, densidade de violações (violações do Ruff por 100 linhas adicionadas) e conformidade de formatação.

## Pessoas aparecem só pelo papel

- Em dados, protocolo, scripts, fichas, issues e no artigo, quem fez algo aparece como P1 a P6, ou como avaliadora X e avaliadora Y. Nomes aparecem só na lista de autores do artigo.
- A tabela que liga papel a pessoa fica fora do repositório.
- Cada execução grava o papel de quem a rodou (`executor: P4`), e cada ficha grava o papel da avaliadora.
