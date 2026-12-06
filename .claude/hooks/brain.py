#!/usr/bin/env python3
"""Second brain: hooks and utilities for Claude Code.

Subcommands:
  session-start   SessionStart hook: injects the latest checkpoint of the current folder's project
  pre-compact     PreCompact hook: logs the repository state before the context is compacted
  session-end     SessionEnd hook: logs the end of the session
  where [dir]     prints (JSON) the vault, project, note and checkpoint that apply to a folder
  lint [vault]    mechanical vault review (broken links, orphans, frontmatter, index)

Configuration: ~/.claude/second-brain.json (example in .claude/second-brain.example.json),
or the path in the SECOND_BRAIN_CONFIG environment variable.

Hooks never block Claude Code: errors are ignored and the exit code is always 0.
Standard library only (Python 3.9+).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CONFIG = Path(os.environ.get("SECOND_BRAIN_CONFIG", str(Path.home() / ".claude" / "second-brain.json")))
MAX_CHECKPOINT_CHARS = 4000
STALE_DAYS = 180
IGNORED_DIRS = {".obsidian", ".claude", ".git", ".trash", "templates", "node_modules", "docs", "scripts"}
IGNORED_FILES = {"README.md", "CLAUDE.md", "LICENSE.md"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- helpers

def expand(p: str | Path) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(str(p)))).resolve()


def is_inside(child: Path, parent: Path) -> bool:
    c = os.path.normcase(str(child))
    p = os.path.normcase(str(parent)).rstrip("\\/")
    return c == p or c.startswith(p + os.sep)


def slug(name: str) -> str:
    s = re.sub(r"[^\w.-]+", "-", name.strip().lower()).strip("-")
    return s or "unnamed"


def git(args: list[str], cwd: str | Path) -> str:
    try:
        r = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15,
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def load_config() -> dict | None:
    if not CONFIG.exists():
        return None
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def locate(cwd: str | Path, cfg: dict) -> dict:
    """Finds which vault and which project apply to a folder."""
    cwd = expand(cwd)
    vaults = {name: expand(path) for name, path in cfg.get("vaults", {}).items()}

    for name, path in vaults.items():
        if is_inside(cwd, path):
            return {"vault_name": name, "vault": str(path), "project": None, "inside_vault": True}

    root = git(["rev-parse", "--show-toplevel"], cwd)
    folder = expand(root) if root else cwd

    vault_name, best = cfg.get("default", "personal"), -1
    for route in cfg.get("routes", []):
        prefix = expand(route["prefix"])
        if is_inside(cwd, prefix) and len(str(prefix)) > best:
            vault_name, best = route["vault"], len(str(prefix))

    vault = vaults.get(vault_name)
    project = slug(folder.name)
    info: dict = {
        "vault_name": vault_name,
        "vault": str(vault) if vault else None,
        "project": project,
        "repo": str(folder),
        "inside_vault": False,
    }
    if vault:
        note = vault / "wiki" / "projects" / f"{project}.md"
        checkpoint = vault / "sessions" / project / "checkpoint.md"
        info.update(
            note=str(note), note_exists=note.exists(),
            checkpoint=str(checkpoint), checkpoint_exists=checkpoint.exists(),
            log=str(checkpoint.with_name("log.md")),
        )
    return info


def is_linked(info: dict) -> bool:
    """Only projects with a note or a checkpoint in the vault get context and logging."""
    return bool(info.get("vault")) and not info.get("inside_vault") and bool(
        info.get("note_exists") or info.get("checkpoint_exists")
    )


# ---------------------------------------------------------------- hooks

def hook_session_start(event: dict, cfg: dict) -> None:
    info = locate(event.get("cwd") or os.getcwd(), cfg)
    if not is_linked(info):
        return
    lines = [f"[second brain] Project '{info['project']}' (vault {info['vault_name']}: {info['vault']})"]
    if info["note_exists"]:
        lines.append(f"Project note: {info['note']}")
    if info["checkpoint_exists"]:
        text = Path(info["checkpoint"]).read_text(encoding="utf-8").strip()
        if len(text) > MAX_CHECKPOINT_CHARS:
            text = text[:MAX_CHECKPOINT_CHARS] + "\n[... truncated; read the whole file if needed]"
        lines += [f"Latest checkpoint ({info['checkpoint']}):", text]
    else:
        lines.append("No checkpoint for this project yet; run /brain-end when wrapping up to create one.")
    lines.append(
        "After each milestone (decision, finished task, discovery), update that checkpoint "
        "in a few lines: done, pending, next step."
    )
    print("\n".join(lines))


def _log_header(project: str) -> str:
    today = dt.date.today().isoformat()
    return (
        "---\n"
        f"title: \"Session log: {project}\"\n"
        "description: Automatic lines from the hooks (compaction and session end); the summary is in the checkpoint\n"
        "type: session\n"
        "tags: [log]\n"
        "status: active\n"
        f"created: {today}\n"
        f"updated: {today}\n"
        "---\n"
        f"# Session log: {project}\n\n"
        "Written by the Claude Code hooks. Do not edit by hand.\n\n"
    )


def _log_event(event: dict, cfg: dict, name: str) -> None:
    info = locate(event.get("cwd") or os.getcwd(), cfg)
    if not is_linked(info):
        return
    repo = info["repo"]
    branch = git(["rev-parse", "--abbrev-ref", "HEAD"], repo) or "-"
    last = git(["log", "-1", "--format=%h %s"], repo) or "-"
    changes = git(["diff", "--shortstat", "HEAD"], repo) or "no pending changes"
    detail = event.get("trigger") or event.get("reason") or ""
    session = (event.get("session_id") or "-")[:8]
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    line = (
        f"- {now} · {name}{f' ({detail})' if detail else ''} · session {session} · "
        f"branch {branch} · last commit: {last} · {changes}\n"
    )

    log = Path(info["log"])
    log.parent.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text(_log_header(info["project"]), encoding="utf-8", newline="\n")
    with log.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line)

    vault = info["vault"]
    if cfg.get("auto_commit", True) and git(["rev-parse", "--git-dir"], vault):
        rel = log.relative_to(Path(vault)).as_posix()
        git(["add", "--", rel], vault)
        git(["commit", "-q", "-m", f"log({info['project']}): {name}", "--", rel], vault)


def hook_pre_compact(event: dict, cfg: dict) -> None:
    _log_event(event, cfg, "PreCompact")


def hook_session_end(event: dict, cfg: dict) -> None:
    _log_event(event, cfg, "SessionEnd")


HOOKS = {
    "session-start": hook_session_start,
    "pre-compact": hook_pre_compact,
    "session-end": hook_session_end,
}


# ---------------------------------------------------------------- lint

def _frontmatter(text: str) -> dict:
    """Minimal YAML frontmatter reader (key: value, [a, b] lists and '- item' lists)."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    data: dict = {}
    key = None
    for line in text[3:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([\w-]+):\s*(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).split(" #")[0].strip()
            if value.startswith("[") and value.endswith("]"):
                data[key] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
            else:
                data[key] = value.strip("\"'")
        elif key and line.strip().startswith("- "):
            current = data.get(key)
            items = current if isinstance(current, list) else []
            items.append(line.strip()[2:].strip().strip("\"'"))
            data[key] = items
    return data


LINK = re.compile(r"!?\[\[([^\]\|#\^]+)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)


def lint(vault: Path) -> str:
    notes: dict[str, tuple[dict, str]] = {}
    for p in sorted(vault.rglob("*.md")):
        rel = p.relative_to(vault).as_posix()
        if rel.split("/")[0] in IGNORED_DIRS or rel in IGNORED_FILES:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        notes[rel] = (_frontmatter(text), text)

    names: dict[str, str] = {}
    for rel, (fm, _) in notes.items():
        names.setdefault(rel[:-3].lower(), rel)
        names.setdefault(Path(rel).stem.lower(), rel)
        aliases = fm.get("aliases") or []
        for a in aliases if isinstance(aliases, list) else [aliases]:
            if a:
                names.setdefault(a.lower(), rel)

    broken, inbound = [], {rel: set() for rel in notes}
    for rel, (_, text) in notes.items():
        for target in LINK.findall(CODE.sub("", text)):
            target = target.strip()
            if not target or (Path(target).suffix and Path(target).suffix.lower() != ".md"):
                continue  # attachments (images, PDFs)
            key = target[:-3].lower() if target.lower().endswith(".md") else target.lower()
            dest = names.get(key) or names.get(Path(key).name)
            if dest is None:
                broken.append(f"{rel} → [[{target}]]")
            elif dest != rel:
                inbound[dest].add(rel)

    wiki = [rel for rel in notes if rel.startswith("wiki/")]
    orphans = [rel for rel in wiki if not inbound[rel]]

    def is_catalog(origin: str) -> bool:
        return origin == "index.md" or origin.startswith(("wiki/areas/", "wiki/projects/"))

    not_indexed = [rel for rel in wiki if inbound[rel] and not any(is_catalog(o) for o in inbound[rel])]

    incomplete = []
    for rel in wiki:
        fm = notes[rel][0]
        missing = [k for k in ("title", "description", "type", "updated") if not fm.get(k)]
        if missing:
            incomplete.append(f"{rel} (missing: {', '.join(missing)})")

    titles: dict[str, list[str]] = {}
    for rel in wiki:
        title = (notes[rel][0].get("title") or Path(rel).stem).lower()
        titles.setdefault(title, []).append(rel)
    duplicates = [" = ".join(v) for v in titles.values() if len(v) > 1]

    limit = dt.date.today() - dt.timedelta(days=STALE_DAYS)
    stale = []
    for rel in wiki:
        fm = notes[rel][0]
        try:
            updated = dt.date.fromisoformat(str(fm.get("updated", ""))[:10])
        except ValueError:
            continue
        if fm.get("status", "active") == "active" and updated < limit:
            stale.append(f"{rel} ({updated})")

    inbox_dir = vault / "raw" / "inbox"
    inbox = sorted(p.name for p in inbox_dir.iterdir() if p.name != ".gitkeep") if inbox_dir.exists() else []

    def section(title: str, items: list[str], maximum: int = 20) -> str:
        if not items:
            return f"## {title}: none\n"
        body = "\n".join(f"- {i}" for i in items[:maximum])
        extra = f"\n- (+{len(items) - maximum})" if len(items) > maximum else ""
        return f"## {title}: {len(items)}\n{body}{extra}\n"

    parts = [
        f"# Vault lint ({len(notes)} notes, {len(wiki)} in the wiki)\n",
        section("Broken links", broken),
        section("Orphan notes (nothing links to them)", orphans),
        section("Missing from index and areas/projects", not_indexed),
        section("Incomplete frontmatter", incomplete),
        section("Duplicate titles", duplicates),
        section(f"Untouched for more than {STALE_DAYS} days", stale),
        section("Items in the inbox", inbox),
    ]
    return "\n".join(parts)


# ---------------------------------------------------------------- main

def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""

    if cmd in HOOKS:
        try:
            raw = sys.stdin.read() if not sys.stdin.isatty() else ""
            event = json.loads(raw) if raw.strip() else {}
        except Exception:
            event = {}
        try:
            cfg = load_config()
            if cfg:
                HOOKS[cmd](event, cfg)
        except Exception as e:  # never block Claude Code
            print(f"[second brain] hook {cmd} skipped: {e}", file=sys.stderr)
        return 0

    if cmd == "where":
        cfg = load_config()
        if not cfg:
            print(json.dumps({"error": f"configuration not found at {CONFIG}"}))
            return 1
        target = sys.argv[2] if len(sys.argv) > 2 else os.getcwd()
        print(json.dumps(locate(target, cfg), ensure_ascii=False, indent=2))
        return 0

    if cmd == "lint":
        if len(sys.argv) > 2:
            vault = expand(sys.argv[2])
        else:
            cfg = load_config() or {}
            info = locate(os.getcwd(), cfg) if cfg else {}
            vault = Path(info.get("vault") or os.getcwd())
        print(lint(vault))
        return 0

    print(__doc__)
    return 0 if cmd in ("", "-h", "--help", "help") else 1


if __name__ == "__main__":
    sys.exit(main())
