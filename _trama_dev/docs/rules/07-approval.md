## 7. Approval

**RN-501 — Three gates.** [Q 4.1] Spec, plan and PR MUST have human approval before the flow goes on.

**RN-502 — Who approves.** [Q 4.2] Only the project owner approves locally. On GitHub, only people with the maintainer or admin role on the scaffold.

**RN-503 — Approval skill.** [Q 4.3] The approval skill (`trama-approve`, `approve` in the plugin) MUST keep `disable-model-invocation: true` and MUST NOT run `trama approve`, neither by context injection (`!`) nor through `allowed-tools`: the session's permissions deny it (RN-509). It MUST show the human the exact command to run in their own terminal (`uv run --project tools/trama trama approve <spec|plan|pr> <path>` inside a scaffold; `trama approve …` where the CLI is installed, RN-912) and the current state of the approval. The model still never writes the approval file. (Changed on 2026-12-19: before, the skill had to run `trama approve` by context injection, which the template's `.claude/settings.json` blocks.)

**RN-504 — Approval CLI.** `trama approve <kind> <document>` MUST write a new file (never overwrite an old one), with `approved_by` taken from `git config` and `source = LOCAL`. The command MAY be run directly in your terminal.

**RN-505 — Invalidation.** [Q 4.5] An approval holds while the hash of the current document equals the recorded `sha256`. The most recent approval with a matching hash is the one that holds.

**RN-506 — No partial approval.** [Q 4.6] A plan is approved as a whole. A task that is left out goes to a new plan, which goes through gate 2.

**RN-507 — Proof that a human approved.** [Q 4.7] CI (`trama verify-approvals`) MUST reject the PR when an approval: (a) was created in a commit whose author is a bot and has no `event_id`; (b) has an `event_id` that does not match a `trama:approved` label event made by a maintainer; or (c) has a hash different from the document's.

**RN-508 — Approval on GitHub.** [Q 4.4] When a maintainer puts `trama:approved` on a spec or plan PR in the scaffold, a workflow with no model MUST check the role of whoever added the label, run `trama approve` with `source = GITHUB_LABEL` and the `event_id`, and commit the file.

**RN-509 — The agent does not approve.** The agent MUST NOT create, edit or delete files in `.trama/approvals/`, nor call `trama approve` through a tool. Permissions, a hook (RN-703) and CI (RN-507) enforce this rule in layers.

**RN-510 — Scope recorded in the approval.** The approval of a plan MUST record the `scope` field with the globs of each task, so that the hooks read the scope without having to parse YAML.
