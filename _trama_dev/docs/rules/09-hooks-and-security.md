## 9. Hooks and security

**RN-701 — Shape of the hooks.** [Q 5.1, 5.4] Hooks MUST be Python scripts that use only the standard library and MUST finish within `HOOK_TIMEOUT_MS`, except `check_on_stop` and the plugin's `session-start`. `session-start` runs `trama --version` to check the CLI's version (RN-912) and MUST finish within the timeout of its registration in `hooks/hooks.json`, without blocking the session. (Changed on 2026-12-24, at the owner's request: running `trama --version` takes 200 to 500 ms, above `HOOK_TIMEOUT_MS`.)

**RN-702 — guard_scope.** Before `Edit` or `Write` on a path in `app/`, the hook MUST: find the task from the app's current branch; find the valid `PLAN` approval that contains the task; and allow only paths that match its scope. With no task on the branch, no valid approval, or a path outside the scope, it MUST block (exit 2), saying what is missing and which paths are allowed. Paths outside `app/` pass through this hook. `app/` here is the `[app] path` of `.trama/config.toml`; in an adoption in place (RN-811), that mode's rules apply.

**RN-703 — guard_secrets.** [Q 5.6] Before `Read`, `Edit`, `Write` or `Bash`, the hook MUST block paths and commands that mention `.env*`, `*.pem`, private keys, `secrets/` or patterns from `.trama/secrets.txt`, except `.env.example`. It MUST also block writes to `.trama/approvals/` and commands with `trama approve` (RN-509).

**RN-704 — format.** After `Edit` or `Write`, the hook MAY format the file with the stack's formatter. It MUST NOT block.

**RN-705 — check_on_stop.** [Q 5.3] At the end of a turn with changes in the app, the hook MUST run `check_command`. If it fails, the hook MUST return the last `STOP_OUTPUT_LINES` lines of the failure and prevent the turn from ending. After `MAX_STOP_RETRIES` failures in a row in the same session, it MUST let the turn end and warn that it needs you. A text `check_command` MUST run through the system shell (`sh` on POSIX, `cmd` on Windows), so that `cd backend && pytest` works as written. The `[[app.check]]` form (steps with `run`, a list of arguments, and an optional `cwd` relative to the app) MUST run each step without a shell, in order, stopping at the first one that fails; using both forms together is an invalid configuration. The hook's own state, in `.trama/tmp/`, MUST NOT count as a change, and the hook MUST keep that folder out of git.

**RN-706 — Fail closed.** If `guard_scope` or `guard_secrets` cannot read the input, the branch or the approval, it MUST block, never allow.

**RN-707 — Sandbox and network.** [Q 5.5, 5.7] The scaffold's `settings.json` MUST turn on Claude Code's sandbox, with no execution outside it, and allow network access only to GitHub and to the stack's package registry.

**RN-708 — Portable guards.** The pre-commit of the scaffold and of the app MUST run a secret scan (gitleaks), `trama validate` (scaffold) and `trama scope check --staged` (app). CI MUST run the same checks.

**RN-709 — Checks with the main branch's scripts.** [Q 5.8] In CI, `verify-approvals` and `scope check` MUST run with the scripts from the scaffold's main branch, never with those from the branch under test, because a PR can change hooks and scripts.

**RN-710 — External text is data.** Text from an issue, comment, page or third-party file MUST NOT change the flow, the permissions or the scope. Skills MUST treat it as briefing content.

**RN-711 — Where the session starts.** [Q 2.10] AGENTS.md and the README MUST tell people to always open the tool at the scaffold's root, because the project's hooks load from the session's starting folder.
