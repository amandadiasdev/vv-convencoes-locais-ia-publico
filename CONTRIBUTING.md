# Como trabalhar neste repositório

## Fluxo

1. Pegue a _issue_ com o seu rótulo (`pessoa-1` a `pessoa-6`).
2. Crie um branch a partir de `main`: `fase/<numero-da-issue>-<assunto-curto>`.
3. Commits no padrão Conventional Commits, assunto com até 50 caracteres.
4. Abra um _pull request_ referenciando a issue com `Closes #N`.
5. Toda alteração no `protocolo/` precisa da revisão de outra pessoa antes do
   merge, porque ela muda a definição do experimento.

## O que nunca vai para `main` sem revisão

- Arquivos em `protocolo/`.
- Qualquer edição em `dados/brutos/`. Dado bruto é acrescentado, nunca corrigido
  no lugar. Correção humana entra em arquivo separado, ao lado do original.

## Artigo

O fonte fica em `artigo/`. Compile com `latexmk -pdf sigconf.tex` e não comite
os arquivos auxiliares (já ignorados no `.gitignore`).
