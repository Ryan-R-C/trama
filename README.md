# Trama

<div align="center">
  <img src="docs/assets/logo.png" alt="TRAMA logo - black and white geometric mask design with TRAMA text" width="300" height="auto">
</div>

---

Trama is an open-source base repository of agent skills, subagents, hooks and text templates that takes a conversation or a task description to an approved pull request. Nothing becomes code before three recorded human approvals: the spec, the plan and the pull request.

> **Status:** active. The `trama` CLI and built-in skills are on `main`; `task`, `implement`, `agent` and `project` commands land via open PRs #7–#13.

## Overview

Trama provides a scaffolded approach to AI-assisted development with strict governance:

- **Spec** → Human approval gate 1
- **Plan** → Split work into tasks, get approval gate 2  
- **Implement** → One task = one branch = one PR
- **Review** → Architecture + security checks
- **Publish** → Open PR, human merge gate 3

Each product gets two public repositories: the scaffold (process docs, specs, approvals) and the app (code with its own git).

> **Full command map** — how every command and skill relates, with the three gates: [docs/commands.md](docs/commands.md). To run the whole pipeline without triggering each skill manually, use the `trama-orquestrador` skill: it chains interview → rules → architecture → plan → implement → review and halts at each human gate.

---

## Available Commands

```bash
uv sync --project tools/trama    # Install trama package

# --- On main today ---
trama init --briefing <file>     # Generate project skeleton from a briefing
trama plan new                   # Generate a plan from an approved spec
trama review <task-id>           # Review the diff of a task's branch
trama board add|init|move|show   # Kanban board (moves only through here)
trama approvals status <type>    # Show approval state (valid/invalid/none)
trama approve spec|plan|pr <doc> # Record a human approval (RN-503)
trama validate <type> <file>     # Validate a spec, approval, board or plan
trama gen-schemas                # Regenerate JSON Schemas of contracts
trama verify-approvals           # Check approval hashes and authors

# --- Landing via open PRs #7-#13 (not on main yet) ---
trama task show|list             # Inspect tasks and status (#8, #9)
trama implement <task-id>        # Scaffold a task's MVC layers (#8)
trama review run|show <task-id>  # Run a review / show its report (#11)
trama agent skills|spawn|multi|worktree|wait  # Manage Hermes agents (#7, #12)
trama project create|assign|files|list|add-files|generalize  # Project partitioning (#9)
```

---

## Directory Structure

```
Trama/
├── .agents/skills/              # Skills (one folder per skill)
├── .claude/                     # Claude settings and agent configs
├── .trama/                      # Trama runtime data
│   ├── config.toml             # Project settings
│   ├── approvals/              # Recorded approvals
│   ├── board.json              # Kanban board state
│   └── hooks/                  # Guard scripts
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

- **New product:** create a repository from this template, then run `trama interview`

---

## Skills

Trama includes these built-in skills for autonomous agents:

| Skill | Purpose |
|-------|---------|
| `trama-plano` | Planning - splits work into tasks |
| `trama-regras` | Rules - writes project rules |
| `trama-arquitetura` | Architecture - documents stack and ADRs |
| `trama-revisar` | Review - security and architecture checks |
| `trama-aprovar` | Approvals - records human approvals |
| `trama-quadro` | Board - Kanban board management |

---

## Inspiration

Trama was inspired by Urdume and by Curso em Vídeo. No text, skill or file from Urdume is reused here.

---

## License

[MIT](LICENSE)