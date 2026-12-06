# Progresso: second-brain-vault-template

## 2026-12-06: Fase 0 concluída e template criado (Fase 1)

**Fase 0**
- Ambiente verificado: git 2.51, gh 2.89 (logado), Python 3.13, uv, node 22, Obsidian.
- Instalados com aprovação: pre-commit 4.7 (`uv tool`), gitleaks 8.30.1 e git-crypt 0.7.0 (winget).
- Nomes dos repositórios confirmados (seção 4 do plano).

**Template**
- Estrutura da seção 5.1, `CLAUDE.md` do vault (5.2), frontmatter padrão nos modelos (5.3).
- Modelos: nota, conceito, projeto, sessao, pessoa.
- Skills `/inbox`, `/inicio`, `/retomar`, `/fim`, `/lint` (5.4).
- `brain.py`: hooks SessionStart (injeta checkpoint), PreCompact e SessionEnd (registro mecânico + commit), `onde` (roteamento) e `lint` (revisão mecânica). Só biblioteca padrão.
- `instalar.py`: copia skills e script para `~/.claude`, cria `second-brain.json`; `--ativar` liga hooks e regra global de checkpoint.
- `.gitattributes` com git-crypt comentado, gitleaks via pre-commit, configuração mínima do Obsidian, MIT.

**Ajustes ao plano (aprovados)**
1. Skills instaladas em `~/.claude/skills/` para funcionarem fora do vault.
2. Hooks fazem só registro mecânico; o resumo vem da regra de checkpoint e do `/fim`.
3. Vault pessoal criado por clone do template (histórico ligado, merge simples).
4. Roteamento por caminho configurável em `~/.claude/second-brain.json`.

**Testes e correções (mesmo dia)**
- `brain.py` testado num vault de rascunho: roteamento (pessoal/trabalho), SessionStart, PreCompact, SessionEnd com commit, lint e entrada inválida (sempre sai com 0).
- Correções: lint ignora links dentro de código; `-text` nas linhas do git-crypt (evita conversão de fim de linha em arquivos cifrados); saída UTF-8 no instalador (console do Windows); texto das skills sem argumento.
- Fluxo de atualização testado: as três correções chegaram ao `vault-pessoal` por `git pull template main` sem conflito.

**Próximo passo**: publicar o template no GitHub (perguntar antes).
