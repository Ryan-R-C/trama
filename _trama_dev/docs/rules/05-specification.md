## 5. Specification

**RN-301 — Order of the stages.** [Q 3.2] The specification MUST follow `trama-interview`, `trama-rules` and `trama-architecture`, in that order. Each stage writes its files to `docs/spec/` (or `docs/adr/`) before it ends.

**RN-302 — Literal briefing.** The original request MUST go to `docs/spec/00-briefing.md` without rewriting. A GitHub issue counts as a briefing.

**RN-303 — Questions.** [Q 3.3] Skills MUST ask in blocks of up to `MAX_QUESTIONS_PER_BLOCK` questions, with the recommended answer as the first option.

**RN-304 — Goals with priority.** [Q 3.4] Every goal in `01-goals.md` MUST have priority `HIGH`, `MEDIUM` or `LOW`.

**RN-305 — Format of a project RN.** Every project RN MUST have: ID, title, rule, concrete example, expected test and source. An RN without an example or without an expected test MUST NOT pass `trama validate`.

**RN-306 — No human in the session.** [Q 3.8] When there is no human to answer (server, CI), the skill MUST NOT ask: it records the assumption with source `DEFAULT`, visible as "Padrão — revisar" (default, to be reviewed), and goes on. The next gate shows every open assumption.

**RN-307 — Architecture and layer contract.** [Q 2.7, 3.11] `trama-architecture` MUST record the stack, layers, data, integrations and deployment, with an ADR for each decision that has a real alternative. When a contract template for the stack exists in `.trama/templates/layers/`, the skill MUST generate the contract in the app and a CI job in the app that runs it.

**RN-308 — Stack without a contract template.** If there is no template for the stack, the skill MUST say so, record it as a risk in the architecture ADR and mark the architecture reviewer as the only layer check for that app.

**RN-309 — Nothing made up.** Every requirement in the spec MUST come from the briefing, from one of your answers or from an assumption marked `DEFAULT`. The gate 1 review MUST list the assumptions.
