"""End to end: the deterministic main flow through the CLI.

Example spec -> gate 1 -> plan -> gate 2 -> task show -> implement -> review.
Assertions marked FINDING pin current behaviour that differs from the
specification; when the CLI changes, update them here.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner, Result
from trama.cli import main

REPO = Path(__file__).resolve().parents[2]
TASK = "T-001-1"

RULE = {
    "id": "RN-007",
    "rule": "Reject card over limit",
    "example": "Limit 100, charge 101: rejected",
    "expected_test": "test_rn007_rejects_card_over_limit",
    "source": "interview",
}
SPEC = {
    "briefing": "Refuse card payments above the card limit.",
    "objectives": ["Card limit"],
    "rules": [RULE],
}


def cli(*args: str, code: int = 0) -> Result:
    result = CliRunner().invoke(main, list(args))
    assert result.exit_code == code, f"{args}: {result.output}{result.exception!r}"
    return result


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def init_repo(repo: Path) -> None:
    repo.mkdir(exist_ok=True)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "Dev Example")
    git(repo, "config", "user.email", "dev@example.com")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def snapshot(folder: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in folder.glob("*") if p.is_file()}


def security_report(with_security: bool = True) -> str:
    reviewers = "trama-agent:architecture-reviewer"
    section = ""
    if with_security:
        reviewers += ", trama-agent:security-reviewer"
        rows = "".join(f"| {n} | item {n} | pass | |\n" for n in range(1, 11))
        section = (
            f"## Security\n\n| # | Item | Result | Note |\n|---|---|---|---|\n{rows}\n"
        )
    return (
        f"# Review {TASK}\n\nReviewers: {reviewers}\n\n{section}"
        "VERDICT: approved for PR\n"
    )


@pytest.fixture
def scaffold(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # The approver must come from the tmp repo's git config only.
    monkeypatch.delenv("TRAMA_AGENT", raising=False)
    monkeypatch.delenv("TRAMA_APPROVED_BY", raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "scaffold"
    init_repo(root)
    write(root / ".trama" / "config.toml", "[params]\nMAX_FILES_PER_TASK = 2\n")
    (root / ".trama" / "approvals").mkdir()
    write(root / ".gitignore", "app/\n")
    write(root / "docs" / "spec" / "spec.json", json.dumps(SPEC, indent=2) + "\n")
    monkeypatch.chdir(root)
    return root


def test_e2e_spec_to_review_check_main_flow(scaffold: Path) -> None:
    repo_approvals = snapshot(REPO / ".trama" / "approvals")
    spec = scaffold / "docs" / "spec" / "spec.json"
    spec_rel = "docs/spec/spec.json"

    # Step 1 — RN-202: the example spec is a valid contract.
    cli("board", "init")
    cli("validate", "spec", spec_rel)
    # FINDING (RN-203, RN-205): the spec is the docs/spec/ folder, but neither
    # `validate` nor the approval takes a folder; only one JSON file works.
    # Both refuse it as a usage error (exit 2).
    cli("validate", "spec", "docs/spec", code=2)
    folder = CliRunner().invoke(main, ["approve", "spec", "docs/spec"])
    assert folder.exit_code != 0

    # Step 2 — gate 1 (RN-501, RN-504).
    assert "no approvals" in cli("approvals", "status", "spec").output
    # FINDING (RN-501): `plan new` does not ask for an approved spec. It writes
    # to a throwaway folder here so the real plan is still 001.
    cli("plan", "new", "--spec", spec_rel, "--plans-dir", "ungated")

    cli("approve", "spec", spec_rel)
    status = cli("approvals", "status", "spec").output
    assert status.startswith("valid") and "Dev Example <dev@example.com>" in status
    cli("verify-approvals")

    # RN-505: editing the spec invalidates the approval; restoring revives it.
    original = spec.read_bytes()
    spec.write_bytes(original.replace(b"Card limit", b"Card limits"))
    assert cli("approvals", "status", "spec").output.startswith("invalid")
    assert "hash mismatch" in cli("verify-approvals", code=1).output
    # RN-203: line endings and trailing spaces do not count.
    spec.write_bytes(original.replace(b"\r\n", b"\n").replace(b"\n", b"  \r\n"))
    cli("verify-approvals")
    spec.write_bytes(original)
    assert cli("approvals", "status", "spec").output.startswith("valid")

    # Step 3 — plan (RN-204, RN-602), then gate 2 (RN-506).
    cli("plan", "new", "--spec", spec_rel, "--title", "Card limit")
    plan_rel = "docs/plans/001-card-limit.md"
    cli("validate", "plan", plan_rel)
    # FINDING (RN-203): the plan's spec_sha256 hashes a re-serialised spec, so
    # it never matches the hash recorded by the spec approval.
    (approval,) = (scaffold / ".trama" / "approvals").glob("spec-*.json")
    approved_sha = json.loads(approval.read_text(encoding="utf-8"))["sha256"]
    assert approved_sha not in (scaffold / plan_rel).read_text(encoding="utf-8")
    # FINDING (roadmap T-11): `plan new` creates no card; `board add` does.
    assert TASK not in cli("board", "show").output
    cli("board", "add", "--title", "Reject card over limit", "--plan", plan_rel)
    assert f"[{TASK}]" in cli("board", "show").output

    assert "no approvals" in cli("approvals", "status", "plan").output
    cli("approve", "plan", plan_rel)
    assert cli("approvals", "status", "plan").output.startswith("valid")
    cli("verify-approvals")

    # Step 4 — task show (RN-201): everything comes from the files.
    shown = cli("task", "show", TASK, "--plan", plan_rel).output
    for expected in (
        f"[{TASK}] Reject card over limit",
        "Layer: model",
        "Status: Ideas",
        "app/models/reject-card-over-limit.py",
        "tests/models/test_reject-card-over-limit.py",
        RULE["example"],
        "test_rn007_rejects_card_over_limit",
    ):
        assert expected in shown

    # Step 5 — implement (RN-102, RN-601, RN-603).
    app = scaffold / "app"
    init_repo(app)
    write(app / "README.md", "app\n")
    git(app, "add", "-A")
    git(app, "commit", "-m", "chore: start")
    cli("board", "move", TASK, "In Progress", code=1)  # no skipping columns
    # FINDING (section 2.3, RN-603): the move checks only the column order, not
    # its requirement: the task branch does not exist yet at "In Progress".
    for column in ("Spec", "Plan", "Approved", "In Progress"):
        cli("board", "move", TASK, column)
    git(app, "switch", "-c", "t-001-1-reject-card-over-limit")
    write(app / "app" / "models" / "card.py", "LIMIT = 100\n")
    git(app, "add", "-A")
    git(app, "commit", "-m", "feat: card limit")
    status = cli("implement", "status", "--plan", plan_rel).output
    assert f"[{TASK}] Reject card over limit — In Progress (2 files)" in status

    # Step 6 — review (RN-606, RN-607, RN-706).
    assert "+LIMIT = 100" in cli("review", "diff", TASK).output
    assert "No review report" in cli("review", "check", TASK, code=1).output
    report = scaffold / "docs" / "reviews" / f"{TASK}.md"
    write(report, security_report(with_security=False))
    assert "security" in cli("review", "check", TASK, code=1).output
    write(report, security_report())
    assert "approved for PR" in cli("review", "check", TASK).output
    cli("board", "move", TASK, "Review")

    # RN-509: nothing was written to the repository's own approvals.
    assert snapshot(REPO / ".trama" / "approvals") == repo_approvals
