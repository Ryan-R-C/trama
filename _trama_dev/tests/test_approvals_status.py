"""Approval status tests."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
from trama.cli import main


def write_approval(path: Path, data: dict):
    path.write_text(json.dumps(data), encoding="utf-8")


def test_cli_approvals_status_none(tmp_path):
    runner = CliRunner()
    result = runner.invoke(
        main, ["approvals", "status", "plan", "--root", str(tmp_path)]
    )
    assert result.exit_code == 0
    assert "no approvals registered" in result.output


def test_cli_approvals_status_valid(tmp_path):
    from trama.approvals import compute_document_hash

    runner = CliRunner()
    doc = tmp_path / "plan.md"
    doc.write_text("content")

    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    approval_path = approvals_dir / "plan-plan-2024-01-01.json"
    write_approval(
        approval_path,
        {
            "version": 1,
            "type": "plan",
            "document": "plan.md",
            "sha256": compute_document_hash(doc),
            "approved_by": "Dev <dev@email.com>",
            "at": "2024-01-01T00:00:00Z",
            "origin": "local",
        },
    )

    result = runner.invoke(
        main, ["approvals", "status", "plan", "--root", str(tmp_path)]
    )
    assert result.exit_code == 0
    assert result.output.startswith("valid — ")


def test_cli_approvals_status_invalid(tmp_path):
    from trama.approvals import compute_document_hash

    runner = CliRunner()
    doc = tmp_path / "plan.md"
    doc.write_text("changed content")

    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-plan-2024-01-01.json",
        {
            "version": 1,
            "type": "plan",
            "document": "plan.md",
            "sha256": compute_document_hash(doc),
            "approved_by": "Dev <dev@email.com>",
            "at": "2024-01-01T00:00:00Z",
            "origin": "local",
        },
    )
    # Change doc so hash mismatches
    doc.write_text("modified content")

    result = runner.invoke(
        main, ["approvals", "status", "plan", "--root", str(tmp_path)]
    )
    assert result.exit_code == 0
    assert result.output.startswith("invalid — ")


def _approval(sha256: str, document: str = "plan.md") -> dict:
    return {
        "version": 1,
        "type": "plan",
        "document": document,
        "sha256": sha256,
        "approved_by": "Dev <dev@email.com>",
        "at": "2024-01-01T00:00:00Z",
        "origin": "local",
    }


def _status(root: Path) -> str:
    result = CliRunner().invoke(
        main, ["approvals", "status", "plan", "--root", str(root)]
    )
    assert result.exit_code == 0, result.output
    return result.output


def test_rn505_status_valid_line_starts_with_valid(tmp_path):
    """'invalid' also contains 'valid': the line must start with 'valid —'."""
    from trama.approvals import compute_document_hash

    doc = tmp_path / "plan.md"
    doc.write_text("content", encoding="utf-8")
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-plan-2024-01-01.json",
        _approval(compute_document_hash(doc)),
    )

    assert _status(tmp_path).startswith("valid — plan.md approved by Dev")


def test_rn505_status_says_document_changed_after_approval(tmp_path):
    from trama.approvals import compute_document_hash

    doc = tmp_path / "plan.md"
    doc.write_text("approved content", encoding="utf-8")
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-plan-2024-01-01.json",
        _approval(compute_document_hash(doc)),
    )
    doc.write_text("edited after approval", encoding="utf-8")

    output = _status(tmp_path)
    assert output.startswith("invalid — plan.md")
    assert "changed after approval" in output


def test_rn505_status_says_document_missing(tmp_path):
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-plan-2024-01-01.json",
        _approval("0" * 64),
    )

    output = _status(tmp_path)
    assert output.startswith("invalid — plan.md")
    assert "missing" in output
    assert "changed after approval" not in output


def test_rn706_status_without_document_field_is_invalid(tmp_path):
    """An approval naming no document must not hash the root folder and crash."""
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-x-2024-01-01.json",
        _approval("0" * 64, document=""),
    )

    output = _status(tmp_path)
    assert output.startswith("invalid")
    assert "names no document" in output


def test_rn505_status_orders_approvals_by_instant(tmp_path):
    """The older approval's `at` sorts later as text (18:00Z against 19:40Z)."""
    from trama.approvals import compute_document_hash

    doc = tmp_path / "plan.md"
    doc.write_text("content v2", encoding="utf-8")
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    older = _approval("0" * 64) | {"at": "2026-12-14T23:00:00+05:00"}
    newer = _approval(compute_document_hash(doc)) | {"at": "2026-12-14T16:40:00-03:00"}
    write_approval(approvals_dir / "plan-plan-2026-12-14.json", older)
    write_approval(approvals_dir / "plan-plan-2026-12-14-2.json", newer)

    assert _status(tmp_path).startswith("valid — plan.md approved by Dev")


def test_rn706_status_with_a_non_text_at_has_no_traceback(tmp_path):
    from trama.approvals import compute_document_hash

    doc = tmp_path / "plan.md"
    doc.write_text("content", encoding="utf-8")
    approvals_dir = tmp_path / ".trama" / "approvals"
    approvals_dir.mkdir(parents=True)
    write_approval(
        approvals_dir / "plan-plan-a.json", _approval("0" * 64) | {"at": 20261214}
    )
    write_approval(
        approvals_dir / "plan-plan-b.json", _approval(compute_document_hash(doc))
    )

    assert _status(tmp_path).startswith("valid — plan.md approved by Dev")


def test_rn203_status_stays_valid_after_blank_lines_at_the_end(tmp_path):
    from trama.approvals import record_approval

    doc = tmp_path / "plan.md"
    doc.write_text("content\n", encoding="utf-8")
    record_approval(
        root=tmp_path,
        type="plan",
        document="plan.md",
        approved_by="Dev <dev@email.com>",
        origin="local",
    )
    doc.write_text("content\n\n\n", encoding="utf-8")

    assert _status(tmp_path).startswith("valid — ")
