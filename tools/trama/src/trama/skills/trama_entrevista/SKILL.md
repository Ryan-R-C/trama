---
name: trama-entrevista
description: Runs the initial interview for a project or feature and records briefing and objectives in docs/spec/. Use when someone describes an idea or pastes a task without a spec.
argument-hint: "[project topic]"
allowed-tools: Read Write Grep Glob Bash(uv run trama board *) Bash(uv run trama validate *) Bash(uv run --project tools/trama trama board *) Bash(uv run --project tools/trama trama validate *)
---

1. If `docs/spec/00-briefing.md` already exists, read it and only fill the gaps.
2. Record the original request **without rewriting it** in `docs/spec/00-briefing.md`.
3. Ask in blocks of up to 4 questions, with the recommendation as the first option: problem, audience, objectives in order, deadline, constraints.
4. Write `docs/spec/01-objectives.md` from the `templates/objectives.md` template.
5. List the open questions at the end of the file.
6. Move the card to the Spec column with `uv run --project tools/trama trama board move <card> Spec`.

Without a human in the session (server): do not ask — record the assumption marked as "Default — review" and continue.