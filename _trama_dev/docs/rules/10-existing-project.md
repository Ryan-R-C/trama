## 10. Existing project

**RN-801 — Adoption.** [Q 7.2] `trama adopt <repository>` MUST create a new public scaffold from the base (`<name>-trama`) and put the existing repository in `app/`, by cloning it or from its local path, without changing its history.

**RN-802 — Minimum in the app.** [Q 7.3] Adoption MUST NOT change the app's code. It MUST open a single PR in the app, which only adds Trama's CI job in `WARN` mode. `--dry-run` MUST show everything before doing it.

**RN-803 — Check command.** Adoption MUST detect the app's check command from the stack (pyproject, package.json, pom.xml and others) and record it in `check_command`. If it cannot detect it, it MUST ask. If the app has no tests, it MUST record that in the map and create a `DEBT` card.

**RN-804 — Map without editing.** `trama-adopt` MUST write `docs/spec/00-current-state.md` with the stack, commands, folders, layers, existing tests and untested parts of the code, without editing anything in the app.

**RN-805 — Verified commands.** Every command cited in the map or in AGENTS.md MUST have been run; the map records whether it worked. A broken command becomes a `DEBT` card.

**RN-806 — Rules that already exist.** [Q 7.4] The rules that the code already enforces MUST become project RNs with source `file:line` and the `DEFAULT` mark.

**RN-807 — Layers in legacy code.** [Q 7.5] The layer contract MUST apply to new code. Each deviation in the current code becomes a `DEBT` card, and the contract records the existing exceptions until they are fixed.

**RN-808 — Gate 1 for the current state.** No task MAY start before the `SPEC` approval of the map and of the extracted RNs.

**RN-809 — Characterization tests.** [Q 7.7] Before the first task that touches a module without tests, the agent MUST write tests that pin down that module's current behavior.

**RN-810 — A warning becomes a block.** [Q 7.6] Trama's CI job in the app goes from `WARN` to `BLOCK` when `trama ci promote` is run after `CI_WARN_DAYS` days with no recorded false positive.

**RN-811 — Adoption in place.** A project MAY adopt Trama in its own repository, without a scaffold, with `[app] path = "."`. In this mode the app is the repository: the code is whatever matches `[app] code_paths` (every file, if the list is empty), the branch is the repository's own, and `check_command` runs at the root. The guard_scope hook (RN-702) MUST act only on a task branch (`t-NNN-k-...`) and only on the code; on any other branch the project's own flow applies and the hook lets the edit through. In this mode, a folder named `app/` is just a folder of the project.

**RN-812 — Rules index in an adoption in place.** In an adoption in place, `docs/spec/02-rules.md` MAY be an index: a table in which each row cites a rule source in backticks (a file, `AGENTS.md`, or a section of one, `AGENTS.md#Rules`) and its SHA-256. The hash of a whole file is the hash of its bytes (the same as `sha256sum`); the hash of a section is the hash of its text normalized by RN-203, from its heading to the next heading of the same or a higher level, outside code blocks. `trama spec check` MUST fail when a source changed and the index still has the old hash, when the source does not exist, or when the heading does not appear exactly once. `trama spec sync` MUST write the current hashes, and write nothing if any source has a problem. Changing the index invalidates the spec's approval, as RN-505 requires.

**RN-813 — trama doctor.** `trama doctor` MUST only read, without network access, and point out what the project needs for Trama to work: a readable config; the form of the check (`check_command` or `[[app.check]]`, not both; a step whose program is not on the PATH is a warning); the adoption mode (in place without `code_paths` is a warning); the plugin declared in `.claude/settings.json`, with its `ref` equal to `trama-agent-v<CLI version>` (a different one is a warning); a hook of the project's own on the same event as a plugin guard (warning); an out-of-date rules index (RN-812, failure). With any failure, it MUST exit with code 1. DEFAULT (to be reviewed): this is the first list for decision 12.
