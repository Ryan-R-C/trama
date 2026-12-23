---
name: orchestrate
description: Runs the whole Trama pipeline without manual skill triggering. Use when the user asks to run the flow end to end, continue a delivery, or resume after an approval gate. Executes each skill in order, halts at the three human gates, and resumes from recorded state.
argument-hint: "[briefing path]"
allowed-tools: Read Write Edit Glob Grep Bash(uv run trama approvals *) Bash(uv run trama validate *) Bash(uv run trama plan *) Bash(uv run trama board *) Bash(uv run trama task *) Bash(uv run trama implement *) Bash(uv run trama review *) Bash(uv run --project tools/trama trama approvals *) Bash(uv run --project tools/trama trama validate *) Bash(uv run --project tools/trama trama plan *) Bash(uv run --project tools/trama trama board *) Bash(uv run --project tools/trama trama task *) Bash(uv run --project tools/trama trama implement *) Bash(uv run --project tools/trama trama review *)
---

Run the pipeline from wherever it stopped. Never skip a gate; gates are typed by the human with `uv run --project tools/trama trama approve <spec|plan|pr> <path>`.

1. Read the state first: check `docs/spec/00-briefing.md`, `docs/spec/01-objectives.md`, `docs/spec/02-rules.md`, `docs/plans/`, `.trama/board.json` and run `uv run --project tools/trama trama approvals status spec`, `... status plan`, `... status pr` to find the resume point.
2. If the briefing does not exist: run `trama-agent:interview` (accept the briefing path from the argument). If it exists, skip.
3. If objectives exist but `02-rules.md` does not: run `trama-agent:rules`. Then `trama-agent:architecture` if `docs/adr/` has no decision for the current stack.
4. Run `uv run --project tools/trama trama validate spec <file>` on the spec file (the document that follows the `Spec` contract: JSON, or Markdown with YAML frontmatter) and fix until it passes.
5. **Gate 1.** If `spec` is not approved, stop: tell the human to run `uv run --project tools/trama trama approve spec <path>` and wait for a new trigger. Do not proceed on your own.
6. If `spec` is approved but no plan exists: run `trama-agent:plan`. Move cards only via `uv run --project tools/trama trama board`.
7. **Gate 2.** If `plan` is not approved, stop: tell the human to run `uv run --project tools/trama trama approve plan <path>`.
8. If `plan` is approved: for the first card in `To Do`, run `trama-agent:implement` for that task (tests first, one branch per task), then `trama-agent:review` for the same task. Fix `bloqueia` findings before publishing; record the others as `DEFAULT` ("to review") when no human can answer.
9. Repeat step 8 for the next card while the session allows; each task ends with its review report in `docs/reviews/`.
10. **Gate 3.** Open the pull request when asked to publish, then stop: approval and merge are typed by the human (`uv run --project tools/trama trama approve pr <path>`, then merge).
11. After each published task, update `docs/memory.md` with what changed.

Without a human in the session: stop at the next gate and summarize the state instead of inventing approvals.
