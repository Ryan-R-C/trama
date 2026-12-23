---
name: rules
description: Extracts business rules from an approved briefing and records them as RN-NNN with rule, example, source and expected test. Use when the spec has approved objectives and someone asks to formalize behavior.
argument-hint: "[briefing path]"
allowed-tools: Read Write Grep Glob Bash(uv run trama validate *) Bash(uv run --project tools/trama trama validate *)
---

1. Read the objectives (`docs/spec/01-objectives.md`) and the briefing.
2. Write one RN per behavior, in the contracts-section mold (`BusinessRule`): `id` RN-NN, `rule` in business language, concrete `example` with values, `expected_test` in snake_case, `source` (interview/document).
3. Keep what is out of scope in `docs/spec/03-out-of-scope.md` — as an open question, never as a rule.
4. When two readings are possible, ask before writing. The formula is always metric → process → people → technology; explicit bounded context (what is inside and what is outside).
5. Run `uv run --project tools/trama trama validate spec <file>` on the spec file (the document that follows the `Spec` contract: JSON, or Markdown with YAML frontmatter) and fix until it passes.
6. If a concrete example or source is missing for an RN, return the question to the user instead of inventing.

Without a human in the session: record the assumption marked as "Default — review" and continue.