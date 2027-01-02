# Trama Command Map

How every command and skill relates, in delivery order. The skills come from the Claude Code plugin `trama-agent` and show up as `/trama-agent:<skill>`. Nothing becomes code before the three human gates.

The skills call the installed CLI, `trama …`. Install it once per machine with `uv tool install --force "git+https://github.com/Ryan-R-C/trama#subdirectory=tools/trama"` (in the Trama repository, `make install-cli`).

## The delivery pipeline

| Step | Skill (agent runs it) | CLI command (this repo) | Artifacts produced | Stops at |
|---|---|---|---|---|
| 1. Interview | `trama-agent:interview` | — | `docs/spec/00-briefing.md`, `01-objectives.md` | — |
| 2. Rules | `trama-agent:rules` | `trama validate spec <file>` | `docs/spec/02-rules.md` (RN-NNN + expected tests) | — |
| 3. Architecture | `trama-agent:architecture` | — | `docs/adr/*.md` | — |
| **Gate 1** | — | `trama approve spec <doc>` | `.trama/approvals/spec-<doc>-<date>.json` | **human** |
| 4. Plan | `trama-agent:plan` | `trama plan`, `trama board` | `docs/plans/*.md`, `.trama/board.json` | — |
| **Gate 2** | — | `trama approve plan <doc>` | `.trama/approvals/plan-<doc>-<date>.json` | **human** |
| 5. Implement | `trama-agent:implement` | `trama task show`, `trama board move` | app code, one branch per task, tests first | — |
| 6. Review | `trama-agent:review` | `trama review diff <task>`, `trama review check <task>` | `docs/reviews/<task>.md` | — |
| 7. Publish | — | `gh pr create` | pull request | — |
| **Gate 3** | — | `trama approve pr <doc>` | `.trama/approvals/pr-<doc>-<date>.json` | **human** |
| 8. Merge | — | `gh pr merge` (human) | — | — |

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
    IMP --> REV[trama-agent:review<br/>review diff / review check]
    REV --> PR[gh pr create]
    PR --> G3{{Gate 3: trama approve pr}}
    G3 --> M[human merges]
```

## Orchestration — running the pipeline without manual triggering

Three mechanisms, in order of autonomy:

1. **`trama-agent:orchestrate` skill** (at the root of a Trama project, the entry skill `trama-agent:using-trama` loads at session start and picks the skill for the current stage) — one trigger runs the whole chain: it invokes each skill in order, checks approval state with `trama approvals status`, and halts at each of the three gates. After the human runs `trama approve <gate>`, the next trigger resumes from where it stopped.
2. **`trama init --briefing <file>`** — creates a greenfield scaffold: copies the briefing unchanged to `docs/spec/00-briefing.md`, creates the board and declares the Trama plugin in `.claude/settings.json`, keeping what the file already has. The spec and the plan then come from `trama-agent:interview`, `trama-agent:rules` and `trama-agent:plan`.
3. **`trama agent multi --skill trama-<name>`** — spawns parallel Hermes agents loaded with one skill for bulk work (e.g., implementing several independent tasks at once); `trama agent wait` blocks until they finish.

By design the pipeline is not fully hands-off: the three gates exist so a human types every approval (RN-503). Everything between gates is autonomous.

## Asking about the project

`trama-agent:explain <question>` answers from the project's files (spec, ADRs, plans, reviews, memory and `app/`) and cites the `RN-NNN`, the `ADR NNNN` and the `path:line` behind each claim. It says what is not recorded instead of guessing. It runs in a forked read-only subagent (`Explore`), so the search stays out of the main conversation, and it changes no file. It is not a step of the pipeline.

## Command reference

Available on `main` today:

| Command | Purpose |
|---|---|
| `trama init` | Create a product scaffold from a briefing |
| `trama plan new --spec <file>` | Generate a plan in `docs/plans/` from a spec |
| `trama review diff/check/show <task-id>` | Diff for the reviewers, publish gate, report |
| `trama approve spec\|plan\|pr <doc>` | Record a human approval (RN-503), typed by the human in their own terminal |
| `trama approvals status spec\|plan\|pr` | Show approval state (source for skills) |
| `trama scope check --staged\|--base <ref>` | Refuse app changes outside the branch's task (RN-708) |
| `trama verify-approvals` | Check that each approval still matches its document's hash and was not committed by a bot |
| `trama spec check [--index <file>]` | Adoption in place: fail when a rule source in the rules index (`docs/spec/02-rules.md`) changed and the index still has its old hash |
| `trama spec sync [--index <file>]` | Adoption in place: write the current hash of each source (`file` or `file#Heading`) into the rules index |
| `trama doctor [--root <dir>]` | Check what the project needs for Trama to work: the Stop check, the adoption mode, the plugin declaration and ref, project hooks that repeat a plugin guard, the rules index |
| `trama board init/add/show/move` | Kanban board — only moves through here |
| `trama validate spec\|approval\|board\|plan <file>...` | Validate spec, approval, board or plan documents |
| `trama gen-schemas` | Regenerate JSON Schemas of the contracts |
| `trama task show/list` | Inspect tasks and their status |
| `trama implement status` | Status of every task in a plan |
| `trama agent skills/spawn/multi/worktree/wait` | Spawn and manage Hermes agents |

### `trama scope check --staged | --base <ref> [--branch <name>] [--project <scaffold>]`

The portable form of the scope guard: it works with any tool, as a pre-commit of the app. It reads the app's index (from the scaffold's root, `app/`), takes the task from the app's branch (`t-NNN-k-<slug>`) and allows only the task's `files` in its latest plan approval whose plan is unchanged. Deletions and both sides of a rename count. During a merge of `main` into a task branch, the check rejects the files `main` brings in (it fails closed). Run it in the app, a linked worktree of it or the scaffold; any other repository is refused. Paths in the plan may be relative to `app/` or start with `app/`. `--project` defaults to the nearest folder above the current one with `.trama/`.

It exits 0 when every staged file is in scope or nothing is staged, and 1 otherwise, also when it cannot read the branch, the approvals or the plan. Without `--staged` or `--base` it exits 2. To run it on every app commit, copy `templates/app-pre-commit-config.yaml` to `app/.pre-commit-config.yaml` (if the app already has one, add the template's `repos` entries to it), commit it in the app and run `pre-commit install` in `app/`. A clean `git merge` runs no pre-commit, so it is not checked by the pre-commit; no CI workflow runs the check yet (`--base` is its CI form).

`--base <ref>` is the CI form, where there is a detached HEAD and nothing staged. It checks what the app's commits change from the merge base with `<ref>` to `HEAD` (`git diff <ref>...HEAD`): only committed changes count, not the index, the working tree or untracked files, and files that `main` brings in are not counted (with more than one merge base, after criss-cross merges, git takes one, and some of `main`'s files may then be refused). The task comes from `--branch <name>`, or else from the app's branch; no environment variable is read for it. In CI: `trama scope check --base refs/remotes/origin/main --branch "$GITHUB_HEAD_REF"`, with the full history (`fetch-depth: 0`); pass the branch as an env variable, never by expanding `${{ github.head_ref }}` inside `run:`, where the branch name would be read as shell code. Name the base in full (`refs/remotes/origin/main`): a tag called `origin/main` would otherwise win over the remote branch. The exit codes are those of `--staged`, and 1 also covers an unknown `<ref>` or no merge base. Passing both modes, neither, or `--branch` with `--staged` exits 2.

### Pre-commit of the scaffold

`templates/pre-commit-config.yaml`, copied to the scaffold's root as `.pre-commit-config.yaml` (or merged into an existing one) and enabled with `pre-commit install`, runs gitleaks and validates the staged approvals, board and plans with `trama validate` (RN-708, RN-202). The spec is not validated yet.

Commands still in review are in the [open pull requests](https://github.com/Ryan-R-C/trama/pulls); `trama --help` lists what exists in the installed version.
