---
name: brain-lint
description: Weekly review of the second brain vault - broken links, orphan notes, duplicates, contradictions, incomplete frontmatter, stale notes and missing connections. Use when the user says /brain-lint or asks for a vault review.
---
# /brain-lint

1. Find the vault: the current folder if it has `index.md`; otherwise the `vault` field of `python ~/.claude/second-brain/brain.py where` (or `python3`).
2. Run `python ~/.claude/second-brain/brain.py lint <vault>`. Without spending reading tokens, it lists broken links, orphan notes, notes missing from the index, incomplete frontmatter, duplicate titles, notes untouched for more than 180 days and items in the inbox.
3. For each group, propose the fix, reading only the notes it points to. Also look for:
   - contradictions between notes on the same topic (for example, facts with conflicting dates or values);
   - notes that should link to each other and do not.
4. Obvious fixes (a misspelled link, a note missing from the index) can be applied directly. For batch changes, show the plan and ask first. Afterwards: a journal line and a commit of only the files you touched.
5. Once brain-core exists (phase 2), use the `neighbors` tool for connections suggested by the embeddings.
6. In a work vault: point out notes with generic knowledge (no names, clients or internal data) that could be rewritten for the personal vault. Only propose; nothing leaves without the user's approval.
