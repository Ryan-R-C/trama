# Trama Command Map

How every command and skill relates, in delivery order. The skills come from the Claude Code plugin `trama-agent` and show up as `/trama-agent:<skill>`. Nothing becomes code before the three human gates.

## The delivery pipeline

| Step | Skill (agent runs it) | CLI command (this repo) | Artifacts produced | Stops at |
|---|---|---|---|---|
| 1. Interview | `trama-agent:interview` | — | `docs/spec/00-briefing.md`, `01-objectives.md` | — |
| 2. Rules | `trama-agent:rules` | `trama validate docs/spec` | `docs/spec/02-rules.md` (RN-NNN + expected tests) | — |
| 3. Architecture | `trama-agent:architecture` | — | `docs/adr/*.md` | — |
| **Gate 1** | — | `trama approve spec` | `.trama/approvals/spec.json` | **human** |
| 4. Plan | `trama-agent:plan` | `trama plan`, `trama board` | `docs/plans/*.md`, `.trama/board.json` | — |
| **Gate 2** | — | `trama approve plan` | `.trama/approvals/plan.json` | **human** |
| 5. Implement | `trama-agent:implement` | `trama implement <task>`, `trama task list` * | app code, one branch per task | — |
| 6. Review | `trama-agent:review` | `trama review run <task>`, `trama review show <task>` * | `docs/reviews/<task>.md` | — |
| 7. Publish | — | `gh pr create` | pull request | — |
| **Gate 3** | — | `trama approve pr` | `.trama/approvals/pr.json` | **human** |
| 8. Merge | — | `gh pr merge` (human) | — | — |

\* commands marked with an asterisk land with open PRs #7–#13 and are not on `main` yet.

## Flow diagram

```mermaid
flowchart TD
    B[Briefing] --> I[trama-agent:interview]
    I --> R[trama-agent:rules]
    R --> A[trama-agent:architecture]
    A --> G1{{Gate 1: trama approve spec}}
    G1 --> P[trama-agent:plan + trama board]
    P --> G2{{Gate 2: trama approve plan}}
    G2 --> IMP[trama-agent:implement<br/>one branch per task]
    IMP --> REV[trama-agent:review<br/>review run / review show]
    REV --> PR[gh pr create]
    PR --> G3{{Gate 3: trama approve pr}}
    G3 --> M[human merges]
```

## Orchestration — running the pipeline without manual triggering

Three mechanisms, in order of autonomy:

1. **`trama-agent:orchestrate` skill** (at the root of a Trama project, the entry skill `trama-agent:using-trama` loads at session start and picks the skill for the current stage) — one trigger runs the whole chain: it invokes each skill in order, checks approval state with `trama approvals status`, and halts at each of the three gates. After the human runs `trama approve <gate>`, the next trigger resumes from where it stopped.
2. **`trama init --briefing <file>`** — one-shot skeleton generator: validates the briefing, generates spec and plan, scaffolds a fastapi-mvc app and creates the board. Use for greenfield products; the orchestrator for everything else.
3. **`trama agent multi --skill trama-<name>`** *(after PRs #7/#12)* — spawns parallel Hermes agents loaded with one skill for bulk work (e.g., implementing several independent tasks at once); `trama agent wait` blocks until they finish.

By design the pipeline is not fully hands-off: the three gates exist so a human types every approval (RN-503). Everything between gates is autonomous.

## Command reference

Available on `main` today:

| Command | Purpose |
|---|---|
| `trama init` | Generate complete project skeleton from a briefing |
| `trama plan` | Task plans (`docs/plans/`) |
| `trama review <task-id>` | Review the diff of a task's branch |
| `trama approve spec\|plan\|pr` | Record a human approval (RN-503) |
| `trama approvals status spec\|plan\|pr` | Show approval state (source for skills) |
| `trama verify-approvals` | Check hashes; commit author is not the requester |
| `trama board` | Kanban board — only moves through here |
| `trama validate` | Validate a spec, approval, board or plan document |
| `trama gen-schemas` | Regenerate JSON Schemas of the contracts |

Landing with open PRs:

| Command | PR | Purpose |
|---|---|---|
| `trama task show/list` | #8, #9 | Inspect tasks and their status |
| `trama implement task/status` | #8 | Scaffold a task's MVC layers |
| `trama review run/show` | #11 | Run a review / show its report |
| `trama agent skills/spawn/multi/worktree/wait` | #7, #12 | Spawn and manage Hermes agents |
| `trama project create/assign/files/list/add-files/generalize` | #9 | Partition chats and files into projects |
