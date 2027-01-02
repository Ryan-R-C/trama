## 3. Scope

**RN-101 — Two starts.** [Q 1.5] Trama MUST support two starts: `NEW_PRODUCT`, from the template, and `ADOPTION`, for an existing project that does not use AI yet. After the setup, the flow is the same for both.

**RN-102 — Two public repositories.** [Q 2.1, 2.2, 2.3] Every product MUST have two public repositories: the scaffold and the app. The app MUST live in the scaffold's `app/` folder, with its own git, and `app/` MUST be in the scaffold's `.gitignore`. The scaffold MUST NOT contain app code, and the app MUST NOT contain specs, plans or approvals; it carries only a short `AGENTS.md` that points to the scaffold [Q 2.4, 2.5].

**RN-103 — No application code in the base.** [Q 2.7] The base repository MUST NOT contain application code, presets or stack skeletons. It contains skills, subagents, hooks, text templates (layer contract templates included) and the CLI. Each product's stack is chosen in the architecture skill (RN-307).

**RN-104 — Tools by phase.** [Q 8.1, 8.2, 8.3] In phase 1, Trama MUST work in Claude Code. In phase 2 it MUST also work in Codex and GitHub Copilot. Cursor and Gemini CLI wait until after 1.0.

**RN-105 — Languages.** [Q 1.7, 1.8, 1.9] Skills, CLI, code, README and AGENTS.md MUST be in English. The documents that the skills generate in a project (spec, plans, ADRs, reviews) MUST use the scaffold's `DOCS_LANGUAGE`.

**RN-106 — License and credit.** [Q 1.6, 1.10] The base repository MUST have the MIT license. The README MUST cite Urdume and Curso em Vídeo as inspiration. No text, skill or file from Urdume MAY be copied.

**RN-107 — Outside 1.0.** [Q 1.11] These stay out of version 1.0: code presets, Cursor and Gemini CLI, double approval, sync with GitHub Projects, and a design stage with Stitch and Nano Banana. The Claude Code plugin left this list by the owner's decision of 2026-12-18 and is part of 1.0 (RN-909 to RN-912; plan in `_trama_dev/docs/plano-plugin.md`).
