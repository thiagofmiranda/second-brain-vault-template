---
name: brain-resume
description: Resumes a work session that died (out of tokens, crash, compaction) by reading the latest checkpoint in the second brain vault plus git log and git diff since then, rebuilding the state without asking the user to explain again. Use when the user says /brain-resume or that the previous session died.
argument-hint: "[project]"
---
# /brain-resume

Requested project: $ARGUMENTS (if none was given, use the project of the current folder).

1. Run `python ~/.claude/second-brain/brain.py where` (or `python3`) to get `vault`, `project` and `repo`.
2. Read `sessions/<project>/checkpoint.md` and note its `updated` date. Read the last 10 lines of `sessions/<project>/log.md`: they show when the session ended (PreCompact, SessionEnd) and the git state at that moment.
3. In the repository: `git log --since="<checkpoint date>" --stat --oneline`, `git status --short` and `git diff --stat`. Read the diff if it is small; if it is large, read only the central files.
4. Rebuild the state:
   - what was already done (checkpoint);
   - what was done afterwards (commits and diff);
   - what was in progress (uncommitted changes);
   - the next step.
5. Rewrite `sessions/<project>/checkpoint.md` with that state (Done, Pending, Decisions, Next step; `updated` set to today).
6. Show it to the user in at most 12 lines, marking what is your inference, and ask whether to continue with the next step.
