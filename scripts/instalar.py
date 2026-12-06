#!/usr/bin/env python3
"""Instala as skills e o script do second brain no Claude Code do usuário.

Rode a partir do vault (o repositório onde está este script):

  python scripts/instalar.py --vault pessoal
      Copia as skills para ~/.claude/skills/, o brain.py para ~/.claude/second-brain/
      e cria ~/.claude/second-brain.json apontando o vault "pessoal" para esta pasta.

  python scripts/instalar.py --vault pessoal --ativar
      Também liga os hooks (SessionStart, PreCompact, SessionEnd) em ~/.claude/settings.json
      (com backup) e adiciona a regra de checkpoint contínuo em ~/.claude/CLAUDE.md.

É idempotente: rodar de novo atualiza as cópias sem duplicar hooks.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CLAUDE = Path.home() / ".claude"
DESTINO_SCRIPT = CLAUDE / "second-brain" / "brain.py"
CONFIG = CLAUDE / "second-brain.json"
MARCA_INICIO = "<!-- second-brain:inicio -->"
MARCA_FIM = "<!-- second-brain:fim -->"
EVENTOS = {"SessionStart": "session-start", "PreCompact": "pre-compact", "SessionEnd": "session-end"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def copiar_skills() -> list[str]:
    copiadas = []
    for pasta in sorted((RAIZ / ".claude" / "skills").iterdir()):
        if (pasta / "SKILL.md").exists():
            shutil.copytree(pasta, CLAUDE / "skills" / pasta.name, dirs_exist_ok=True)
            copiadas.append(pasta.name)
    return copiadas


def copiar_script() -> None:
    DESTINO_SCRIPT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RAIZ / ".claude" / "hooks" / "brain.py", DESTINO_SCRIPT)


def configurar(nome_vault: str) -> str:
    if CONFIG.exists():
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    else:
        cfg = json.loads((RAIZ / ".claude" / "second-brain.example.json").read_text(encoding="utf-8"))
        cfg["vaults"] = {}
    atual = cfg.setdefault("vaults", {}).get(nome_vault)
    caminho = RAIZ.as_posix()
    if atual and Path(atual).expanduser().resolve() != RAIZ:
        return f"mantido: o vault '{nome_vault}' já aponta para {atual} (edite {CONFIG} se quiser trocar)"
    cfg["vaults"][nome_vault] = caminho
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"vault '{nome_vault}' → {caminho}"


def comando(sub: str) -> str:
    python = Path(sys.executable).as_posix()
    return f'"{python}" "{DESTINO_SCRIPT.as_posix()}" {sub}'


def ativar_hooks() -> list[str]:
    arquivo = CLAUDE / "settings.json"
    settings = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}
    if arquivo.exists():
        backup = arquivo.with_name(f"settings.json.bak-{dt.datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(arquivo, backup)
    hooks = settings.setdefault("hooks", {})
    adicionados = []
    for evento, sub in EVENTOS.items():
        grupos = hooks.setdefault(evento, [])
        ja_tem = any(
            "second-brain/brain.py" in h.get("command", "")
            for g in grupos for h in g.get("hooks", [])
        )
        if not ja_tem:
            grupos.append({"hooks": [{"type": "command", "command": comando(sub), "timeout": 15}]})
            adicionados.append(evento)
    arquivo.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return adicionados


def ativar_claude_md() -> str:
    bloco = (RAIZ / ".claude" / "CLAUDE.global.md").read_text(encoding="utf-8").strip()
    bloco = f"{MARCA_INICIO}\n{bloco}\n{MARCA_FIM}"
    arquivo = CLAUDE / "CLAUDE.md"
    texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
    if MARCA_INICIO in texto and MARCA_FIM in texto:
        antes, resto = texto.split(MARCA_INICIO, 1)
        depois = resto.split(MARCA_FIM, 1)[1]
        texto, acao = antes + bloco + depois, "atualizado"
    else:
        texto, acao = (texto.rstrip() + "\n\n" if texto.strip() else "") + bloco + "\n", "adicionado"
    arquivo.write_text(texto, encoding="utf-8")
    return acao


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vault", default="pessoal", help="nome deste vault na configuração (pessoal, trabalho...)")
    p.add_argument("--ativar", action="store_true", help="liga os hooks e a regra global de checkpoint")
    args = p.parse_args()

    print(f"skills copiadas para {CLAUDE / 'skills'}: {', '.join(copiar_skills())}")
    copiar_script()
    print(f"script: {DESTINO_SCRIPT}")
    print(f"configuração ({CONFIG}): {configurar(args.vault)}")
    if args.ativar:
        adicionados = ativar_hooks()
        print(f"hooks em ~/.claude/settings.json: {', '.join(adicionados) or 'já estavam ativos'} (backup criado)")
        print(f"regra de checkpoint em ~/.claude/CLAUDE.md: {ativar_claude_md()}")
    else:
        print("hooks não ativados (use --ativar). Modelo: .claude/settings.example.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
