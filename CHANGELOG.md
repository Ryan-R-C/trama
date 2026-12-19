# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The security review is now a required layer of the code review (RN-606, RN-607): the security reviewer must run from the plugin, the review report must list it and carry a security section, and `trama review check` must refuse a report without them. The security checklist grows from six to ten items, adding personal data, least-privilege tokens and permissions, dependency audits, dangerous commands in hooks and workflows, and prompt injection from content read from outside. Roadmap task T-53 implements it, right after T-48.
- Specification and roadmap now plan Trama as a Claude Code plugin with an entry skill, `using-trama`, that routes each request to the right skill (owner's decision of 18/12/2026): RN-107, RN-901 and RN-905 amended, RN-909 to RN-912 added, tasks T-46 to T-52 added, and `_trama_dev/CLAUDE.md` tells new sessions to continue that way. The plan is in `_trama_dev/docs/plano-plugin.md`.

### Fixed

- The CI runs `make check` instead of repeating its commands, and gitleaks there scans the whole history instead of the last commit; it runs on every pull request, whatever its base, so stacked PRs are checked too; `make check` no longer regenerates the schemas, so stale ones fail the check (T-05).
- `make check` green again on `main`: unused imports and variable, missing type annotations and formatting in `projects.py` and `cli.py`; `psutil`, used by `trama agent wait`, is now a declared dependency (it crashed on a clean install), with `types-psutil` for mypy.

### Added

- Repository skeleton: the `trama` Python package in `tools/trama/`, managed with uv, and smoke tests in `_trama_dev/tests/` (T-01).
- Root `AGENTS.md` with the agent rules for every scaffold, and a root `CLAUDE.md` that imports it, lists the commands and keeps the pointer to `_trama_dev/` (T-02).
- Claude Code permissions and sandbox in `.claude/settings.json` (approvals, secrets, push and network only to GitHub and PyPI), and a `.gitignore` that keeps secrets and `app/` out of git (T-03).
- JSON Schemas of the four contracts generated from the Pydantic models into `tools/trama/src/trama/schemas/` (approval, board, plan, spec), regenerable with `trama gen-schemas`; `trama validate` now reads Markdown plans (YAML frontmatter) as well as JSON/YAML, and invalid files fail naming the field and reason (T-06).
