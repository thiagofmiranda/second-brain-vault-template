---
name: fim
description: Fecha uma sessão de trabalho no second brain, gravando o checkpoint do projeto (feito, pendente, decisões, próximo passo), atualizando a nota do projeto e o diário. Use quando o usuário disser /fim ou que vai encerrar a sessão.
argument-hint: "[projeto]"
---
# /fim

Projeto pedido: $ARGUMENTS (se não veio nenhum, use o projeto do diretório atual).

1. Rode `python ~/.claude/second-brain/brain.py onde` (ou `python3`) para achar `vault` e `projeto`. Se o projeto não tem nota, ofereça criá-la como no `/inicio` antes de continuar.
2. Com base nesta conversa, reescreva `sessoes/<projeto>/checkpoint.md` (modelo `templates/sessao.md`), no máximo 30 linhas:
   - **Feito**: o que esta sessão fez;
   - **Pendente**: o que ficou aberto;
   - **Decisões**: uma linha cada, com o porquê;
   - **Próximo passo**: de 1 a 3 itens concretos.
3. Na nota do projeto (`wiki/projetos/<projeto>.md`):
   - reescreva `## Estado atual` em 2 a 4 linhas;
   - decisões importantes em `## Decisões` e em `## Fatos` (`- AAAA-MM-DD: ...`);
   - aprendizados reaproveitáveis em `## Aprendizados`, ou numa nota de conceito se forem genéricos;
   - atualize `updated`.
4. Uma linha em `diario/AAAA-MM-DD.md`: `- [[<projeto>]]: <resumo em uma linha>`.
5. Commit no vault só desses arquivos: `git commit -m "fim de sessão: <projeto>"`.
6. Mostre o checkpoint ao usuário em poucas linhas.
