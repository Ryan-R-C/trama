"""T-14: plan approval records scope per task (hook contract).

Roadmap criteria: ``trama approve plan`` writes scope per task to approval file;
edits outside the allowed list are blocked with the list in message
(hook scope_guard, PreToolUse).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml
from trama.approvals import record_approval
from trama.cli_helpers import load_plan_document

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "scope_guard.py"
PLAN_REL = "docs/plans/003-limitar-cartoes-por-coluna.md"
APPROVED_AT = "2026-12-14T16:40:00-03:00"


def _write_plan(root: Path) -> Path:
    plan = root / PLAN_REL
    plan.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "id": "003",
        "title": "Limit cartões por coluna",
        "spec_sha256": "a" * 64,
        "rn": ["RN-07"],
        "tasks": [
            {
                "id": "T-003-1",
                "title": "Recusar cartão em coluna cheia",
                "layer": "service",
                "files": [
                    "app/services/column_service.py",
                    "tests/services/test_column_service.py",
                ],
                "acceptance": ["mover para coluna cheia falha com mensagem"],
                "tests": ["test_rn07_coluna_cheia_recusa"],
            }
        ],
        "risks": [],
    }
    plan.write_text(
        "---\n" + yaml.safe_dump(doc, sort_keys=False) + "---\n\n# Plan\n",
        encoding="utf-8",
    )
    return plan


def _record_plan_approval(root: Path) -> Path:
    return record_approval(
        root=root,
        type="plan",
        document=PLAN_REL,
        approved_by="Ryan <r@exemplo.com>",
        origin="local",
        at=APPROVED_AT,
    )


def _run_hook(payload: dict, cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "TRAMA_TEST_BRANCH": "t-003-1-limitar-coluna"}
    env.pop("CLAUDE_PROJECT_DIR", None)
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(cwd),
        env=env,
        timeout=30,
        check=False,
    )


def test_load_plan_document_extracts_scope(tmp_path: Path) -> None:
    plan_path = _write_plan(tmp_path)
    plano = load_plan_document(plan_path)
    assert plano["tasks"][0]["files"] == [
        "app/services/column_service.py",
        "tests/services/test_column_service.py",
    ]


def test_plan_approval_records_scope_per_task(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    path = _record_plan_approval(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["type"] == "plan"
    scope = {t["id"]: t["files"] for t in data["scope_tasks"]}
    assert scope == {
        "T-003-1": [
            "app/services/column_service.py",
            "tests/services/test_column_service.py",
        ]
    }
    assert data["task"] == "T-003-1"


def test_hook_allows_edit_in_scope(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr


def test_hook_blocks_edit_out_of_scope_listing_allowed(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "app/api/v1/columns.py")},
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 2
    assert "app/services/column_service.py" in result.stderr


def test_hook_blocks_when_plan_changed_after_approval(tmp_path: Path) -> None:
    plan_path = _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    plan_path.write_text(
        plan_path.read_text(encoding="utf-8") + "\nChanged.\n", encoding="utf-8"
    )
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 2
    assert "modified" in result.stderr.lower() or "hash" in result.stderr.lower()


def _edit(root: Path, rel: str) -> subprocess.CompletedProcess[str]:
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(root / rel)},
        "cwd": str(root),
    }
    return _run_hook(payload, cwd=root)


def test_rn505_hook_uses_the_latest_approval_whose_plan_hash_matches(
    tmp_path: Path,
) -> None:
    # The first approval's `at` sorts later as text, but is the older instant
    # (18:00Z against 19:40Z). The plan then gains a file and is approved
    # again: the newer approval, the one whose hash matches, must decide.
    plan_path = _write_plan(tmp_path)
    record_approval(
        root=tmp_path,
        type="plan",
        document=PLAN_REL,
        approved_by="Ryan <r@exemplo.com>",
        origin="local",
        at="2026-12-14T23:00:00+05:00",
    )
    doc = yaml.safe_load(plan_path.read_text(encoding="utf-8").split("---\n")[1])
    doc["tasks"][0]["files"].append("app/services/limits.py")
    plan_path.write_text(
        "---\n" + yaml.safe_dump(doc, sort_keys=False) + "---\n\n# Plan\n",
        encoding="utf-8",
    )
    _record_plan_approval(tmp_path)  # 2026-12-14T16:40:00-03:00, i.e. 19:40Z

    result = _edit(tmp_path, "app/services/limits.py")

    assert result.returncode == 0, result.stderr


def test_rn505_hook_blocks_when_the_approved_plan_is_missing(tmp_path: Path) -> None:
    plan_path = _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    plan_path.unlink()

    result = _edit(tmp_path, "app/services/column_service.py")

    assert result.returncode == 2
    assert PLAN_REL in result.stderr


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True
    )


def _repo(path: Path, branch: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-q", "-b", branch)
    _git(path, "config", "user.email", "t@exemplo.com")
    _git(path, "config", "user.name", "T")
    (path / "README.md").write_text("x\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-q", "-m", "init")


def _edit_with_real_branches(root: Path, rel: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ}
    for name in (
        "TRAMA_TEST_BRANCH",
        "CLAUDE_PROJECT_DIR",
        "GIT_DIR",
        "GIT_INDEX_FILE",
    ):
        env.pop(name, None)
    payload = {
        "tool_name": "Edit",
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


def test_rn702_hook_reads_the_task_from_the_app_branch(tmp_path: Path) -> None:
    # The scaffold stays on main; the task branch is the app's (RN-601, RN-702).
    _repo(tmp_path, "main")
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    _repo(tmp_path / "app", "t-003-1-limitar-coluna")

    result = _edit_with_real_branches(tmp_path, "app/services/column_service.py")

    assert result.returncode == 0, result.stderr


def test_rn702_hook_blocks_when_the_app_is_on_main(tmp_path: Path) -> None:
    # A task-like branch in the scaffold is not enough.
    _repo(tmp_path, "t-003-1-limitar-coluna")
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    _repo(tmp_path / "app", "main")

    result = _edit_with_real_branches(tmp_path, "app/services/column_service.py")

    assert result.returncode == 2
    assert "main" in result.stderr


def test_rn702_hook_blocks_when_app_has_no_repository(tmp_path: Path) -> None:
    # Without app/.git, git would answer with the scaffold's branch.
    _repo(tmp_path, "t-003-1-limitar-coluna")
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    (tmp_path / "app").mkdir()

    result = _edit_with_real_branches(tmp_path, "app/services/column_service.py")

    assert result.returncode == 2


def test_rn203_hook_allows_edit_after_only_line_endings_and_final_blank_lines_changed(
    tmp_path: Path,
) -> None:
    plan = _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    lines = plan.read_text(encoding="utf-8").splitlines()
    plan.write_bytes(
        ("".join(f"{line}  \r\n" for line in lines) + "\r\n\r\n").encode("utf-8")
    )
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr


def test_rn706_hook_blocks_when_the_approved_plan_is_no_longer_utf8(
    tmp_path: Path,
) -> None:
    # An invalid byte where the approved plan had U+FFFD: a replacing decoder
    # would hash both the same and let the edit through.
    plan = _write_plan(tmp_path)
    plan.write_text(
        plan.read_text(encoding="utf-8") + "note: \ufffd\n", encoding="utf-8"
    )
    _record_plan_approval(tmp_path)
    plan.write_bytes(plan.read_bytes().replace("\ufffd".encode(), b"\xff"))
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 2, result.stderr
