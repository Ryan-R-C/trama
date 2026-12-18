# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Claude Code plugin skeleton (T-46, RN-909): the repository is now the plugin `trama-agent` and the marketplace `trama` (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`). The ten skills moved from `tools/trama/src/trama/skills/*/SKILL.md` to `skills/<name>/SKILL.md` with English names (`interview`, `rules`, `architecture`, `plan`, `board`, `approve`, `implement`, `review`, `orchestrate`, `agent`), shown as `/trama-agent:<name>`, and call each other by those names. `_trama_dev/tests/test_plugin_layout.py` checks the manifests, versions, names, sizes and folder contents. `trama agent` now refuses the approval skill under its plugin names too (`approve`, `trama-agent:approve`), and `agent` became human-only like `approve` (RN-509, RN-910). `docs/commands.md` and `AGENTS.md` use the plugin names.
- Entry skill `using-trama` and the plugin's start-of-session hook (T-47, RN-910, RN-911). `hooks/hooks.json` runs `hooks/session-start` on `startup|clear|compact`, with `python3`, then `python`, then `py -3`, and a 10-second timeout. The project folder is the session folder or its nearest ancestor with `.trama/`. At the project root the hook puts `using-trama` in the session context; in a subfolder it asks to open the session at the root; in the Trama base repository (`_trama_dev/`) it points to `_trama_dev/CLAUDE.md`; outside any project it adds one short line; if the skill can't be read it says so. `using-trama` reads the spec, plan, approvals and board and routes each product request to the skill for its stage; at a human gate it only gives the command to type. `implement` and `review` can now be invoked by the model, because they neither push nor approve; `approve` and `agent` stay human-only. Plugin and package version 0.1.0, so installed plugins update; the repositories that use Trama pin the plugin to the tag `trama-agent-v0.1.0`, created after this merges. `.gitattributes` keeps `skills/` and `hooks/` in LF. `_trama_dev/tests/test_entry_skill.py` covers the routing table, the gates, every hook case and the interpreter fallback.

### Fixed

- `make check` green again on `main`: unused imports and variable, missing type annotations and formatting in `projects.py` and `cli.py`; `psutil`, used by `trama agent wait`, is now a declared dependency (it crashed on a clean install), with `types-psutil` for mypy.

### Added

- Repository skeleton: the `trama` Python package in `tools/trama/`, managed with uv, and smoke tests in `_trama_dev/tests/` (T-01).
- Root `AGENTS.md` with the agent rules for every scaffold, and a root `CLAUDE.md` that imports it, lists the commands and keeps the pointer to `_trama_dev/` (T-02).
- Claude Code permissions and sandbox in `.claude/settings.json` (approvals, secrets, push and network only to GitHub and PyPI), and a `.gitignore` that keeps secrets and `app/` out of git (T-03).
- JSON Schemas of the four contracts generated from the Pydantic models into `tools/trama/src/trama/schemas/` (approval, board, plan, spec), regenerable with `trama gen-schemas`; `trama validate` now reads Markdown plans (YAML frontmatter) as well as JSON/YAML, and invalid files fail naming the field and reason (T-06).
