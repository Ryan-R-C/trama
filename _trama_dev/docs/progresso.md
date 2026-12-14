### Pendências

- **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia, e a RN-904 não diz se o `trama-init` os apaga, troca ou mantém. Decidir antes da tarefa do `trama-init`, mudando a especificação primeiro.

### Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o alvo `secrets` do `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
- Uma vez por clone: `uv run --project tools/trama pre-commit install`.

### Próxima tarefa: T-07

Templates de especificação (briefing, objectives, rules, plan, adr, pr).
- `_trama_dev/templates/briefing.md`, `objectives.md`, `rules.md`, `plan.md`, `adr.md`, `pr.md` criados.
- `.github/pull_template.md` criado para fluxo de PR.
- Pendentes: validações customizadas nos contratos (T-08 em diante) e implementação dos skills `trama-entrevista`, `trama-regras`, `trama-arquitetura`.

**Workflow criado:** `.github/workflows/check.yml` na branch `t-05-ci-workflow`.
