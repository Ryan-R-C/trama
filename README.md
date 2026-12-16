# Trama

<div align="center">
  <img src="docs/assets/logo.png" alt="TRAMA logo - black and white geometric mask design with TRAMA text" width="300" height="auto">
</div>

---

Trama is an open-source base repository of agent skills, subagents, hooks and text templates that takes a conversation or a task description to an approved pull request. Nothing becomes code before three recorded human approvals: the spec, the plan and the pull request.

> **Status:** early development. The skills, the hooks and the `trama` CLI do not exist yet.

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

# Task commands (T-21, T-22)
trama task show <ID>             # Show task details
trama task list --plan <path>    # List all tasks with status

# Implementation (T-22)
trama implement <task-id>        # Create MVC scaffolds for a task

# Review (T-23)
trama review run <task-id>       # Review task branch diff
trama review show <task-id>      # Display review report

# Agent orchestration (T-24)
trama agent wait                 # Wait for background hermes processes
trama agent spawn --help         # Show spawn options
trama agent worktree --help      # Show worktree options
trama agent skills               # List available skills

# Project management (T-25)
trama project list               # List all projects
trama project create <name>      # Create new project
trama project files <name>       # Show project files

# Board management (T-13)
trama board move <card> <col>    # Move card between columns
trama board list                 # Show all cards

# Approvals (T-12)
trama approve spec|plan|pr       # Record human approvals
trama verify-approvals           # Verify all approvals

# Validation (T-06)
trama validate                   # Check plan state

# Initialization
trama interview                  # Record briefing and objectives
trama rules                      # Write project rules with tests
trama architecture               # Document tech stack and ADRs
trama plan                       # Split work into tasks
trama publish                    # Open pull request
```

---

## Workflow Diagrams

### Approval Flow
<div align="center">
  <img src="docs/assets/workflow-approval.png" alt="Approval workflow diagram" width="600" height="auto">
</div>

### Task Flow
<div align="center">
  <img src="docs/assets/workflow-task.png" alt="Task flow diagram" width="600" height="auto">
</div>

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
- **Existing project without AI:** run `trama adopt <repository>`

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