### Pendências

- **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia, e a RN-904 não diz se o `trama-init` os apaga, troca ou mantém. Decidir antes da tarefa do `trama-init`, mudando a especificação primeiro.

### Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o alvo `secrets` do `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
- Uma vez por clone: `uv run --project tools/trama pre-commit install`.

### Próxima tarefa: T-12

Skill `trama-aprovar` (fluxo de aprovação + verificação de RN).
- `src/trama/skills/trama-aprovar/SKILL.md` a criar.
- Integração com contratos Pydantic (T-06) e templates (T-07, T-11).
- Fluxo: `trama validate` → `trama plan` → aprovação humana → `trama approve`.
- Gerenciar status de aprovação via `.claude/settings.json` e permissoes de sandbox.
- Pendentes: skill `trama-quadro` (T-13).

**Workflow criado:** `.github/workflows/check.yml` na branch `t-05-ci-workflow`.
