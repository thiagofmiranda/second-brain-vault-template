# Progress: second-brain-vault-template

## 2026-12-06: template created (phase 1)

- Structure, vault rules (`CLAUDE.md`), standard frontmatter, note templates (note, concept, project, session, person).
- Skills `/brain-inbox`, `/brain-start`, `/brain-resume`, `/brain-end`, `/brain-lint`.
- `brain.py`: SessionStart (injects checkpoint), PreCompact and SessionEnd (mechanical log line + commit), `where` (routing) and `lint` (mechanical review). Standard library only.
- `install.py`: copies skills and script to `~/.claude`, creates `second-brain.json`; `--enable` adds the hooks and the global checkpoint rule.
- git-crypt lines commented out in `.gitattributes` (with `-text`), gitleaks via pre-commit, minimal Obsidian config, MIT license.
- Tested in a scratch vault: routing (personal/work), the three hooks, lint, invalid hook input (always exits 0). Fixes: lint ignores links inside code; UTF-8 output on the Windows console.
- Template update flow tested: fixes reached the personal vault through `git pull template main` without conflicts.
- Translated to English (folders, frontmatter keys, skills, script, docs). Note language is set per vault in `personal-rules.md`.

- Published at `github.com/thiagofmiranda/second-brain-vault-template` (public, MIT). Full history scanned with gitleaks: no leaks.

- Skills renamed with a `brain-` prefix (`/brain-start`, `/brain-resume`, `/brain-end`, `/brain-inbox`, `/brain-lint`): `/resume` collided with the built-in Claude Code command.

**Next step**: phase 2 (brain-core, in `second-brain-infra`).
