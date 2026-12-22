---
name: board
description: Shows the Kanban board and moves cards only through the CLI, which applies the transition table. One card per task when assembling the plan. Use when someone asks to see the board, create cards from a plan, or move a card.
argument-hint: "[command]"
allowed-tools: Read Grep Glob Bash(uv run trama board *) Bash(uv run trama plan *) Bash(uv run --project tools/trama trama board *) Bash(uv run --project tools/trama trama plan *)
---

Current board state:

!`uv run --project tools/trama trama board show`

1. Create one card per task when assembling the plan (`trama plan new` + `trama board add`).
2. Move cards **only** with `uv run --project tools/trama trama board move <card> <column>` — never edit `.trama/board.json` by hand (the T-17 hook blocks it).
3. A transition outside the table is rejected naming the missing requirement: Ideas→Spec (briefing), Spec→Plan (valid spec approval), Plan→Approved (valid plan approval), Approved→In Progress (branch with the ID), In Progress→Review (green `make check` + open PR), Review→Done (PR merged).
4. Move one step at a time, forward only. The one move back is Review→In Progress, when the review has a `BLOCKER` finding or the pull request got a change request.