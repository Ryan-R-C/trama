"""``trama doctor``: what a project needs for Trama to work (T-31, RN-813).

Each finding is ``ok``, ``warn`` or ``fail``; any ``fail`` makes the command
exit 1. The checks come from the six repositories that adopted Trama in place
(plan of 02/01/2027): a Stop check that cannot run, the plugin pinned to a ref
other than the CLI's version, a project hook that repeats a plugin guard, a
rules index out of date, and an adoption in place without ``code_paths``.
The command only reads; it never writes and never reaches the network.
"""

from __future__ import annotations

import json
import shutil
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from . import __version__
from .spec_index import DEFAULT_INDEX, SpecIndexError, check_index

Level = Literal["ok", "warn", "fail"]

# The plugin's guards and the hook events they use (hooks/hooks.json).
PLUGIN_GUARDS = {
    "Stop": "the Stop check (hooks/final_check.py)",
    "PreToolUse": "the scope and secrets guards",
    "PostToolUse": "the formatter",
}


@dataclass(frozen=True)
class Finding:
    level: Level
    topic: str
    message: str


def _config(root: Path) -> tuple[dict[str, Any] | None, list[Finding]]:
    path = root / ".trama" / "config.toml"
    if not path.is_file():
        return None, [Finding("fail", "config", ".trama/config.toml does not exist")]
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")), []
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return None, [Finding("fail", "config", f".trama/config.toml: {exc}")]


def _check_findings(app: dict[str, Any]) -> list[Finding]:
    command = app.get("check_command", "")
    steps = app.get("check")
    if steps is not None and isinstance(command, str) and command.strip():
        return [
            Finding(
                "fail", "check", "use [app] check_command or [[app.check]], not both"
            )
        ]
    if steps is None:
        if not isinstance(command, str) or not command.strip():
            return [
                Finding(
                    "warn",
                    "check",
                    "no [app] check_command: the Stop hook checks nothing (RN-803)",
                )
            ]
        return [Finding("ok", "check", f"check_command runs in the shell: {command}")]
    if not isinstance(steps, list) or not steps:
        return [Finding("fail", "check", "[[app.check]] must be a list of steps")]
    findings = []
    for number, step in enumerate(steps, start=1):
        run = step.get("run") if isinstance(step, dict) else None
        if (
            not isinstance(run, list)
            or not run
            or not all(isinstance(p, str) and p for p in run)
        ):
            findings.append(
                Finding(
                    "fail",
                    "check",
                    f"[[app.check]] step {number}: run must be a list of strings",
                )
            )
        elif shutil.which(run[0]) is None:
            findings.append(
                Finding(
                    "warn",
                    "check",
                    f"[[app.check]] step {number}: '{run[0]}' is not on PATH here",
                )
            )
        else:
            findings.append(
                Finding("ok", "check", f"[[app.check]] step {number}: {' '.join(run)}")
            )
    return findings


def _adoption_findings(app: dict[str, Any]) -> list[Finding]:
    path = app.get("path", "app")
    if not isinstance(path, str):
        return [Finding("fail", "adoption", "[app] path must be a string")]
    if path.strip().strip("/") not in ("", "."):
        return [Finding("ok", "adoption", f"scaffold: the app is {path}/ (RN-102)")]
    code_paths = app.get("code_paths", [])
    if not code_paths:
        return [
            Finding(
                "warn",
                "adoption",
                "in place (RN-811) without [app] code_paths: every file counts as code "
                "on a task branch",
            )
        ]
    return [
        Finding("ok", "adoption", f"in place (RN-811), code: {', '.join(code_paths)}")
    ]


def _settings_findings(root: Path) -> list[Finding]:
    path = root / ".claude" / "settings.json"
    if not path.is_file():
        return [
            Finding(
                "warn", "plugin", ".claude/settings.json does not declare the plugin"
            )
        ]
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [Finding("fail", "plugin", f".claude/settings.json: {exc}")]
    findings = []
    enabled = settings.get("enabledPlugins", {}) or {}
    if not enabled.get("trama-agent@trama"):
        findings.append(Finding("warn", "plugin", "trama-agent@trama is not enabled"))
    source = ((settings.get("extraKnownMarketplaces") or {}).get("trama") or {}).get(
        "source"
    ) or {}
    ref = source.get("ref")
    expected = f"trama-agent-v{__version__}"
    if not source:
        findings.append(
            Finding(
                "warn", "plugin", "no 'trama' marketplace in extraKnownMarketplaces"
            )
        )
    elif ref and ref != expected:
        findings.append(
            Finding(
                "warn",
                "plugin",
                f"the plugin is pinned to {ref} and this CLI is {__version__}; "
                f"pin {expected} once that tag exists, so plugin and CLI match (RN-912)",
            )
        )
    else:
        findings.append(
            Finding("ok", "plugin", f"marketplace ref: {ref or 'default branch'}")
        )
    hooks = settings.get("hooks", {}) or {}
    for event, guard in PLUGIN_GUARDS.items():
        if hooks.get(event):
            findings.append(
                Finding(
                    "warn",
                    "hooks",
                    f"the project has its own {event} hook; the plugin already runs {guard}, "
                    "so both run",
                )
            )
    return findings


def _index_findings(root: Path) -> list[Finding]:
    if not (root / DEFAULT_INDEX).is_file():
        return []
    try:
        results = check_index(root)
    except SpecIndexError:
        return []  # a spec, not an index
    findings = []
    for result in results:
        if result.problem:
            findings.append(
                Finding("fail", "index", f"{result.row.source}: {result.problem}")
            )
        elif result.stale:
            findings.append(
                Finding(
                    "fail",
                    "index",
                    f"{result.row.source} changed; run `trama spec sync` and approve the spec again",
                )
            )
    if not findings:
        findings.append(
            Finding(
                "ok", "index", f"{DEFAULT_INDEX} matches its {len(results)} source(s)"
            )
        )
    return findings


def run_doctor(root: Path) -> list[Finding]:
    config, findings = _config(root)
    if config is None:
        return findings
    app = config.get("app", {})
    if not isinstance(app, dict):
        return [Finding("fail", "config", "[app] must be a table")]
    findings += _check_findings(app)
    findings += _adoption_findings(app)
    findings += _settings_findings(root)
    findings += _index_findings(root)
    return findings
