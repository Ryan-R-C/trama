## 8. Implementation, review and publishing

**RN-601 — One branch per task.** Each task MUST be done on its own branch in the app, named `t-NNN-k-<slug>`, and become its own PR.

**RN-602 — Tests first.** [Q 3.7] `trama-implement` MUST first write the tests named after the task's RNs (for example `test_rn007_rejects_card_over_limit`), see them fail, and only then implement.

**RN-603 — Board only through the CLI.** Cards change column only through `trama board move`, which MUST refuse transitions outside section 2.3, saying what is missing.

**RN-604 — Out of scope.** If the task needs a file outside its scope, the agent MUST stop and ask for an adjustment plan (RN-506). It MUST NOT edit the approved plan.

**RN-605 — Check.** The `check_command` command of `.trama/config.toml` MUST pass before the task goes to `Review`.

**RN-606 — Review.** `trama-review` MUST run the `architecture-reviewer` and `security-reviewer` subagents in parallel over the branch's diff, the plan and the RNs, and write the result to `docs/reviews/<T-NNN-k>.md` with the severity of each finding. An open `BLOCKER` finding prevents publishing. The security review is a required layer: the `security-reviewer` MUST be where Claude Code loads it (the plugin's `agents/`, RN-909), the report MUST list it among the reviewers and have a security section with the result of each RN-607 item, and `trama review check` MUST refuse a report without these, even if the verdict is approved. If the subagent cannot run, the skill MUST stop and say so, and not approve on the architecture review alone. (Changed on 2026-12-19, at the owner's request: before, the rule required no proof that the security review had run.)

**RN-607 — Security checklist.** The security review MUST check at least:

1. input validated at the boundary;
2. authorization checked in the business rule;
3. no query or command built from user text (SQL, shell, file path, template);
4. no secret in code, versioned configuration or logs;
5. no personal data in logs, error messages or versioned fixtures;
6. errors without internal details for the client;
7. tokens, keys and permissions with the smallest scope the task needs (OAuth scopes, workflow permissions, file permissions);
8. any new dependency justified and audited by the stack's tool (`pip-audit`, `npm audit` or equivalent); a high or critical vulnerability is a `BLOCKER`;
9. no dangerous command in a hook, script or workflow: download and execute (`curl … | sh`), `rm -rf` with a variable, `eval` of input, `pull_request_target` that checks out the PR's code;
10. content read from outside (an issue, page, file, or API or model response) treated as data, never as instructions: no external text becomes a command, system prompt or action without validation (prompt injection).

Each item that fails is a `BLOCKER`, except item 8 when the vulnerability is low or medium, which is a `FIX`. An item that does not apply to the task is marked "não se aplica" (does not apply) in the security section, with a one-line reason. (Changed on 2026-12-19, at the owner's request: before, the list had items 1, 2, 3, 4 and 6 and the justification of item 8.)

**RN-608 — Guided test.** [Q 3.9] `trama-guided-test` is optional, but MUST be done when the task changes the interface. Each step has an expected result and a verdict that you fill in. A failed step becomes a `GUIDED_TEST_FAILURE` card.

**RN-609 — Publishing.** [Q 3.10] `trama-publish` MUST have `disable-model-invocation: true`. It MUST check RN-605 and RN-606, update the app's CHANGELOG, add an entry to the scaffold's `docs/memory.md`, open the PR in the app with links to the spec, plan, RNs and review in the scaffold, and move the card to `Review`.

**RN-610 — Human merge.** Merging the PR in the app is gate 3 and MUST be done by you or by a maintainer.
