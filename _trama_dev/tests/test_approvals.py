"""Approval tests (T-12, RN-503)."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
from trama.approvals import compute_document_hash, record_approval
from trama.cli import main
from trama.contracts.approval import Approval


def make_doc(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_compute_document_hash_normalizes(tmp_path):
    doc = make_doc(tmp_path / "doc.md", "  line one\r\n  line two  \r\n")
    h1 = compute_document_hash(doc)
    h2 = compute_document_hash(tmp_path / "doc.md")
    assert h1 == h2
    assert len(h1) == 64


def test_record_approval_creates_file(tmp_path):
    make_doc(tmp_path / "plan.md", "content")
    root = tmp_path
    path = record_approval(
        root=root,
        type="plan",
        document="plan.md",
        approved_by="Dev <dev@email.com>",
        origin="local",
    )
    assert path.exists()
    data = json.loads(path.read_text())
    assert data["type"] == "plan"
    assert data["document"] == "plan.md"
    assert data["approved_by"] == "Dev <dev@email.com>"
    assert len(data["sha256"]) == 64


def test_record_approval_scope_tasks(tmp_path):
    make_doc(tmp_path / "plan.md", "content")
    root = tmp_path
    path = record_approval(
        root=root,
        type="plan",
        document="plan.md",
        approved_by="Dev <dev@email.com>",
        origin="local",
        task="T-001-1",
        scope_tasks=[{"id": "T-001-1", "files": ["app/models/user.py"]}],
    )
    data = json.loads(path.read_text())
    assert data["task"] == "T-001-1"
    assert data["scope_tasks"][0]["files"] == ["app/models/user.py"]


def test_approval_model_dump():
    approval = Approval(
        version=1,
        type="plan",
        document="docs/plans/001-plano.md",
        sha256="a" * 64,
        approved_by="dev <dev@email.com>",
        at="2024-01-01T00:00:00Z",
        origin="local",
    )
    d = approval.model_dump()
    assert d["type"] == "plan"
    assert d["document"] == "docs/plans/001-plano.md"
    assert d["approved_by"] == "dev <dev@email.com>"
    assert d["task"] == ""


def test_validate_approval_file(tmp_path):
    path = tmp_path / "approval.json"
    data = {
        "version": 1,
        "type": "plan",
        "document": "plan.md",
        "sha256": "a" * 64,
        "approved_by": "dev",
        "at": "2024-01-01T00:00:00Z",
        "origin": "local",
    }
    path.write_text(json.dumps(data))
    from trama.contracts.approval import Approval

    Approval.model_validate(data)


def test_cli_approve_recorded(tmp_path, monkeypatch):
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=str(tmp_path)):
        doc = tmp_path / "doc.md"
        doc.write_text("content")

        result = runner.invoke(
            main,
            ["approve", "plan", str(doc), "--by", "Dev <dev@email.com>"],
        )
        assert result.exit_code == 0
        assert "approval recorded" in result.output


def test_cli_verify_approvals_none(tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, ["verify-approvals", "--root", str(tmp_path)])
    assert result.exit_code == 0
