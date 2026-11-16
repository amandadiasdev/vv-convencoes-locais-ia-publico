# AGENTS.md

Regras para qualquer agente de IA que trabalhe neste repositório (Claude Code, Codex, Gemini CLI e outros). Valem para texto do artigo, issues, protocolo e código.

## Antes de escrever qualquer parte do artigo

Leia nesta ordem, cada arquivo inteiro.

1. `artigo/sigconf.tex`, a cópia de leitura do artigo (`artigo/LEIAME.md` diz a data da cópia). O texto novo usa os mesmos termos, rótulos `\label` e números que o artigo já usa.
2. O corpo e os comentários da issue da sua parte, com `gh issue view <número> --json body,comments --jq '.body, .comments[].body'`. Quando os dois divergem, vale o comentário mais recente. O comentário "Resultados para esta seção" diz o jeito de descrever os números na sua parte.
3. `dados/processados/resultados-parciais.md`, com os números já medidos e a fonte de cada um, e `dados/processados/LEIAME-analise.md`, que explica cada arquivo de resultado.
4. As seções do `protocolo/protocolo.md` que a issue cita. A Seção 25 registra o que mudou depois da coleta.

## O estudo hoje

- O estudo tem um agente, o Claude Code 2.1.323 com o modelo `claude-sonnet-5-5` e esforço `medium`. O Antigravity CLI saiu do estudo (protocolo, Seção 25.1). Texto novo fala de um agente e de 120 execuções, sem comparação entre agentes.
- São 8 tarefas (a-1 a a-4 no fsspec, b-1 a b-4 no novelWriter), 3 condições e 5 execuções por célula, num total de 120 sessões, todas válidas.
- A avaliação humana cobre 48 implementações, 2 por célula. Ela ainda não aconteceu, então os testes T1 e T2 ainda não têm valor p.
- O teste exploratório com tarefas grandes (`exploratorio/README.md`, protocolo Seção 25.3) fica separado do estudo principal e entra no texto com o rótulo de exploratório.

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
- Resultados só descrevem e apontam a tabela ou a figura de cada número. Explicação e causa ficam na Discussão.
- Use os termos do artigo: condição 1, 2 e 3, célula, execução, densidade de violações (violações do Ruff por 100 linhas adicionadas) e conformidade de formatação.

## Pessoas aparecem só pelo papel

- Em dados, protocolo, scripts, fichas, issues e no artigo, quem fez algo aparece como P1 a P6, ou como avaliadora X e avaliadora Y. Nomes aparecem só na lista de autores do artigo.
- A tabela que liga papel a pessoa fica fora do repositório.
- Cada execução grava o papel de quem a rodou (`executor: P4`), e cada ficha grava o papel da avaliadora.
