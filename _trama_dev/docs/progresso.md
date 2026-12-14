### Pendências

- **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia, e a RN-904 não diz se o `trama-init` os apaga, troca ou mantém. Decidir antes da tarefa do `trama-init`, mudando a especificação primeiro.

### Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o alvo `secrets` do `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
- Uma vez por clone: `uv run --project tools/trama pre-commit install`.

### Fase 1b: Hooks e subagentes (semana 4)

Habilidades (T-06 a T-13) implementadas e testadas ✅
- T-06: Contratos em código (Pydantic models + CLI validate) ✅
- T-07: Templates de especificação (briefing, objectives, rules, plan, adr, pr) ✅
- T-08: Skill `trama-entrevista` (geração a partir de gravações) ✅
- T-09: Skill `trama-regras` (validador/extraior de RN de artefatos) ✅
- T-10: Skill `trama-arquitetura` (esqueleto fastapi-mvc + ADRs) ✅
- T-11: Skill `trama-plano` (geração de planos a partir de specs aprovadas) ✅
- T-12: Skill `trama-aprovar` (fluxo de aprovação + verificação de RN) ✅
- T-13: Skill `trama-quadro` (máquina de estados do quadro Kanban) ✅

**Novos itens da Fase 1b:**
- T-14: Skill `trama-hooks` — hooks de validação de edição (.trama/hooks/)
- T-15: Subagentes automatizados para revisão de PRs
- T-16: Integração completa `trama init` do briefing ao esqueleto pronto

**Workflow criado:** `.github/workflows/check.yml` na branch `t-05-ci-workflow`.
