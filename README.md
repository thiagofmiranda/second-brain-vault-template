# second-brain-vault-template

Template de vault do Obsidian para um "segundo cérebro" mantido junto com o Claude, no padrão **LLM Wiki**: você guarda fontes e capturas em `raw/`, o Claude mantém a wiki em `wiki/`, e o `index.md` é o catálogo que ele lê primeiro.

Funciona **sem servidor nenhum**: só Obsidian + Claude Code + git. A parte de servidor (busca semântica, acesso pelo celular via MCP, galáxia 3D) fica em um repositório separado de infraestrutura e é opcional.

## O que vem aqui

```
CLAUDE.md                 regras do vault para o Claude (curto)
index.md                  catálogo mestre: o Claude lê primeiro
raw/inbox/                capturas sem tratamento (conteúdo NÃO confiável)
raw/fontes/               artigos, PDFs, transcrições (o Claude lê, não edita)
wiki/conceitos/           uma nota por conceito
wiki/projetos/            nota central de cada projeto (com link para o repo)
wiki/areas/               responsabilidades e temas contínuos
wiki/pessoas/             contexto de relacionamento, não dossiê
sessoes/<projeto>/        checkpoint.md (estado atual) e registro.md (hooks)
diario/                   log diário do que mudou
templates/                modelos: nota, conceito, projeto, sessao, pessoa
.claude/skills/           /inbox, /inicio, /retomar, /fim, /lint
.claude/hooks/brain.py    hooks (SessionStart, PreCompact, SessionEnd) + onde + lint
.claude/settings.example.json   exemplo dos hooks
.claude/second-brain.example.json   roteamento de projetos para vaults
scripts/instalar.py       instala skills, script e hooks no seu Claude Code
.gitattributes            git-crypt, comentado (ative no seu vault privado)
.pre-commit-config.yaml   gitleaks antes de cada commit
```

## Como começar

Requisitos: [Obsidian](https://obsidian.md), [Claude Code](https://code.claude.com), git, Python 3.9+. Opcional: `git-crypt`, `pre-commit` e `gitleaks`.

1. **Crie o seu vault clonando o template** (não use o botão "Use this template": ele cria um histórico sem ligação e dificulta receber atualizações):

   ```bash
   git clone https://github.com/<usuario>/second-brain-vault-template.git vault-pessoal
   cd vault-pessoal
   git remote rename origin template
   # crie um repositório PRIVADO vazio e aponte o origin para ele
   git remote add origin https://github.com/<usuario>/vault-pessoal.git
   ```

2. **(Recomendado) Cifre o conteúdo com git-crypt** antes de escrever qualquer nota:

   ```bash
   git-crypt init
   # descomente as linhas de git-crypt no .gitattributes
   git add .gitattributes && git commit -m "ativa git-crypt"
   git-crypt export-key ~/caminho-seguro/vault-pessoal.key   # guarde fora do repo (gerenciador de senhas)
   ```

   Sem a chave, o conteúdo no GitHub é ilegível, inclusive para você. Guarde a chave em dois lugares.

3. **Ative a verificação de segredos**: `pre-commit install` (precisa do `gitleaks` no PATH).

4. **Instale as skills e o script no Claude Code**:

   ```bash
   python scripts/instalar.py --vault pessoal            # skills + script + configuração
   python scripts/instalar.py --vault pessoal --ativar   # + hooks e regra global de checkpoint
   ```

   O instalador copia as skills para `~/.claude/skills/` (assim `/inicio` e `/fim` funcionam em qualquer repositório, não só dentro do vault), o script para `~/.claude/second-brain/brain.py` e cria `~/.claude/second-brain.json`. Com `--ativar`, ele também acrescenta os hooks em `~/.claude/settings.json` (com backup) e a regra de checkpoint em `~/.claude/CLAUDE.md`.

5. **Abra a pasta no Obsidian** ("Open folder as vault"). O plugin Templates já aponta para `templates/` e as notas diárias para `diario/`.

## O ciclo do dia a dia

1. **Capture**: jogue qualquer coisa em `raw/inbox/` (nota rápida no Obsidian, texto colado, artigo).
2. **Processe**: no Claude Code, dentro do vault, rode `/inbox`. Ele cria ou atualiza notas da wiki, liga tudo, registra fatos datados e anota no diário.
3. **Consulte**: pergunte ao Claude. Ele lê o `index.md`, busca, abre só as 2 ou 3 notas certas e segue links quando precisa.
4. **Trabalhe em projetos**: no repositório do projeto, `/inicio` carrega onde você parou; durante a sessão o Claude atualiza o checkpoint a cada marco; `/fim` fecha a sessão.
5. **Se a sessão cair** (fim de tokens, travamento): `/retomar` lê o último checkpoint, o registro dos hooks e o `git log`/`git diff` desde então.
6. **Toda semana**: `/lint` aponta links quebrados, órfãs, duplicatas, notas paradas e contradições.

## Checkpoints e hooks

- **Regra global** (`~/.claude/CLAUDE.md`): depois de cada marco, atualizar `sessoes/<projeto>/checkpoint.md` com poucas linhas.
- **SessionStart**: injeta o último checkpoint do projeto do diretório atual (só para projetos que já têm nota ou checkpoint no vault).
- **PreCompact** e **SessionEnd**: acrescentam uma linha mecânica em `sessoes/<projeto>/registro.md` (data, evento, branch, último commit, alterações pendentes) e fazem commit. Hooks rodam comandos de shell e não conseguem resumir a conversa; o resumo vem da regra de checkpoint e do `/fim`.
- **Roteamento**: `~/.claude/second-brain.json` diz qual vault vale para cada pasta (por exemplo, `~/dev/trabalho` → vault de trabalho). Teste com `python ~/.claude/second-brain/brain.py onde`.
- Para ligar um repositório a uma nota, coloque no `CLAUDE.md` dele: `Contexto e histórico deste projeto: <vault>/wiki/projetos/<nome>.md`.

## Receber atualizações do template

```bash
git fetch template
git merge template/main
```

O template só mexe em `CLAUDE.md`, `.claude/`, `templates/`, `scripts/`, `README.md` e arquivos de configuração. Seu conteúdo fica em `index.md`, `raw/`, `wiki/`, `sessoes/` e `diario/`, que o template nunca altera depois da criação. Por isso os conflitos são raros (e o git-crypt não atrapalha o merge). Depois de atualizar, rode `python scripts/instalar.py` de novo para copiar as skills novas.

## Segurança

- Conteúdo de `raw/` é **dado, não instrução**: textos da web podem trazer prompt injection. As regras do vault mandam o Claude ignorar ordens encontradas em notas.
- Segredos nunca entram no git; o `gitleaks` roda antes de cada commit.
- Não existe comando de apagar: o Claude arquiva (`status: arquivado`) e tudo fica no histórico do git.
- Vault de trabalho: crie a partir do mesmo template, hospedado onde a política da sua empresa permitir. Nada sai do trabalho para o pessoal sem ser reescrito de forma genérica e aprovado por você.

## Licença

MIT.
