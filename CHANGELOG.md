# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Claude Code plugin skeleton (T-46, RN-909): the repository is now the plugin `trama-agent` and the marketplace `trama` (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`). The ten skills moved from `tools/trama/src/trama/skills/*/SKILL.md` to `skills/<name>/SKILL.md` with English names (`interview`, `rules`, `architecture`, `plan`, `board`, `approve`, `implement`, `review`, `orchestrate`, `agent`), shown as `/trama-agent:<name>`, and call each other by those names. `_trama_dev/tests/test_plugin_layout.py` checks the manifests, versions, names, sizes and folder contents. `agent` became human-only like `approve` (RN-509, RN-910); `trama agent` refusing the approval skill under its plugin names comes with #22, which must merge first. `docs/commands.md` and `AGENTS.md` use the plugin names.
- Entry skill `using-trama` and the plugin's start-of-session hook (T-47, RN-910, RN-911). `hooks/hooks.json` runs `hooks/session-start` on `startup|clear|compact`, with `python3`, then `python`, then `py -3`, and a 10-second timeout. The project folder is the session folder or its nearest ancestor with `.trama/`. At the project root the hook puts `using-trama` in the session context; in a subfolder it asks to open the session at the root; in the Trama base repository (`_trama_dev/`) it points to `_trama_dev/CLAUDE.md`; outside any project it adds one short line; if the skill can't be read it says so. `using-trama` reads the spec, plan, approvals and board and routes each product request to the skill for its stage; at a human gate it only gives the command to type. `implement` and `review` can now be invoked by the model, because they neither push nor approve; `approve` and `agent` stay human-only. Plugin and package version 0.1.0, so installed plugins update; the repositories that use Trama pin the plugin to the tag `trama-agent-v0.1.0`, created after this merges. `.gitattributes` keeps `skills/` and `hooks/` in LF. `_trama_dev/tests/test_entry_skill.py` covers the routing table, the gates, every hook case and the interpreter fallback.

### Removed

- `trama project` and its module, skill and sample data: the command group is not in the specification, had no tests, read Hermes conversation databases from fixed Windows paths, and `generalize` moved every chat to "Geral". Owner decision of 18/12.

### Fixed

- `trama implement status` always printed `pending`: it never read the board, and its `--project-root` option was unused. It now takes each task's status from the column of its card in `<project-root>/.trama/board.json`, like `trama task list`, and still prints `pending` for a task without a card or a project without a board.
- `docs/commands.md` lists `trama task`, `implement`, `review run/show` and `agent` as available on `main`; the table of commands landing with open PRs #7 to #13, all closed by now, is replaced by a pointer to the open pull requests.
- `trama approvals status` gave the wrong reason for an invalid approval ("changed after approval" when the document was missing, "hash mismatch" when it had changed) and crashed with a traceback when the latest approval named no document; it now says "is missing", "changed after approval" or "names no document". The status tests check that the line starts with `valid —` or `invalid —`, since "invalid" contains "valid".
### Changed

- The code of a task and its review are now written by the `trama-agent:implement` and `trama-agent:review` skills, as the roadmap asks (T-22, T-23), instead of Python stand-ins. `trama-agent:implement` writes the rule-named tests first and stops at files outside the task (RN-602, RN-604); `trama-agent:review` runs the architecture and security reviewer subagents in parallel with a new `checklist.md` and consolidates `docs/reviews/<ID>.md` with a final `VERDICT` line (RN-606, RN-607).
- `trama review run` gives way to `trama review diff <ID>`, which prints the task's diff for the reviewers and still fails closed (RN-706), and `trama review check <ID>`, which exits 0 only when the report approves the task with no open `BLOCKER` finding (levels `BLOCKER`, `FIX` and `SUGGESTION`, spec section 2.5) and exactly one `VERDICT` line. `trama task show` also prints the task's acceptance criteria and tests.
- Approval is now typed by the human in their own terminal (`uv run --project tools/trama trama approve <spec|plan|pr> <path>`); `/trama-agent:approve` only shows the command and the gate's status, because the template denies `trama approve` to the session (RN-503, RN-509). `using-trama` and `plan` give the same command at the gates. Plugin and package version 0.1.1.
- `trama init` copies the briefing unchanged to `docs/spec/00-briefing.md` and no longer derives objectives, rules or a plan from it; those come from `trama-agent:interview`, `trama-agent:rules` and `trama-agent:plan`.
- The security review is now a required layer of the code review (RN-606, RN-607): the security reviewer must run from the plugin, the review report must list it and carry a security section, and `trama review check` must refuse a report without them. The security checklist grows from six to ten items, adding personal data, least-privilege tokens and permissions, dependency audits, dangerous commands in hooks and workflows, and prompt injection from content read from outside. Roadmap task T-53 implements it, right after T-48.
- Specification and roadmap now plan Trama as a Claude Code plugin with an entry skill, `using-trama`, that routes each request to the right skill (owner's decision of 18/12/2026): RN-107, RN-901 and RN-905 amended, RN-909 to RN-912 added, tasks T-46 to T-52 added, and `_trama_dev/CLAUDE.md` tells new sessions to continue that way. The plan is in `_trama_dev/docs/plano-plugin.md`.

### Removed

- `tools/trama/src/trama/cli.py.bak`, a stale copy of the CLI committed by mistake; `.gitignore` now ignores `*.bak` and `*.orig`.
- `trama implement task`, which wrote placeholder files with `pass` bodies; the keyword matcher that graded every diff in `trama review run`; and the briefing parser that invented the rule "The application must work correctly" when the briefing had none.

### Fixed

- `trama init` no longer writes a fastapi-mvc app skeleton into the scaffold (RN-103, RN-904).
- RN-509: agents started by `trama agent spawn`, `multi` and `worktree` now really run with `TRAMA_AGENT=1` (the variable was set but never passed to Hermes), and never receive an approval skill, whatever its spelling (`trama-aprovar`, `trama_aprovar`, `approve`, `trama-agent:approve`, or inside a comma-separated list), refused when any segment of the name (split on `-`, `:`, `/` and `.`) starts with `aprov` or `approv`, so variants such as `trama-approver` or `trama.approve` are refused too, and only `trama-aprovisionar`, a known other name, reaches the agent; `trama agent skills` no longer offers it. `trama approve` and `record_approval()` refuse when `TRAMA_AGENT` is set to anything but empty, `0`, `false`, `no` or `off`. Skills other than `trama-aprovar` no longer pre-allow `uv run trama *`, which included `trama approve`. This is a layer that an ordinary agent respects, not a guarantee: an agent controls its own environment and can still unset the variable or write an approval file by hand. The guarantee comes from RN-507 (approval recorded by a GitHub event), which is still pending.
- RN-706: `trama review run` reads the diff from the app's own git in `app/` (RN-102) instead of the scaffold, which ignores that folder and always gave an empty diff and an "approved" verdict. An empty or unreadable diff, or a branch of another task, now fails without writing a report. Uncommitted changes are not reviewed, and the error says to commit them on the task branch.
- `trama task show`, `task list` and `implement status` read the Markdown plan that `trama plan` writes (`docs/plans/NNN-slug.md`, YAML frontmatter), and still read JSON; before, they only parsed JSON and crashed on every plan the tool itself produces. An invalid plan now exits 1 with a message instead of a traceback.
- The skills call `uv run --project tools/trama trama …` instead of `uv run trama …`, which fails at the scaffold root because the only `pyproject.toml` is in `tools/trama/`.
- The CI runs `make check` instead of repeating its commands, and gitleaks there scans the whole history instead of the last commit; it runs on every pull request, whatever its base, so stacked PRs are checked too; `make check` no longer regenerates the schemas, so stale ones fail the check (T-05).
- `make check` green again on `main`: unused imports and variable, missing type annotations and formatting in `projects.py` and `cli.py`; `psutil`, used by `trama agent wait`, is now a declared dependency (it crashed on a clean install), with `types-psutil` for mypy.
- `docs/commands.md` matches the CLI: `trama validate` and `trama approve` take a file, approvals are written to `.trama/approvals/<type>-<doc>-<date>.json` (not `spec.json`), and `trama verify-approvals` checks the hash and that no bot committed the approval (not "the requester").

### Added

- Repository skeleton: the `trama` Python package in `tools/trama/`, managed with uv, and smoke tests in `_trama_dev/tests/` (T-01).
- Root `AGENTS.md` with the agent rules for every scaffold, and a root `CLAUDE.md` that imports it, lists the commands and keeps the pointer to `_trama_dev/` (T-02).
- Claude Code permissions and sandbox in `.claude/settings.json` (approvals, secrets, push and network only to GitHub and PyPI), and a `.gitignore` that keeps secrets and `app/` out of git (T-03).
- JSON Schemas of the four contracts generated from the Pydantic models into `tools/trama/src/trama/schemas/` (approval, board, plan, spec), regenerable with `trama gen-schemas`; `trama validate` now reads Markdown plans (YAML frontmatter) as well as JSON/YAML, and invalid files fail naming the field and reason (T-06).
