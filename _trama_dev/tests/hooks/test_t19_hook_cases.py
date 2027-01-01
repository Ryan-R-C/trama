"""T-19: every hook case of the roadmap, driven by ``payloads/*.json``.

Each payload names its roadmap case, the hook, the scenario to build in
``tmp_path``, the hook input (``{root}`` is the temporary scaffold) and the
exact exit code or codes. The hook runs as Claude Code runs it: a subprocess
that reads stdin.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

# The fixtures live one folder up; this works wherever pytest starts.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_scope_hook import (
    PLAN_REL,
    _record_plan_approval,
    _repo,
    _write_plan,
)

ROOT = Path(__file__).resolve().parents[3]
HOOKS = ROOT / "hooks"
ROADMAP = ROOT / "_trama_dev" / "docs" / "roadmap.md"
ROADMAP_HEADING = "**Casos de teste dos hooks (T-19)**"
PAYLOADS = sorted((Path(__file__).parent / "payloads").glob("*.json"))

TASK_BRANCH = "t-003-1-limitar-coluna"
TASK_FILES = [
    "app/services/column_service.py",
    "tests/services/test_column_service.py",
]
# What would point the hook, or git, somewhere other than the temporary scaffold.
DROPPED_VARS = (
    "TRAMA_TEST_BRANCH",
    "CLAUDE_PROJECT_DIR",
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
)
COMMON_KEYS = {"case", "hook", "scenario", "stdin", "stderr_contains"}
SINGLE_RUN_KEYS = COMMON_KEYS | {"expected_exit"}
REPEATED_KEYS = COMMON_KEYS | {"repeat", "expected_exits", "warning_contains"}


def _scaffold(root: Path, branch: str = TASK_BRANCH, approve: bool = True) -> Path:
    """A scaffold with a plan and its task, and the app in its own repository."""
    (root / ".trama").mkdir(parents=True)
    plan = _write_plan(root)
    if approve:
        _record_plan_approval(root)
    _repo(root / "app", branch)
    return plan


def _approved_plan_on_task_branch(root: Path) -> None:
    _scaffold(root)


def _no_approval(root: Path) -> None:
    _scaffold(root, approve=False)


def _plan_edited_after_approval(root: Path) -> None:
    plan = _scaffold(root)
    plan.write_text(plan.read_text(encoding="utf-8") + "\nChanged.\n", encoding="utf-8")


def _app_on_main(root: Path) -> None:
    _scaffold(root, branch="main")


def _stop_broken_check(root: Path) -> None:
    """The app has an uncommitted change and its check fails."""
    _scaffold(root)
    app = root / "app"
    (app / "check.py").write_text(
        "print('FAILED test_broken')\nraise SystemExit(1)\n", encoding="utf-8"
    )
    command = shlex.join([sys.executable, "check.py"])
    (root / ".trama" / "config.toml").write_text(
        f"[app]\ncheck_command = {json.dumps(command)}\n", encoding="utf-8"
    )


SCENARIOS: dict[str, Callable[[Path], None]] = {
    "approved_plan_on_task_branch": _approved_plan_on_task_branch,
    "no_approval": _no_approval,
    "plan_edited_after_approval": _plan_edited_after_approval,
    "app_on_main": _app_on_main,
    "stop_broken_check": _stop_broken_check,
}


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), path.name
    return data


def _fill(value: Any, root: str) -> Any:
    """``value`` with ``{root}`` replaced in every string."""
    if isinstance(value, str):
        return value.replace("{root}", root)
    if isinstance(value, dict):
        return {key: _fill(item, root) for key, item in value.items()}
    return value


@pytest.mark.parametrize("path", PAYLOADS, ids=lambda path: path.stem)
def test_t19_hook_case(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in DROPPED_VARS:
        monkeypatch.delenv(name, raising=False)
    # The user's git config (gpgsign, hooksPath, excludes) must not reach git.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")

    payload = _load(path)
    root = tmp_path.resolve() / "scaffold"
    SCENARIOS[payload["scenario"]](root)

    # A raw string is sent as it is, to reach the hook as malformed input.
    stdin = _fill(payload["stdin"], root.as_posix())
    if not isinstance(stdin, str):
        stdin = json.dumps(stdin)
    exits = payload.get("expected_exits", [payload.get("expected_exit")])
    assert len(exits) == payload.get("repeat", 1)
    warning = payload.get("warning_contains")

    for run, expected in enumerate(exits, start=1):
        result = subprocess.run(
            [sys.executable, str(HOOKS / payload["hook"])],
            input=stdin,
            capture_output=True,
            text=True,
            cwd=str(root),
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
            timeout=60,
            check=False,
        )
        where = f"run {run} of {len(exits)}\n{result.stderr}"
        assert result.returncode == expected, where
        assert "Traceback" not in result.stderr, where
        for text in payload["stderr_contains"]:
            assert text in result.stderr, where
        if warning is None:
            continue
        if expected == 0:
            # Stderr of a hook that exits 0 is not shown; systemMessage is.
            assert warning in result.stderr, where
            assert warning in json.loads(result.stdout)["systemMessage"], where
        else:
            assert warning not in result.stderr + result.stdout, where


def test_t19_every_roadmap_case_has_a_payload() -> None:
    section = ROADMAP.read_text(encoding="utf-8").split(ROADMAP_HEADING)[1]
    cases = re.findall(r"^- \[[ x]\] (.+)$", section.split("\n## ")[0], re.MULTILINE)
    assert len(cases) == 7

    payloads = [_load(path) for path in PAYLOADS]
    by_case: dict[int, list[dict[str, Any]]] = {}
    for path, payload in zip(PAYLOADS, payloads, strict=True):
        # An unknown or missing key would be an assertion silently not made.
        expected_keys = REPEATED_KEYS if "repeat" in payload else SINGLE_RUN_KEYS
        assert set(payload) == expected_keys, path.name
        assert (HOOKS / payload["hook"]).is_file(), path.name
        assert payload["scenario"] in SCENARIOS, path.name
        number = payload["case"]["number"]
        assert payload["case"]["text"] == cases[number - 1], path.name
        by_case.setdefault(number, []).append(payload)

    assert set(by_case) == set(range(1, 8))
    # Both halves of the two-part cases.
    for number in (1, 4):
        assert {p["expected_exit"] for p in by_case[number]} == {0, 2}, number
    assert {p["scenario"] for p in by_case[2]} == {
        "no_approval",
        "plan_edited_after_approval",
    }
    assert [p["expected_exits"] for p in by_case[6]] == [[2, 2, 2, 0]]
    # The block of case 1 must show the whole allowed list.
    blocked = next(p for p in by_case[1] if p["expected_exit"] == 2)
    assert set(TASK_FILES) <= set(blocked["stderr_contains"])
    assert PLAN_REL in json.dumps(by_case[2])
