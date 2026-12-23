---
name: plan
description: Turns the approved spec into a plan of small tasks, each with its MVC layer, allowed files, acceptance criteria, and tests that cite the RNs. Use when the spec has a valid approval and someone asks to plan or break the work into tasks.
argument-hint: "[plan title]"
allowed-tools: Read Grep Glob Bash(uv run trama approvals *) Bash(uv run trama plan *) Bash(uv run trama validate *) Bash(uv run --project tools/trama trama approvals *) Bash(uv run --project tools/trama trama plan *) Bash(uv run --project tools/trama trama validate *)
---

Current spec status:

!`uv run --project tools/trama trama approvals status spec`

1. If the status above is not "valid", stop and say which document needs approval.
2. Read docs/spec/, docs/adr/ and the AGENTS.md. Use the explorer subagent to map the existing code.
3. Create the file with `uv run --project tools/trama trama plan new --spec <spec file> --title "$ARGUMENTS"` (the spec file is JSON) and fill it in from the template.
4. Break it into tasks that fit in one session: one layer per task (model, repository, service, controller, view), up to 5 files, tests included.
5. Each task cites the RNs it implements and names the test for each RN.
6. Order by priority and dependency: high-priority objectives first; within them, models before services and services before controllers. If something marked high looks secondary, say why in one line and ask before continuing.
7. List risks and what is left for later.
8. Run `uv run --project tools/trama trama validate plan <path>` on the plan and fix until it passes.
9. End with a 5-line summary and ask: "Review the plan and approve it in your own terminal with `uv run --project tools/trama trama approve plan <path>`".
