"""RN-811: the scope guard in a project that adopted Trama in its own repository.

With ``[app] path = "."`` the app is the repository itself: ``app/`` is just a
folder (Next.js, Flutter, FastAPI), the code is what ``[app] code_paths``
matches, and the guard only acts on a task branch.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[3] / "hooks" / "scope_guard.py"


def _git(repo: Path, *args: str) -> None:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        timeout=30,
    )


def _project(tmp_path: Path, config: str, branch: str = "main") -> Path:
    root = tmp_path / "project"
    (root / ".trama").mkdir(parents=True)
    (root / "app").mkdir()
    (root / ".trama" / "config.toml").write_text(config)
    (root / "README.md").write_text("x\n")
    _git(root, "init", "-q", "-b", branch)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _edit(root: Path, rel: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "TRAMA_TEST_BRANCH"}
    env["CLAUDE_PROJECT_DIR"] = str(root)
    payload = {
        "tool_name": "Write",
        "tool_input": {"file_path": str(root / rel)},
        "cwd": str(root),
    }
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(root),
        env=env,
        timeout=30,
        check=False,
    )


IN_PLACE = '[app]\npath = "."\ncode_paths = ["app/**", "lib/**"]\n'


@pytest.mark.parametrize("rel", ["app/page.tsx", "lib/util.ts", "notes.txt"])
def test_rn811_in_place_outside_a_task_branch_lets_edits_through(
    tmp_path: Path, rel: str
) -> None:
    root = _project(tmp_path, IN_PLACE, branch="feat/compact-cards")
    result = _edit(root, rel)
    assert result.returncode == 0, result.stderr


def test_rn811_in_place_task_branch_without_plan_blocks_code(tmp_path: Path) -> None:
    root = _project(tmp_path, IN_PLACE, branch="t-003-1-compact-cards")
    result = _edit(root, "app/page.tsx")
    assert result.returncode == 2
    assert "No valid plan approval for task T-003-1" in result.stderr


def test_rn811_in_place_task_branch_lets_non_code_through(tmp_path: Path) -> None:
    root = _project(tmp_path, IN_PLACE, branch="t-003-1-compact-cards")
    assert _edit(root, "notes.txt").returncode == 0


def test_rn811_in_place_without_code_paths_treats_every_file_as_code(
    tmp_path: Path,
) -> None:
    root = _project(tmp_path, '[app]\npath = "."\n', branch="t-003-1-x")
    result = _edit(root, "notes.txt")
    assert result.returncode == 2
    assert "T-003-1" in result.stderr


def test_rn702_scaffold_default_still_guards_app_folder(tmp_path: Path) -> None:
    # No [app] path: the scaffold default, where app/ must be its own repository.
    root = _project(tmp_path, "[app]\n")
    result = _edit(root, "app/page.tsx")
    assert result.returncode == 2
    assert "app/ must be its own git repository" in result.stderr


def test_rn702_scaffold_follows_app_path(tmp_path: Path) -> None:
    root = _project(tmp_path, '[app]\npath = "product"\n')
    assert _edit(root, "app/page.tsx").returncode == 0
    result = _edit(root, "product/main.py")
    assert result.returncode == 2
    assert "product/ must be its own git repository" in result.stderr


def test_rn706_unreadable_config_blocks_code(tmp_path: Path) -> None:
    root = _project(tmp_path, "[app\n")
    result = _edit(root, "app/page.tsx")
    assert result.returncode == 2
    assert "config.toml" in result.stderr
