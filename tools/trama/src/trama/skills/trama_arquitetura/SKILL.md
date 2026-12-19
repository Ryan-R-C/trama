---
name: trama-arquitetura
description: Chooses the architecture preset, lists entities and integrations, and records each structural decision as an ADR. Use when the spec is approved and the project needs the initial structure (fastapi-mvc or nextjs-app).
argument-hint: "[preset]"
allowed-tools: Read Write Grep Glob Bash(uv run trama validate *) Bash(uv run --project tools/trama trama validate *)
---

1. Choose the preset (in the MVP, `fastapi-mvc`): model/repository/service/controller/view, monolith. Record the choice in the spec.
2. List the main entities and relations — derived from the business rules (RN-NNN), not from screens.
3. List the external integrations (APIs, messaging, database) and where it runs / how it deploys.
4. Record **one ADR per decision that has a real alternative** in `docs/adr/NNNN-title.md` (context, decision, consequences). An ADR is immutable; changing = new ADR that supersedes the previous one.
5. Update the commands section of the project's `AGENTS.md`.
6. Create the preset directory structure.

It does not write business code: the architecture becomes contract when the preset generates `pyproject.toml`/`package.json` (T-19).