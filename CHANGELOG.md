# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Repository skeleton: the `trama` Python package in `tools/trama/`, managed with uv, and smoke tests in `_trama_dev/tests/` (T-01).
- Root `AGENTS.md` with the agent rules for every scaffold, and a root `CLAUDE.md` that imports it, lists the commands and keeps the pointer to `_trama_dev/` (T-02).
- Claude Code permissions and sandbox in `.claude/settings.json` (approvals, secrets, push and network only to GitHub and PyPI), and a `.gitignore` that keeps secrets and `app/` out of git (T-03).
- `make check` with ruff (lint and format), mypy strict, pytest, import-linter and gitleaks; ruff, mypy and import-linter config; a pre-commit config with gitleaks and ruff (T-04).
