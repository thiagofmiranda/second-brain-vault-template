---
name: lint
description: Revisão semanal do vault do second brain - links quebrados, notas órfãs, duplicatas, contradições, frontmatter incompleto, notas desatualizadas e conexões que faltam. Use quando o usuário disser /lint ou pedir uma revisão do vault.
---
# /lint

1. Descubra o vault: o diretório atual, se tiver `index.md`; senão, o campo `vault` de `python ~/.claude/second-brain/brain.py onde` (ou `python3`).
2. Rode `python ~/.claude/second-brain/brain.py lint <vault>`. Sem gastar tokens de leitura, ele lista links quebrados, notas órfãs, notas fora do índice, frontmatter incompleto, títulos duplicados, notas paradas há mais de 180 dias e itens no inbox.
3. Para cada grupo, proponha a correção lendo só as notas apontadas. Procure também:
   - contradições entre notas do mesmo assunto (por exemplo, fatos com datas ou valores conflitantes);
   - notas que deveriam se ligar e não se ligam.
4. Correções óbvias (link com erro de grafia, nota faltando no índice) podem ser feitas direto. Para mudanças em lote, mostre o plano e pergunte antes. Depois: linha no diário e commit só dos arquivos tocados.
5. Quando a brain-core existir (Fase 2), use a ferramenta `vizinhos` para as conexões sugeridas pelos embeddings.
6. No vault de trabalho: aponte notas com conhecimento genérico (sem nomes, clientes ou dados internos) que poderiam ser reescritas para o vault pessoal. Só proponha; nada sai sem aprovação do usuário.
