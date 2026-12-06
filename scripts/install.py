#!/usr/bin/env python3
"""Installs the second brain skills and script into the user's Claude Code.

Run it from the vault (the repository that contains this script):

  python scripts/install.py --vault personal
      Copies the skills to ~/.claude/skills/, brain.py to ~/.claude/second-brain/
      and creates ~/.claude/second-brain.json pointing the "personal" vault to this folder.

  python scripts/install.py --vault personal --enable
      Also enables the hooks (SessionStart, PreCompact, SessionEnd) in ~/.claude/settings.json
      (with a backup) and adds the continuous-checkpoint rule to ~/.claude/CLAUDE.md.

Idempotent: running it again refreshes the copies without duplicating hooks.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = Path.home() / ".claude"
SCRIPT_DEST = CLAUDE / "second-brain" / "brain.py"
CONFIG = CLAUDE / "second-brain.json"
MARK_START = "<!-- second-brain:start -->"
MARK_END = "<!-- second-brain:end -->"
EVENTS = {"SessionStart": "session-start", "PreCompact": "pre-compact", "SessionEnd": "session-end"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def copy_skills() -> list[str]:
    copied = []
    for folder in sorted((ROOT / ".claude" / "skills").iterdir()):
        if (folder / "SKILL.md").exists():
            shutil.copytree(folder, CLAUDE / "skills" / folder.name, dirs_exist_ok=True)
            copied.append(folder.name)
    return copied


def copy_script() -> None:
    SCRIPT_DEST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / ".claude" / "hooks" / "brain.py", SCRIPT_DEST)


def configure(vault_name: str) -> str:
    if CONFIG.exists():
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    else:
        cfg = json.loads((ROOT / ".claude" / "second-brain.example.json").read_text(encoding="utf-8"))
        cfg["vaults"] = {}
        cfg["default"] = vault_name
    current = cfg.setdefault("vaults", {}).get(vault_name)
    path = ROOT.as_posix()
    if current and Path(current).expanduser().resolve() != ROOT:
        return f"kept: vault '{vault_name}' already points to {current} (edit {CONFIG} to change it)"
    cfg["vaults"][vault_name] = path
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"vault '{vault_name}' → {path}"


def command(sub: str) -> str:
    python = Path(sys.executable).as_posix()
    return f'"{python}" "{SCRIPT_DEST.as_posix()}" {sub}'


def enable_hooks() -> list[str]:
    path = CLAUDE / "settings.json"
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if path.exists():
        shutil.copy2(path, path.with_name(f"settings.json.bak-{dt.datetime.now():%Y%m%d-%H%M%S}"))
    hooks = settings.setdefault("hooks", {})
    added = []
    for event, sub in EVENTS.items():
        groups = hooks.setdefault(event, [])
        present = any(
            "second-brain/brain.py" in h.get("command", "")
            for g in groups for h in g.get("hooks", [])
        )
        if not present:
            groups.append({"hooks": [{"type": "command", "command": command(sub), "timeout": 15}]})
            added.append(event)
    path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return added


def enable_claude_md() -> str:
    block = (ROOT / ".claude" / "CLAUDE.global.md").read_text(encoding="utf-8").strip()
    block = f"{MARK_START}\n{block}\n{MARK_END}"
    path = CLAUDE / "CLAUDE.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if MARK_START in text and MARK_END in text:
        before, rest = text.split(MARK_START, 1)
        after = rest.split(MARK_END, 1)[1]
        text, action = before + block + after, "updated"
    else:
        text, action = (text.rstrip() + "\n\n" if text.strip() else "") + block + "\n", "added"
    path.write_text(text, encoding="utf-8")
    return action


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vault", default="personal", help="name of this vault in the configuration (personal, work...)")
    p.add_argument("--enable", action="store_true", help="enable the hooks and the global checkpoint rule")
    args = p.parse_args()

    print(f"skills copied to {CLAUDE / 'skills'}: {', '.join(copy_skills())}")
    copy_script()
    print(f"script: {SCRIPT_DEST}")
    print(f"configuration ({CONFIG}): {configure(args.vault)}")
    if args.enable:
        added = enable_hooks()
        print(f"hooks in ~/.claude/settings.json: {', '.join(added) or 'already enabled'} (backup created)")
        print(f"checkpoint rule in ~/.claude/CLAUDE.md: {enable_claude_md()}")
    else:
        print("hooks not enabled (use --enable). Example: .claude/settings.example.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
