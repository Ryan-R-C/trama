---
name: review
description: Reviews a task's branch for architecture and security with two reviewer subagents in parallel, and records the findings in docs/reviews/<ID>.md. Use after trama-agent:implement and before opening the pull request.
argument-hint: "[task ID] [plan file]"
allowed-tools: Read, Write, Glob, Grep, Task, Bash(uv run trama review *), Bash(uv run --project tools/trama trama review *), Bash(uv run trama task show *), Bash(uv run --project tools/trama trama task show *)
---

!`uv run --project tools/trama trama task show $0 --plan $1`

1. **Get the diff.** Run `uv run --project tools/trama trama review diff $0`. If it exits with an error (wrong branch, empty diff, no base), stop and say so: nothing is approved without a diff to read (RN-706).
2. **Review in parallel (RN-606).** Delegate at the same time to the `trama-agent:architecture-reviewer` and `trama-agent:security-reviewer` subagents. Give each the diff, the task above, the rules it cites from `docs/spec/02-rules.md` and this skill's [checklist.md](checklist.md). Each one only points out findings with file and line; neither edits code.
3. **Consolidate** both results into `docs/reviews/$0.md`, in the docs language, in this shape:

   ```markdown
   # Review of T-003-2

   Branch: t-003-2-reject-card-over-limit
   Reviewers: trama-agent:architecture-reviewer, trama-agent:security-reviewer

   | Level | File | Line | Finding | Action |
   | --- | --- | --- | --- | --- |
   | BLOCKER | app/services/card.py | 42 | Query built with user text | Use a bound parameter |
   | FIX | app/controllers/card.py | 18 | 500 returns the stack trace | Map the error to 422 |
   | SUGGESTION | app/views/card.py | 7 | Title length only checked in service | Also constrain the schema |

   VERDICT: blocked — fix before publishing
   ```

   Levels, with the names of spec section 2.5: **BLOCKER** (breaks a rule, the layer contract or an item of the security checklist), **FIX** (probable bug) and **SUGGESTION** (optional). Keep every finding both reviewers raised; merge only exact duplicates. The report has exactly one VERDICT line, the last one: `VERDICT: approved for PR` when no row is `BLOCKER`, and `VERDICT: blocked — fix before publishing` otherwise.
4. **Confirm the gate.** Run `uv run --project tools/trama trama review check $0`. It exits with an error while the report has no approval or keeps a `BLOCKER` row; in that case do not open the pull request: fix on the task's branch (`trama-agent:implement`) and review again.
5. With no blocks, present the `FIX` and `SUGGESTION` findings to the approver before the pull request is opened.

Expected result: `docs/reviews/<ID>.md` with every finding classified, a final VERDICT line, and `trama review check` agreeing with it.
