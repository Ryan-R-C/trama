"""T-31 (partial): the pre-commit templates of the scaffold and the app (RN-708, RN-202)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCAFFOLD_TEMPLATE = ROOT / "templates" / "pre-commit-config.yaml"
APP_TEMPLATE = ROOT / "templates" / "app-pre-commit-config.yaml"
GITLEAKS = "https://github.com/gitleaks/gitleaks"


def _repos(template: Path) -> list[dict]:
    return yaml.safe_load(template.read_text(encoding="utf-8"))["repos"]


def _local_hooks(template: Path) -> list[dict]:
    return [h for r in _repos(template) if r["repo"] == "local" for h in r["hooks"]]


def _gitleaks_ids(template: Path) -> list[str]:
    return [
        h["id"] for r in _repos(template) if r["repo"] == GITLEAKS for h in r["hooks"]
    ]


def test_rn708_scaffold_precommit_runs_gitleaks_and_trama_validate() -> None:
    assert _gitleaks_ids(SCAFFOLD_TEMPLATE) == ["gitleaks"]
    hooks = _local_hooks(SCAFFOLD_TEMPLATE)
    assert sorted(h["entry"] for h in hooks) == [
        "trama validate approval",
        "trama validate board",
        "trama validate plan",
    ]
    assert {h["language"] for h in hooks} == {"system"}


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            ".trama/approvals/plan-003-limit-2026-12-14.json",
            ["trama validate approval"],
        ),
        (".trama/board.json", ["trama validate board"]),
        ("docs/plans/003-limit.md", ["trama validate plan"]),
        ("docs/plans/README.md", []),
        ("docs/spec/02-rules.md", []),
        (".trama/config.toml", []),
        ("app/x.json", []),
    ],
)
def test_rn202_scaffold_precommit_selects_each_contract_file(
    path: str, expected: list[str]
) -> None:
    hooks = _local_hooks(SCAFFOLD_TEMPLATE)

    assert [h["entry"] for h in hooks if re.search(h["files"], path)] == expected


def test_rn708_app_precommit_runs_gitleaks_and_scope_check() -> None:
    assert _gitleaks_ids(APP_TEMPLATE) == ["gitleaks"]
    (hook,) = _local_hooks(APP_TEMPLATE)
    assert hook["entry"] == "trama scope check --staged"
    assert hook["language"] == "system"
    assert hook["pass_filenames"] is False
    assert hook["always_run"] is True
