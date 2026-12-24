---
name: using-trama
description: Use at the start of every session in a Trama project (a folder with .trama/). Reads the project state in its files and routes each product request to the Trama skill for its stage. Does no work itself and never runs a human gate.
---

# Using Trama

This folder is a Trama project. Product work here goes through the Trama skills, so that a spec, a plan and a review exist before any pull request.

## The rule

Before you answer a product request (an idea, a feature, a bug, a change, a review, a release), read the state and invoke the skill for the current stage. Read at least:

- `docs/spec/` (briefing, goals, rules) and `docs/adr/`;
- `docs/plans/`;
- `.trama/board.json`;
- `trama approvals status spec`, `... plan` and `... pr`.

A question that changes no file needs no skill: just answer it.

## Routing

| State in the files, or the request | Do |
| --- | --- |
| An idea or a new task, and no `docs/spec/00-briefing.md` | invoke `trama-agent:interview` |
| A briefing without `docs/spec/02-rules.md`, or a new rule asked for | invoke `trama-agent:rules` |
| Rules ready and no ADR in `docs/adr/` for the stack | invoke `trama-agent:architecture` |
| The spec has no valid approval | stop; tell the human to run in their terminal `trama approve spec <path>` (with `tools/trama/`: `uv run --project tools/trama trama approve spec <path>`) |
| The spec is approved and has no plan, or the scope changed | invoke `trama-agent:plan` |
| The plan has no valid approval | stop; tell the human to run in their terminal `trama approve plan <path>` (with `tools/trama/`: `uv run --project tools/trama trama approve plan <path>`) |
| A card in Approved or In Progress | invoke `trama-agent:implement <task ID>` |
| A task branch with commits and no `docs/reviews/<ID>.md` | invoke `trama-agent:review <task ID>` |
| `docs/reviews/<ID>.md` ends with `VERDICT: blocked — fix before publishing` | invoke `trama-agent:implement <task ID>` to fix the `BLOCKER` rows, then `trama-agent:review <task ID>` again |
| `docs/reviews/<ID>.md` ends with `VERDICT: approved for PR` (and `trama review check <ID>` agrees) | stop; tell the human the task is ready to publish, and open the PR only when they ask |
| "Show the board", "move the card" | invoke `trama-agent:board` |
| "Run it all", "continue where it stopped" | invoke `trama-agent:orchestrate` |

When two rows match, take the earliest stage that is not done. The Hermes skill is frozen and human-only: only the human types `/trama-agent:agent`.

## Gates are human

- `approve` is for the human only. Never invoke it, never run `trama approve` and never edit `.trama/approvals/` (RN-509).
- At a gate, stop and give the exact command: the human runs it in their own terminal (the session cannot). `/trama-agent:approve <gate>` shows it. Do not go on until the human says it is done.
- Only this skill and `trama-agent:orchestrate` invoke other skills. Every other skill ends by suggesting the next one.

## Signs you are skipping Trama

| Thought | Reality |
| --- | --- |
| "It's a small change, I'll edit `app/` directly" | Small changes still need a task in an approved plan. |
| "The spec is obvious, I'll plan before it's approved" | Plan only after `approvals status spec` is valid. |
| "Tests can come later" | `implement` writes the tests first. |
| "I'll approve it to save the human time" | Approvals are typed by the human. Always. |
| "I remember where we stopped" | The files are the memory (RN-201). Read them. |
| "The review can wait for the PR" | Review before the PR, not after. |

## The developer decides

If the developer says not to use Trama for a task, do as they say. The scope and secrets hooks still apply.
