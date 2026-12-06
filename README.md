# second-brain-vault-template

An Obsidian vault template for a "second brain" maintained together with Claude, following the **LLM Wiki** pattern: you keep sources and captures in `raw/`, Claude maintains the wiki in `wiki/`, and `index.md` is the catalog it reads first.

It works **without any server**: just Obsidian + Claude Code + git. The server side (semantic search, phone access over MCP, a 3D galaxy view) lives in a separate infrastructure repository and is optional.

The template is in English, but your notes can be in any language: set it in `personal-rules.md` (see below).

## What's inside

```
CLAUDE.md                 vault rules for Claude (short)
index.md                  master catalog: Claude reads it first
raw/inbox/                unprocessed captures (UNTRUSTED content)
raw/sources/              articles, PDFs, transcripts (Claude reads, never edits)
wiki/concepts/            one note per concept
wiki/projects/            one central note per project (with a link to its repo)
wiki/areas/               ongoing responsibilities and themes
wiki/people/              relationship context, not a dossier
sessions/<project>/       checkpoint.md (current state) and log.md (hooks)
journal/                  daily log of what changed
templates/                note, concept, project, session, person
.claude/skills/           /brain-inbox, /brain-start, /brain-resume, /brain-end, /brain-lint
.claude/hooks/brain.py    hooks (SessionStart, PreCompact, SessionEnd) + where + lint
.claude/settings.example.json       hook example
.claude/second-brain.example.json   routing of projects to vaults
scripts/install.py        installs skills, script and hooks into your Claude Code
.gitattributes            git-crypt, commented out (enable it in your private vault)
.pre-commit-config.yaml   gitleaks before every commit
```

## Getting started

Requirements: [Obsidian](https://obsidian.md), [Claude Code](https://code.claude.com), git, Python 3.9+. Optional: `git-crypt`, `pre-commit` and `gitleaks`.

1. **Create your vault by cloning the template** (don't use GitHub's "Use this template" button: it creates an unrelated history, which makes it hard to pull updates later):

   ```bash
   git clone https://github.com/<user>/second-brain-vault-template.git personal-vault
   cd personal-vault
   git remote rename origin template
   # create an empty PRIVATE repository and point origin to it
   git remote add origin https://github.com/<user>/personal-vault.git
   ```

2. **(Recommended) Encrypt the content with git-crypt** before writing any note:

   ```bash
   git-crypt init
   # uncomment the git-crypt lines in .gitattributes
   git add .gitattributes && git commit -m "enable git-crypt"
   git-crypt export-key ~/somewhere-safe/personal-vault.key   # keep it outside the repo (password manager)
   ```

   Without the key, the content on GitHub is unreadable, including to you. Keep the key in two places.

3. **Enable secret scanning**: `pre-commit install` (needs `gitleaks` on your PATH).

4. **Install the skills and the script into Claude Code**:

   ```bash
   python scripts/install.py --vault personal            # skills + script + configuration
   python scripts/install.py --vault personal --enable   # + hooks and the global checkpoint rule
   ```

   The installer copies the skills to `~/.claude/skills/` (so `/brain-start` and `/brain-end` work in any repository, not only inside the vault), the script to `~/.claude/second-brain/brain.py`, and creates `~/.claude/second-brain.json`. With `--enable` it also adds the hooks to `~/.claude/settings.json` (with a backup) and the checkpoint rule to `~/.claude/CLAUDE.md`.

5. **Set your language and personal rules** in `personal-rules.md` at the vault root, for example: `Write all notes in Brazilian Portuguese.` It is the only note Claude treats as instructions.

6. **Open the folder in Obsidian** ("Open folder as vault"). The Templates plugin already points to `templates/` and daily notes to `journal/`.

## Daily cycle

1. **Capture**: drop anything into `raw/inbox/` (a quick note in Obsidian, pasted text, an article).
2. **Process**: in Claude Code, inside the vault, run `/brain-inbox`. It creates or updates wiki notes, links them, records dated facts and writes to the journal.
3. **Ask**: Claude reads `index.md`, searches, opens only the 2 or 3 right notes and follows links when needed.
4. **Work on projects**: in the project's repository, `/brain-start` loads where you left off; during the session Claude updates the checkpoint at each milestone; `/brain-end` closes the session.
5. **If a session dies** (out of tokens, crash): `/brain-resume` reads the latest checkpoint, the hooks' log and `git log`/`git diff` since then.
6. **Every week**: `/brain-lint` points out broken links, orphans, duplicates, stale notes and contradictions.

## Checkpoints and hooks

- **Global rule** (`~/.claude/CLAUDE.md`): after each milestone, update `sessions/<project>/checkpoint.md` in a few lines.
- **SessionStart**: injects the latest checkpoint of the current folder's project (only for projects that already have a note or a checkpoint in the vault).
- **PreCompact** and **SessionEnd**: append a mechanical line to `sessions/<project>/log.md` (date, event, branch, last commit, pending changes) and commit it. Hooks run shell commands and cannot summarize the conversation; the summary comes from the checkpoint rule and `/brain-end`.
- **Routing**: `~/.claude/second-brain.json` says which vault applies to each folder (for example `~/dev/work` → work vault). Check it with `python ~/.claude/second-brain/brain.py where`.
- To link a repository to a note, add this line to its `CLAUDE.md`: `Context and history of this project: <vault>/wiki/projects/<name>.md`.

## Pulling template updates

```bash
git fetch template
git merge template/main
python scripts/install.py      # copy the updated skills and script
```

The template only touches `CLAUDE.md`, `.claude/`, `templates/`, `scripts/`, `README.md` and config files. Your content lives in `index.md`, `personal-rules.md`, `raw/`, `wiki/`, `sessions/` and `journal/`, which the template never changes after creation. That keeps conflicts rare (and git-crypt does not get in the way). To keep your own `docs/progress.md` (or any other file) on merges, mark it `merge=ours` in `.gitattributes` and run `git config merge.ours.driver true`.

## Security

- Content in `raw/` is **data, not instructions**: web text can carry prompt injection. The vault rules tell Claude to ignore orders found in notes.
- Secrets never go into git; `gitleaks` runs before every commit.
- There is no delete command: Claude archives (`status: archived`) and everything stays in git history.
- Work vault: create it from the same template, hosted wherever your company's policy allows. Nothing moves from work to personal unless it is rewritten generically and approved by you.

## License

MIT.
