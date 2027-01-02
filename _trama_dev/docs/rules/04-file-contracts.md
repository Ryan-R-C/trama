## 4. File contracts

**RN-201 — Files are the flow's memory.** Skills, hooks, CLI and runner MUST NOT depend on a conversation's history. Everything that one stage passes to another MUST be in a file in the scaffold.

**RN-202 — Validation.** Every contract file MUST pass `trama validate`. The scaffold's pre-commit MUST run that validation.

**RN-203 — Normalization for the hash.** The hash is the SHA-256 of the content in UTF-8, with LF line endings, no trailing spaces on lines and exactly one newline at the end of the file. For `SPEC`, the hash is of the set of files in `docs/spec/` in alphabetical order, each one preceded by its path.

**RN-204 — IDs.** Plan: `NNN`, three digits, sequential in the scaffold. Task: `T-NNN-k`. Project RN: `RN-NNN`, sequential in the scaffold. ADR: `NNNN`. The task's branch in the app: `t-NNN-k-<slug>`.

**RN-205 — Fixed file names.** The names of generated files are fixed and in English, so the code can find them; the content follows `DOCS_LANGUAGE`. Spec: `docs/spec/00-briefing.md`, `01-goals.md`, `02-rules.md`, `03-out-of-scope.md` and, in an adoption, `00-current-state.md`. Reviews: `docs/reviews/<T-NNN-k>.md`. Guided tests: `docs/guided-tests/<T-NNN-k>.md`. Memory: `docs/memory.md`.

**RN-206 — Trama's own documentation.** In the base repository, Trama's rules, roadmap and development instructions live in `_trama_dev/`, because the root's `docs/`, `AGENTS.md` and `CLAUDE.md` are copied to every scaffold and speak to people who use Trama.

Minimum contracts (the pydantic models in `tools/trama/` are the source of truth; the JSON Schemas are generated from them):

```text
Approval  (.trama/approvals/<kind>-<id>-<yyyymmddThhmmss>.json)
  version: 1
  kind: SPEC | PLAN | PR
  document: str            # path relative to the scaffold, or "app#<PR number>"
  sha256: str
  approved_by: str         # "Name <email>" from git config, or the GitHub login
  approved_at: datetime    # with time zone
  source: LOCAL | GITHUB_LABEL | RUNNER
  event_id: str | null     # id of the label event, required when source = GITHUB_LABEL
  scope: {task_id: [glob]} | null   # only in PLAN (RN-510)
  notes: str | null

Board  (.trama/board.json)
  version: 1
  cards: [Card]
Card
  id: str                  # T-NNN-k
  title: str
  column: Ideas | Spec | Plan | Approved | In Progress | Review | Done
  plan: str | null
  rules: [str]             # project RNs
  branch: str | null
  pr: str | null
  kind: TASK | DEBT | GUIDED_TEST_FAILURE
  updated_at: datetime

Plan  (docs/plans/NNN-slug.md, YAML frontmatter + a body of up to one page)
  id: str
  title: str
  spec_sha256: str
  rules: [str]
  tasks: [Task]
  risks: [str]
Task
  id: str                  # T-NNN-k
  title: str
  layer: str               # a layer of the app's contract
  priority: HIGH | MEDIUM | LOW
  files: [glob]            # relative to app/
  acceptance: [str]
  tests: [str]             # one test name per cited RN

Config  (.trama/config.toml)
  [trama]   version, mode = NEW_PRODUCT | ADOPTION, docs_language
  [app]     path = "app", check_command | [[app.check]] {run = [str], cwd}, code_paths = [glob]
  [layers]  contract = path of the contract in the app, order = [str]
  [tools]   enabled = ["claude-code", ...]
  [ci]      mode = WARN | BLOCK, warn_since = date
  [params]  values from section 13 that the project changed
```
