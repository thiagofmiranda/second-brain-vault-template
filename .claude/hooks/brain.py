#!/usr/bin/env python3
"""Second brain: hooks e utilitários para o Claude Code.

Subcomandos:
  session-start   hook SessionStart: injeta o último checkpoint do projeto do diretório atual
  pre-compact     hook PreCompact: registra o estado do repositório antes de compactar o contexto
  session-end     hook SessionEnd: registra o fim da sessão
  onde [dir]      mostra (JSON) o vault, o projeto, a nota e o checkpoint de um diretório
  lint [vault]    revisão mecânica do vault (links quebrados, órfãs, frontmatter, índice)

Configuração: ~/.claude/second-brain.json (modelo em .claude/second-brain.example.json),
ou o caminho na variável SECOND_BRAIN_CONFIG.

Os hooks nunca bloqueiam o Claude Code: erros são ignorados e o código de saída é sempre 0.
Só usa a biblioteca padrão do Python (3.9+).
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
DIAS_DESATUALIZADA = 180
PASTAS_IGNORADAS = {".obsidian", ".claude", ".git", ".trash", "templates", "node_modules", "docs", "scripts"}
ARQUIVOS_IGNORADOS = {"README.md", "CLAUDE.md", "LICENSE.md"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- utilitários

def expandir(p: str | Path) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(str(p)))).resolve()


def dentro(filho: Path, pai: Path) -> bool:
    f = os.path.normcase(str(filho))
    p = os.path.normcase(str(pai)).rstrip("\\/")
    return f == p or f.startswith(p + os.sep)


def slug(nome: str) -> str:
    s = re.sub(r"[^\w.-]+", "-", nome.strip().lower()).strip("-")
    return s or "sem-nome"


def git(args: list[str], cwd: str | Path) -> str:
    try:
        r = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15,
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def carregar_config() -> dict | None:
    if not CONFIG.exists():
        return None
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def localizar(cwd: str | Path, cfg: dict) -> dict:
    """Descobre qual vault e qual projeto valem para um diretório."""
    cwd = expandir(cwd)
    vaults = {nome: expandir(c) for nome, c in cfg.get("vaults", {}).items()}

    for nome, caminho in vaults.items():
        if dentro(cwd, caminho):
            return {"vault_nome": nome, "vault": str(caminho), "projeto": None, "dentro_do_vault": True}

    raiz = git(["rev-parse", "--show-toplevel"], cwd)
    pasta = expandir(raiz) if raiz else cwd

    nome_vault, tamanho = cfg.get("padrao", "pessoal"), -1
    for rota in cfg.get("rotas", []):
        prefixo = expandir(rota["prefixo"])
        if dentro(cwd, prefixo) and len(str(prefixo)) > tamanho:
            nome_vault, tamanho = rota["vault"], len(str(prefixo))

    vault = vaults.get(nome_vault)
    projeto = slug(pasta.name)
    info: dict = {
        "vault_nome": nome_vault,
        "vault": str(vault) if vault else None,
        "projeto": projeto,
        "repo": str(pasta),
        "dentro_do_vault": False,
    }
    if vault:
        nota = vault / "wiki" / "projetos" / f"{projeto}.md"
        ckpt = vault / "sessoes" / projeto / "checkpoint.md"
        info.update(
            nota=str(nota), nota_existe=nota.exists(),
            checkpoint=str(ckpt), checkpoint_existe=ckpt.exists(),
            registro=str(ckpt.with_name("registro.md")),
        )
    return info


def projeto_ligado(info: dict) -> bool:
    """Só projetos com nota ou checkpoint no vault recebem contexto e registro."""
    return bool(info.get("vault")) and not info.get("dentro_do_vault") and bool(
        info.get("nota_existe") or info.get("checkpoint_existe")
    )


# ---------------------------------------------------------------- hooks

def hook_session_start(entrada: dict, cfg: dict) -> None:
    info = localizar(entrada.get("cwd") or os.getcwd(), cfg)
    if not projeto_ligado(info):
        return
    linhas = [f"[second brain] Projeto '{info['projeto']}' (vault {info['vault_nome']}: {info['vault']})"]
    if info["nota_existe"]:
        linhas.append(f"Nota do projeto: {info['nota']}")
    if info["checkpoint_existe"]:
        texto = Path(info["checkpoint"]).read_text(encoding="utf-8").strip()
        if len(texto) > MAX_CHECKPOINT_CHARS:
            texto = texto[:MAX_CHECKPOINT_CHARS] + "\n[... truncado; leia o arquivo inteiro se precisar]"
        linhas += [f"Último checkpoint ({info['checkpoint']}):", texto]
    else:
        linhas.append("Ainda não há checkpoint deste projeto; use /fim ao encerrar para criar um.")
    linhas.append(
        "Depois de cada marco (decisão, tarefa concluída, descoberta), atualize esse checkpoint "
        "com poucas linhas: feito, pendente, próximo passo."
    )
    print("\n".join(linhas))


def _cabecalho_registro(projeto: str) -> str:
    hoje = dt.date.today().isoformat()
    return (
        "---\n"
        f"title: \"Registro de sessões: {projeto}\"\n"
        "description: Linhas automáticas dos hooks (compactação e fim de sessão); o resumo está no checkpoint\n"
        "tipo: sessao\n"
        "tags: [registro]\n"
        "status: ativo\n"
        f"created: {hoje}\n"
        f"updated: {hoje}\n"
        "---\n"
        f"# Registro de sessões: {projeto}\n\n"
        "Gerado pelos hooks do Claude Code. Não edite à mão.\n\n"
    )


def _registrar(entrada: dict, cfg: dict, evento: str) -> None:
    info = localizar(entrada.get("cwd") or os.getcwd(), cfg)
    if not projeto_ligado(info):
        return
    repo = info["repo"]
    branch = git(["rev-parse", "--abbrev-ref", "HEAD"], repo) or "-"
    ultimo = git(["log", "-1", "--format=%h %s"], repo) or "-"
    alteracoes = git(["diff", "--shortstat", "HEAD"], repo) or "sem alterações pendentes"
    detalhe = entrada.get("trigger") or entrada.get("reason") or ""
    sessao = (entrada.get("session_id") or "-")[:8]
    agora = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    linha = (
        f"- {agora} · {evento}{f' ({detalhe})' if detalhe else ''} · sessão {sessao} · "
        f"branch {branch} · último commit: {ultimo} · {alteracoes}\n"
    )

    registro = Path(info["registro"])
    registro.parent.mkdir(parents=True, exist_ok=True)
    if not registro.exists():
        registro.write_text(_cabecalho_registro(info["projeto"]), encoding="utf-8", newline="\n")
    with registro.open("a", encoding="utf-8", newline="\n") as f:
        f.write(linha)

    vault = info["vault"]
    if cfg.get("auto_commit", True) and git(["rev-parse", "--git-dir"], vault):
        rel = registro.relative_to(Path(vault)).as_posix()
        git(["add", "--", rel], vault)
        git(["commit", "-q", "-m", f"registro({info['projeto']}): {evento}", "--", rel], vault)


def hook_pre_compact(entrada: dict, cfg: dict) -> None:
    _registrar(entrada, cfg, "PreCompact")


def hook_session_end(entrada: dict, cfg: dict) -> None:
    _registrar(entrada, cfg, "SessionEnd")


HOOKS = {
    "session-start": hook_session_start,
    "pre-compact": hook_pre_compact,
    "session-end": hook_session_end,
}


# ---------------------------------------------------------------- lint

def _frontmatter(texto: str) -> dict:
    """Leitor mínimo de frontmatter YAML (chave: valor, listas [a, b] e '- item')."""
    if not texto.startswith("---"):
        return {}
    fim = texto.find("\n---", 3)
    if fim == -1:
        return {}
    dados: dict = {}
    chave = None
    for linha in texto[3:fim].splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        m = re.match(r"^([\w-]+):\s*(.*)$", linha)
        if m:
            chave, valor = m.group(1), m.group(2).split(" #")[0].strip()
            if valor.startswith("[") and valor.endswith("]"):
                dados[chave] = [v.strip().strip("\"'") for v in valor[1:-1].split(",") if v.strip()]
            else:
                dados[chave] = valor.strip("\"'")
        elif chave and linha.strip().startswith("- "):
            atual = dados.get(chave)
            lista = atual if isinstance(atual, list) else []
            lista.append(linha.strip()[2:].strip().strip("\"'"))
            dados[chave] = lista
    return dados


LINK = re.compile(r"!?\[\[([^\]\|#\^]+)")
CODIGO = re.compile(r"```.*?```|`[^`\n]*`", re.S)


def lint(vault: Path) -> str:
    notas: dict[str, tuple[dict, str]] = {}
    for p in sorted(vault.rglob("*.md")):
        rel = p.relative_to(vault).as_posix()
        if rel.split("/")[0] in PASTAS_IGNORADAS or rel in ARQUIVOS_IGNORADOS:
            continue
        texto = p.read_text(encoding="utf-8", errors="replace")
        notas[rel] = (_frontmatter(texto), texto)

    nomes: dict[str, str] = {}
    for rel, (fm, _) in notas.items():
        nomes.setdefault(rel[:-3].lower(), rel)
        nomes.setdefault(Path(rel).stem.lower(), rel)
        aliases = fm.get("aliases") or []
        for a in aliases if isinstance(aliases, list) else [aliases]:
            if a:
                nomes.setdefault(a.lower(), rel)

    quebrados, entrada = [], {rel: set() for rel in notas}
    for rel, (_, texto) in notas.items():
        for alvo in LINK.findall(CODIGO.sub("", texto)):
            alvo = alvo.strip()
            if not alvo or (Path(alvo).suffix and Path(alvo).suffix.lower() != ".md"):
                continue  # anexos (imagens, PDFs)
            chave = alvo[:-3].lower() if alvo.lower().endswith(".md") else alvo.lower()
            destino = nomes.get(chave) or nomes.get(Path(chave).name)
            if destino is None:
                quebrados.append(f"{rel} → [[{alvo}]]")
            elif destino != rel:
                entrada[destino].add(rel)

    wiki = [rel for rel in notas if rel.startswith("wiki/")]
    orfas = [rel for rel in wiki if not entrada[rel]]

    def catalogo(origem: str) -> bool:
        return origem == "index.md" or origem.startswith(("wiki/areas/", "wiki/projetos/"))

    fora_indice = [rel for rel in wiki if entrada[rel] and not any(catalogo(o) for o in entrada[rel])]

    incompletas = []
    for rel in wiki:
        fm = notas[rel][0]
        faltam = [c for c in ("title", "description", "tipo", "updated") if not fm.get(c)]
        if faltam:
            incompletas.append(f"{rel} (falta: {', '.join(faltam)})")

    titulos: dict[str, list[str]] = {}
    for rel in wiki:
        titulo = (notas[rel][0].get("title") or Path(rel).stem).lower()
        titulos.setdefault(titulo, []).append(rel)
    duplicadas = [" = ".join(v) for v in titulos.values() if len(v) > 1]

    limite = dt.date.today() - dt.timedelta(days=DIAS_DESATUALIZADA)
    paradas = []
    for rel in wiki:
        fm = notas[rel][0]
        try:
            atualizada = dt.date.fromisoformat(str(fm.get("updated", ""))[:10])
        except ValueError:
            continue
        if fm.get("status", "ativo") == "ativo" and atualizada < limite:
            paradas.append(f"{rel} ({atualizada})")

    inbox_dir = vault / "raw" / "inbox"
    inbox = sorted(p.name for p in inbox_dir.iterdir() if p.name != ".gitkeep") if inbox_dir.exists() else []

    def secao(titulo: str, itens: list[str], maximo: int = 20) -> str:
        if not itens:
            return f"## {titulo}: nenhum\n"
        corpo = "\n".join(f"- {i}" for i in itens[:maximo])
        extra = f"\n- (+{len(itens) - maximo})" if len(itens) > maximo else ""
        return f"## {titulo}: {len(itens)}\n{corpo}{extra}\n"

    partes = [
        f"# Lint do vault ({len(notas)} notas, {len(wiki)} na wiki)\n",
        secao("Links quebrados", quebrados),
        secao("Notas órfãs (ninguém linka)", orfas),
        secao("Fora do índice e de áreas/projetos", fora_indice),
        secao("Frontmatter incompleto", incompletas),
        secao("Títulos duplicados", duplicadas),
        secao(f"Paradas há mais de {DIAS_DESATUALIZADA} dias", paradas),
        secao("Itens no inbox", inbox),
    ]
    return "\n".join(partes)


# ---------------------------------------------------------------- main

def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""

    if cmd in HOOKS:
        try:
            bruto = sys.stdin.read() if not sys.stdin.isatty() else ""
            entrada = json.loads(bruto) if bruto.strip() else {}
        except Exception:
            entrada = {}
        try:
            cfg = carregar_config()
            if cfg:
                HOOKS[cmd](entrada, cfg)
        except Exception as e:  # nunca bloquear o Claude Code
            print(f"[second brain] hook {cmd} ignorado: {e}", file=sys.stderr)
        return 0

    if cmd == "onde":
        cfg = carregar_config()
        if not cfg:
            print(json.dumps({"erro": f"configuração não encontrada em {CONFIG}"}, ensure_ascii=False))
            return 1
        alvo = sys.argv[2] if len(sys.argv) > 2 else os.getcwd()
        print(json.dumps(localizar(alvo, cfg), ensure_ascii=False, indent=2))
        return 0

    if cmd == "lint":
        if len(sys.argv) > 2:
            vault = expandir(sys.argv[2])
        else:
            cfg = carregar_config() or {}
            info = localizar(os.getcwd(), cfg) if cfg else {}
            vault = Path(info.get("vault") or os.getcwd())
        print(lint(vault))
        return 0

    print(__doc__)
    return 0 if cmd in ("", "-h", "--help", "ajuda") else 1


if __name__ == "__main__":
    sys.exit(main())
