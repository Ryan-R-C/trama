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
    assert "valid" in result.output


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
    assert "invalid" in result.output
