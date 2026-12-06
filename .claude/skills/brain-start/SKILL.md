---
name: brain-start
description: Starts a work session on a project by reading the project note in the second brain vault, the latest checkpoint and the decisions, so the session knows where it left off. Use when the user says /brain-start or asks to load a project's context at the beginning of a session.
argument-hint: "[project]"
---
# /brain-start

Requested project: $ARGUMENTS (if none was given, use the project of the current folder).

1. Run `python ~/.claude/second-brain/brain.py where` (or `python3`). Use `vault` and `project`. If an argument was given, it wins: look for `wiki/projects/<argument>.md` or a project note with that alias.
2. Read, in this order, only this:
   - `wiki/projects/<project>.md` (goal, current state, decisions);
   - `sessions/<project>/checkpoint.md`;
   - the last 5 lines of `sessions/<project>/log.md`, if it exists.
3. If the note has `repo:`, run `git log --oneline -10` and `git status --short` in that repository to see what changed since the checkpoint.
4. Answer in at most 10 lines: goal, where it stopped, pending items, suggested next step. Do not read other notes unless the user asks or the next step requires it.

## If the project has no note yet

Offer, and only do it after the user agrees:

- create `wiki/projects/<project>.md` from `templates/project.md`, with `repo:` pointing to the repository, and the checkpoint from `templates/session.md`;
- add the note to `index.md`;
- add this line to the repository's `CLAUDE.md`: `Context and history of this project: <vault>/wiki/projects/<project>.md`.
