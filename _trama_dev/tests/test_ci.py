"""T-05: the CI runs the same checks as ``make check`` (RN-708).

The ``main`` ruleset requires the status check named ``check``, so the job
name is part of the branch protection: renaming it would leave ``main``
unprotected without any error.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "check.yml"
MAKEFILE = ROOT / "Makefile"


def _workflow() -> dict[Any, Any]:
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _steps() -> list[dict[str, Any]]:
    steps = _workflow()["jobs"]["check"]["steps"]
    assert isinstance(steps, list)
    return steps


def test_t05_workflow_runs_on_every_pull_request_and_on_push_to_main() -> None:
    # PyYAML reads the bare key ``on`` as the boolean True.
    triggers = _workflow()[True]
    # No branch filter on pull_request: a PR stacked on another branch is
    # checked too, not only PRs whose base is main.
    assert "pull_request" in triggers
    pull_request = triggers["pull_request"] or {}
    assert "branches" not in pull_request
    assert "branches-ignore" not in pull_request
    assert triggers["push"]["branches"] == ["main"]


def test_t05_job_keeps_the_name_the_ruleset_requires() -> None:
    assert list(_workflow()["jobs"]) == ["check"]


def test_rn708_ci_runs_make_check() -> None:
    runs = [step.get("run", "") for step in _steps()]
    assert any(
        line.strip() == "make check" for run in runs for line in run.splitlines()
    )


def test_rn708_gitleaks_in_ci_sees_the_whole_history() -> None:
    checkout = next(
        s for s in _steps() if str(s.get("uses", "")).startswith("actions/checkout@")
    )
    assert checkout["with"]["fetch-depth"] == 0


def test_t05_make_check_does_not_rewrite_files() -> None:
    # ``check`` must report stale schemas (test_schemas.py), not regenerate them.
    check_line = next(
        line
        for line in MAKEFILE.read_text(encoding="utf-8").splitlines()
        if line.startswith("check:")
    )
    assert "gen-schemas" not in check_line
