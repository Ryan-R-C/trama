# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The code of a task and its review are now written by the `trama-implementar` and `trama-revisar` skills, as the roadmap asks (T-22, T-23), instead of Python stand-ins. `trama-implementar` writes the rule-named tests first and stops at files outside the task (RN-602, RN-604); `trama-revisar` runs the architecture and security reviewer subagents in parallel with a new `checklist.md` and consolidates `docs/reviews/<ID>.md` with a final `VERDICT` line (RN-606, RN-607).
- `trama review run` gives way to `trama review diff <ID>`, which prints the task's diff for the reviewers and still fails closed (RN-706), and `trama review check <ID>`, which exits 0 only when the report approves the task with no open `BLOCKER` finding (levels `BLOCKER`, `FIX` and `SUGGESTION`, spec section 2.5) and exactly one `VERDICT` line. `trama task show` also prints the task's acceptance criteria and tests.
- `trama init` copies the briefing unchanged to `docs/spec/00-briefing.md` and no longer derives objectives, rules or a plan from it; those come from `trama-entrevista`, `trama-regras` and `trama-plano`.

### Removed

- `trama implement task`, which wrote placeholder files with `pass` bodies; the keyword matcher that graded every diff in `trama review run`; and the briefing parser that invented the rule "The application must work correctly" when the briefing had none.

### Fixed

- RN-509: agents started by `trama agent spawn`, `multi` and `worktree` now really run with `TRAMA_AGENT=1` (the variable was set but never passed to Hermes), never receive `trama-aprovar` whoever starts them, and `trama agent skills` no longer offers it. Skills other than `trama-aprovar` no longer pre-allow `uv run trama *`, which included `trama approve`.
- RN-706: `trama review run` reads the diff from the app's own git in `app/` (RN-102) instead of the scaffold, which ignores that folder and always gave an empty diff and an "approved" verdict. An empty or unreadable diff, or a branch of another task, now fails without writing a report.
- `make check` green again on `main`: unused imports and variable, missing type annotations and formatting in `projects.py` and `cli.py`; `psutil`, used by `trama agent wait`, is now a declared dependency (it crashed on a clean install), with `types-psutil` for mypy.

### Added

- Repository skeleton: the `trama` Python package in `tools/trama/`, managed with uv, and smoke tests in `_trama_dev/tests/` (T-01).
- Root `AGENTS.md` with the agent rules for every scaffold, and a root `CLAUDE.md` that imports it, lists the commands and keeps the pointer to `_trama_dev/` (T-02).
- Claude Code permissions and sandbox in `.claude/settings.json` (approvals, secrets, push and network only to GitHub and PyPI), and a `.gitignore` that keeps secrets and `app/` out of git (T-03).
- JSON Schemas of the four contracts generated from the Pydantic models into `tools/trama/src/trama/schemas/` (approval, board, plan, spec), regenerable with `trama gen-schemas`; `trama validate` now reads Markdown plans (YAML frontmatter) as well as JSON/YAML, and invalid files fail naming the field and reason (T-06).
