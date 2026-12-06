---
name: retomar
description: Retoma uma sessão de trabalho que caiu (fim de tokens, travamento, compactação) lendo o último checkpoint do vault do second brain e o git log e git diff desde então, e reconstrói o estado sem pedir para o usuário reexplicar. Use quando o usuário disser /retomar ou que a sessão anterior caiu.
argument-hint: "[projeto]"
---
# /retomar

Projeto pedido: $ARGUMENTS (se não veio nenhum, use o projeto do diretório atual).

1. Rode `python ~/.claude/second-brain/brain.py onde` (ou `python3`) para achar `vault`, `projeto` e `repo`.
2. Leia `sessoes/<projeto>/checkpoint.md` e guarde a data de `updated`. Leia as últimas 10 linhas de `sessoes/<projeto>/registro.md`: elas mostram quando a sessão caiu (PreCompact, SessionEnd) e o estado do git naquele momento.
3. No repositório: `git log --since="<data do checkpoint>" --stat --oneline`, `git status --short` e `git diff --stat`. Leia o diff se for pequeno; se for grande, leia só os arquivos centrais.
4. Reconstrua o estado:
   - o que já estava feito (checkpoint);
   - o que foi feito depois (commits e diff);
   - o que estava em andamento (alterações não commitadas);
   - o próximo passo.
5. Reescreva `sessoes/<projeto>/checkpoint.md` com esse estado (Feito, Pendente, Decisões, Próximo passo; `updated` de hoje).
6. Mostre ao usuário em até 12 linhas, marcando o que é inferência sua, e pergunte se pode seguir pelo próximo passo.
