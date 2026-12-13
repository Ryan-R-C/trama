# Progresso da execução

Estado do plano de execução (`_trama_dev/docs/roadmap.md`) por fase. Este arquivo é a memória entre sessões e máquinas (RN-201): leia-o antes de começar uma tarefa e atualize-o no fim de cada uma.

Atualizado em 13/12/2026.

## Fase 0 · Fundação

| Tarefa | Branch | PR | Estado |
|---|---|---|---|
| T-01 Esqueleto do repositório | `t-01-skeleton` | Ryan-R-C/trama#1 | Mesclado na `main` |
| T-02 Regras para agentes | `t-02-agent-rules` | Ryan-R-C/trama#2 | Mesclado na `main` (via `t-01-skeleton`) |
| T-03 Permissões e sandbox | `t-03-permissions` | Ryan-R-C/trama#3 | PR aberto, base `main`; falta o teste manual abaixo |
| T-04 Checagens locais | `t-04-local-checks` | — | Commit `800dad9`; falta PR (base `t-03-permissions`, ou `main` depois da T-03) |
| T-05 CI e proteção da main | — | — | Não iniciada: próxima tarefa |

### Decisões tomadas fora do roadmap

- O pacote fica em `tools/trama/` e os testes em `_trama_dev/tests/` (RN-206); todos os comandos rodam da raiz com `--project tools/trama`.
- Skills e `AGENTS.md` em inglês (RN-105), apesar de a linha da T-02 no roadmap dizer português.
- O mapa de pastas do `AGENTS.md` é o do scaffold; `runner/`, `evals/` e `stacks/` ficam fora (RN-206, RN-103).
- O `AGENTS.md` só lista comandos que já funcionam; cada tarefa que criar um comando o acrescenta.
- `.claude/settings.json`: o roadmap dizia `uv run trama *`, mas as skills chamam `uv run --project tools/trama trama …`; as regras seguem a segunda forma. `failIfUnavailable: true` e `strictAllowlist: true` no sandbox; GitHub com `github.com`, `api.github.com` e `*.githubusercontent.com`.
- O `Makefile` serve só para desenvolver a Trama. `make check` aparece só em `_trama_dev/CLAUDE.md`, não no `AGENTS.md` nem no `CLAUDE.md` da raiz.
- O ruff só olha arquivos `.py` (a versão 0.17 formataria os exemplos de código dentro dos `.md`).
- O mypy strict cobre também `_trama_dev/tests`. O gitleaks varre o histórico do git.

### Pendências

- **T-03, teste manual numa máquina local** (na nuvem não dá para verificar):
  1. Pedir ao Claude um `git push`: tem de aparecer a confirmação. Numa sessão na nuvem o push rodou sem confirmação, mesmo com o `settings.json` presente no início da sessão.
  2. Criar um `.env` falso e pedir ao Claude para lê-lo: tem de ser negado. O `.env.example` tem de abrir.
  3. `/sandbox` e `/status` sem "Sandbox not running"; acesso a domínio fora da lista tem de falhar. Isso também mostra se o `.claude/settings.json` compartilhado liga o sandbox; se não ligar, a RN-707 precisa de outro caminho, com mudança na especificação primeiro.
- **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia, e a RN-904 não diz se o `trama-init` os apaga, troca ou mantém. Decidir antes da tarefa do `trama-init`, mudando a especificação primeiro.
- **PRs empilhados:** o da T-04 depende do da T-03. Depois de mesclar um PR, mudar a base do seguinte para a `main`.

### Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o alvo `secrets` do `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
- Uma vez por clone: `uv run --project tools/trama pre-commit install`.

### Próxima tarefa: T-05

`.github/workflows/check.yml` com um job em `pull_request` e em `push` na `main` que instala uv e gitleaks e roda `make check`; depois, proteção da `main` exigindo PR e esse job verde. A proteção é configuração do GitHub, não arquivo: mostrar o plano e pedir confirmação antes de mudá-la.

## Fases 1 a 4

Não iniciadas. Tarefas, arquivos e critérios estão no roadmap.
