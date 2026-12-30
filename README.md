# Trama

<div align="center">
  <img src="docs/assets/logo.png" alt="TRAMA logo - black and white geometric mask design with TRAMA text" width="300" height="auto">
</div>

![Trama cover: the TRAMA mask logo beside a terminal session that creates a project, adds cards to the board, moves a card to Spec and checks the spec approvals](docs/assets/cover.png)

---

Trama is an open-source base repository of agent skills, subagents, hooks and text templates that takes a conversation or a task description to an approved pull request. Nothing becomes code before three recorded human approvals: the spec, the plan and the pull request.

> **Status:** active. The `trama` CLI and built-in skills are on `main`; `task`, `implement` and `agent` commands land via open PRs #7–#13.

## Overview

Trama provides a scaffolded approach to AI-assisted development with strict governance:

- **Spec** → Human approval gate 1
- **Plan** → Split work into tasks, get approval gate 2  
- **Implement** → One task = one branch = one PR
- **Review** → Architecture + security checks
- **Publish** → Open PR, human merge gate 3

![Trama delivery pipeline: briefing, interview, rules and architecture, then gate 1 (trama approve spec); plan and board, gate 2 (trama approve plan); implement one branch per task, review, pull request, gate 3 (trama approve pr) and a human merge. Each gate records the approval in .trama/approvals/ with the document hash and the author](docs/assets/pipeline.png)

Each product gets two public repositories: the scaffold (process docs, specs, approvals) and the app (code with its own git).

---

## Available Commands

```bash
uv sync --project tools/trama    # Install trama package

# --- On main today ---
trama init --briefing <file>     # Scaffold a product from a briefing
trama plan new --spec <file>     # Generate a plan from an approved spec
trama review diff|check|show <task-id>  # Diff to review, publish gate, report
trama board add|init|move|show   # Kanban board (moves only through here)
trama approvals status <type>    # Show approval state (valid/invalid/none)
trama approve spec|plan|pr <doc> # Record a human approval (RN-503)
trama validate <type> <file>...  # Validate a spec, approval, board or plan
trama gen-schemas                # Regenerate JSON Schemas of contracts
trama verify-approvals           # Check approval hashes and authors

# --- Tasks and agents ---
trama task show|list             # Inspect tasks and status (#8, #9)
trama implement status --plan <file>  # Status of every task in a plan (#8)
trama agent skills|spawn|multi|worktree|wait  # Manage Hermes agents (#7, #12)
```

---

## Directory Structure

```
Trama/
├── .claude-plugin/              # Claude Code plugin and marketplace manifests
├── skills/                      # Skills of the plugin (one folder per skill)
├── agents/                      # Subagents of the plugin
├── hooks/                       # Hooks of the plugin: session start and the guards
├── .claude/                     # Claude settings: permissions and sandbox
├── .trama/                      # Trama runtime data
│   ├── config.toml             # Project settings
│   ├── approvals/              # Recorded approvals
│   └── board.json              # Kanban board state
├── tools/trama/                # The trama CLI (Python, uv)
├── docs/
│   ├── spec/                   # Briefing, goals, rules
│   ├── plans/                  # Implementation plans
│   ├── adr/                    # Architecture decisions
│   ├── reviews/                # Code review reports
│   └── assets/                 # Images and diagrams
├── app/                        # The app repo (separate git)
└── templates/                  # Text templates
```

---

## Two Ways to Start

- **New product:** create a repository from this template, then run `trama init --briefing <file>`
- **Joining a team:** clone the product's scaffold, see [Skills](#skills)

---

## Skills

Trama ships its skills as the Claude Code plugin `trama-agent`.

![What the trama-agent plugin installs: a session-start hook that loads using-trama; scope_guard before edits, secrets_guard before reads, edits and commands, formatter after edits and final_check at the end of the turn; five subagents and twelve skills](docs/assets/plugin.png)

**In a team, from a scaffold.** A scaffold's `.claude/settings.json` declares the plugin (`extraKnownMarketplaces` and `enabledPlugins`), so there is no plugin command to type:

1. Clone the scaffold and open Claude Code at its root.
2. Trust the folder.
3. Accept the offer to install the plugin.

Then install the CLI, once per machine (below).

**Per machine, in any repository.** To have the plugin without a scaffold that declares it, install it yourself once:

```text
/plugin marketplace add Ryan-R-C/trama
/plugin install trama-agent@trama
```

The skills then show up as `/trama-agent:<skill>`. Their source is `skills/<skill>/SKILL.md`.

The skills run the CLI as `trama …`, so it has to be on your `PATH`, in a scaffold too. Install it once per machine (it needs [uv](https://docs.astral.sh/uv/)):

```bash
uv tool install --force "git+https://github.com/Ryan-R-C/trama#subdirectory=tools/trama"
```

If `trama` is not found afterwards, run `uv tool update-shell` and open a new terminal. In the Trama repository itself, run `make install-cli` instead, which installs the CLI from your checkout in editable mode. At the root of a Trama project, the start-of-session hook checks that `trama --version` matches the plugin's version and gives the install command when it does not.

You don't have to call them by hand. At the root of a Trama project, the plugin's start-of-session hook loads the entry skill `using-trama`, which reads the project files (spec, plan, approvals, board) and invokes the skill for the current stage. At the three human gates it stops and tells you the exact command to type. In a subfolder such as `app/` the hook asks you to open the session at the project root, in the Trama repository itself it points to `_trama_dev/CLAUDE.md`, and anywhere else it adds one short line. The hook runs with `python3`, then `python`, then `py -3`, for Git Bash on Windows (not yet tested on a Windows machine).

The plugin also brings the guards around tool calls (scope, secrets, formatter and the end-of-turn check, `hooks/hooks.json`) and the subagents `trama-agent:explorer`, `planner`, `implementer`, `architecture-reviewer` and `security-reviewer` (`agents/`). A scaffold's `.claude/settings.json` registers no hooks, only permissions, the sandbox and the plugin declaration, so no guard runs twice. The guards act only inside a Trama project, the session folder or its nearest parent with `.trama/`, and do nothing in other repositories.

Every change to the plugin raises its version (`.claude-plugin/plugin.json`, `marketplace.json` and `tools/trama/pyproject.toml`): Claude Code only updates an installed plugin when the version changes. No release tag exists yet, so the plugin declared by a scaffold follows the repository's default branch; once the owner creates a tag, the declaration can pin it.

| Skill | Purpose |
|-------|---------|
| `using-trama` | Entry skill - loaded at session start, routes each request to the skill for its stage |
| `interview` | Interview - records the briefing and objectives |
| `rules` | Rules - writes the business rules (RN-NNN) |
| `architecture` | Architecture - documents stack and ADRs |
| `plan` | Planning - splits work into tasks |
| `board` | Board - Kanban board management |
| `approve` | Approvals - shows the command the human types in their own terminal, and the gate's status (human only) |
| `implement` | Implementation - one task, tests first |
| `review` | Review - security and architecture checks |
| `explain` | Answers questions about the project, citing RN, ADR and file:line (read only) |
| `orchestrate` | Runs the whole flow and stops at each human gate |
| `agent` | Multi-agent workflows with Hermes |

The plan for the plugin is in `_trama_dev/docs/plano-plugin.md`.

---

## Inspiration

Trama was inspired by Urdume and by Curso em Vídeo. No text, skill or file from Urdume is reused here.

---

## License

[MIT](LICENSE)