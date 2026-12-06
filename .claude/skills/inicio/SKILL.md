---
name: inicio
description: Começa uma sessão de trabalho num projeto lendo a nota do projeto no vault do second brain, o último checkpoint e as decisões, para saber onde parou. Use quando o usuário disser /inicio ou pedir para retomar o contexto de um projeto no começo da sessão.
argument-hint: "[projeto]"
---
# /inicio

Projeto pedido: $ARGUMENTS (se não veio nenhum, use o projeto do diretório atual).

1. Rode `python ~/.claude/second-brain/brain.py onde` (ou `python3`). Use `vault` e `projeto`. Se veio argumento, ele manda: procure `wiki/projetos/<argumento>.md` ou uma nota de projeto com esse alias.
2. Leia, nesta ordem, só isto:
   - `wiki/projetos/<projeto>.md` (objetivo, estado atual, decisões);
   - `sessoes/<projeto>/checkpoint.md`;
   - as últimas 5 linhas de `sessoes/<projeto>/registro.md`, se existir.
3. Se a nota tem `repo:`, rode no repositório `git log --oneline -10` e `git status --short` para ver o que mudou desde o checkpoint.
4. Responda em até 10 linhas: objetivo, onde parou, pendências, próximo passo sugerido. Não leia outras notas, a menos que o usuário peça ou o próximo passo exija.

## Se o projeto ainda não tem nota

Ofereça, e só faça depois que o usuário concordar:

- criar `wiki/projetos/<projeto>.md` a partir de `templates/projeto.md`, com `repo:` apontando para o repositório, e o checkpoint a partir de `templates/sessao.md`;
- adicionar a nota ao `index.md`;
- acrescentar ao `CLAUDE.md` do repositório a linha `Contexto e histórico deste projeto: <vault>/wiki/projetos/<projeto>.md`.
