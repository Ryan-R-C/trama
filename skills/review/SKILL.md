---
name: review
description: Reviews a task's branch for architecture and security with two reviewer subagents in parallel, and records the findings in docs/reviews/<ID>.md. Use after trama-agent:implement and before opening the pull request.
argument-hint: "[task ID] [plan file]"
allowed-tools: Read, Write, Glob, Grep, Task, Bash(uv run trama review *), Bash(uv run --project tools/trama trama review *), Bash(uv run trama task show *), Bash(uv run --project tools/trama trama task show *)
---

!`uv run --project tools/trama trama task show $0 --plan $1`

1. **Get the diff.** Run `uv run --project tools/trama trama review diff $0`. If it exits with an error (wrong branch, empty diff, no base), stop and say so: nothing is approved without a diff to read (RN-706).
2. **Review in parallel (RN-606).** Delegate at the same time to the `trama-agent:architecture-reviewer` and `trama-agent:security-reviewer` subagents. Give each the diff, the task above, the rules it cites from `docs/spec/02-rules.md` and this skill's [checklist.md](checklist.md). Each one only points out findings with file and line; neither edits code. The security review is a required layer: if `trama-agent:security-reviewer` cannot run (unknown agent, error, no result), stop and tell the human the review is incomplete. Do not write an approved report from the architecture review alone.
3. **Consolidate** both results into `docs/reviews/$0.md`, in the docs language, in this shape:

   ```markdown
   # Review of T-003-2

   Branch: t-003-2-reject-card-over-limit
   Reviewers: trama-agent:architecture-reviewer, trama-agent:security-reviewer

   | Level | File | Line | Finding | Action |
   | --- | --- | --- | --- | --- |
   | BLOCKER | app/services/card.py | 42 | Query built with user text | Use a bound parameter |
   | FIX | app/services/card.py | 51 | No test for a full column | Add a test for the limit |
   | SUGGESTION | app/views/card.py | 7 | Title length only checked in service | Also constrain the schema |

   ## Security

   | # | Item | Result | Note |
   | --- | --- | --- | --- |
   | 1 | Input validated at the edge | pass | |
   | 2 | Authorization checked in the business rule | pass | |
   | 3 | No query or command built from user text | fail | BLOCKER row above |
   | 4 | No secret in code, committed config or logs | pass | |
   | 5 | No personal data in logs, errors or fixtures | pass | |
   | 6 | Errors without internal detail | pass | |
   | 7 | Least-privilege tokens and permissions | n/a | The task adds no token or permission |
   | 8 | New dependency justified and audited | n/a | No new dependency |
   | 9 | No dangerous command in hooks, scripts or workflows | pass | |
   | 10 | Outside content treated as data | pass | |

   VERDICT: blocked — fix before publishing
   ```

   Name the section `## Security` (`## Segurança` when the docs are in Portuguese). It holds the security reviewer's result for each of the ten items of [checklist.md](checklist.md), in this column order. Result is `pass`, `fail`, `n/a` with a one-line reason, or `fix` for item 8 only, when the audit finds a low or medium vulnerability (in Portuguese: `ok`, `falha`, `não se aplica`; the columns `Resultado` and `Nota`). Each `fail` also has its finding in the table above. Keep one `Reviewers:` line naming `trama-agent:security-reviewer` and one security table with exactly these four columns. Write plain markdown: the check ignores code fences and refuses HTML, rows indented as code and numbered rows outside the security table.

   Levels, with the names of spec section 2.5: **BLOCKER** (breaks a rule, the layer contract or an item of the security checklist), **FIX** (probable bug) and **SUGGESTION** (optional). Keep every finding both reviewers raised; merge only exact duplicates. The report has exactly one VERDICT line, the last one: `VERDICT: approved for PR` when no row is `BLOCKER`, and `VERDICT: blocked — fix before publishing` otherwise.
4. **Confirm the gate.** Run `uv run --project tools/trama trama review check $0`. It exits with an error while the report has no approval, keeps a `BLOCKER` row, does not list `trama-agent:security-reviewer` on the `Reviewers:` line, or lacks a result for any of the ten security items; in that case do not open the pull request: fix on the task's branch (`trama-agent:implement`) and review again.
5. With no blocks, present the `FIX` and `SUGGESTION` findings to the approver before the pull request is opened.

Expected result: `docs/reviews/<ID>.md` with every finding classified, a security section with all ten items, a final VERDICT line, and `trama review check` agreeing with it.
