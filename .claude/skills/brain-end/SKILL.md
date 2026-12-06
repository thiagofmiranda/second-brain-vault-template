---
name: brain-end
description: Closes a work session in the second brain by writing the project checkpoint (done, pending, decisions, next step) and updating the project note and the journal. Use when the user says /brain-end or that they are wrapping up the session.
argument-hint: "[project]"
---
# /brain-end

Requested project: $ARGUMENTS (if none was given, use the project of the current folder).

1. Run `python ~/.claude/second-brain/brain.py where` (or `python3`) to get `vault` and `project`. If the project has no note, offer to create it as in `/brain-start` before continuing.
2. Based on this conversation, rewrite `sessions/<project>/checkpoint.md` (template `templates/session.md`), at most 30 lines:
   - **Done**: what this session did;
   - **Pending**: what is still open;
   - **Decisions**: one line each, with the why;
   - **Next step**: 1 to 3 concrete items.
3. In the project note (`wiki/projects/<project>.md`):
   - rewrite `## Current state` in 2 to 4 lines;
   - important decisions go in `## Decisions` and in `## Facts` (`- YYYY-MM-DD: ...`);
   - reusable learnings go in `## Learnings`, or in a concept note if they are generic;
   - update `updated`.
4. One line in `journal/YYYY-MM-DD.md`: `- [[<project>]]: <one-line summary>`.
5. Commit only those files in the vault: `git commit -m "end of session: <project>"`.
6. Show the checkpoint to the user in a few lines.

Write in the vault's language (see the vault's `CLAUDE.md`).
