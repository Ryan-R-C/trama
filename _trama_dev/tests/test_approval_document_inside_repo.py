"""An approval names a document inside the repository (RN-504, RN-505, RN-706).

The stray ``.trama/approvals/plan-doc-2026-12-15.json`` on main points at a
pytest temporary folder on Windows: ``trama approve`` stored the absolute path
of a document outside the repository, and ``verify-approvals`` would hash any
file on the machine that such a path names.
"""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
from trama.approvals import compute_document_hash, verify_approvals
from trama.cli import main


def test_rn504_approve_refuses_document_outside_the_repository(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("content\n", encoding="utf-8")
    monkeypatch.chdir(repo)

    result = CliRunner().invoke(
        main, ["approve", "plan", str(outside), "--by", "Owner <o@example.com>"]
    )

    assert result.exit_code == 1
    assert "outside the repository" in result.output
    assert not (repo / ".trama" / "approvals").exists()


def test_rn504_approve_records_a_relative_path(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    doc = tmp_path / "docs" / "plan.md"
    doc.write_text("content\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(
        main, ["approve", "plan", str(doc), "--by", "Owner <o@example.com>"]
    )

    assert result.exit_code == 0, result.output
    (approval,) = (tmp_path / ".trama" / "approvals").glob("*.json")
    assert json.loads(approval.read_text(encoding="utf-8"))["document"] == (
        "docs/plan.md"
    )


def _write_approval(root: Path, document: str, sha256: str) -> None:
    approvals = root / ".trama" / "approvals"
    approvals.mkdir(parents=True, exist_ok=True)
    (approvals / "plan-doc-2026-12-23.json").write_text(
        json.dumps(
            {
                "version": 1,
                "type": "plan",
                "document": document,
                "sha256": sha256,
                "approved_by": "Owner <o@example.com>",
                "at": "2026-12-23T09:00:00-03:00",
                "origin": "local",
            }
        ),
        encoding="utf-8",
    )


def test_rn706_verify_approvals_rejects_absolute_document_path(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("content\n", encoding="utf-8")
    _write_approval(repo, outside.as_posix(), compute_document_hash(outside))

    problems = verify_approvals(repo)

    assert len(problems) == 1
    assert "outside the repository" in problems[0]


def test_rn706_verify_approvals_rejects_parent_traversal(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("content\n", encoding="utf-8")
    _write_approval(repo, "../outside.md", compute_document_hash(outside))

    problems = verify_approvals(repo)

    assert len(problems) == 1
    assert "outside the repository" in problems[0]
