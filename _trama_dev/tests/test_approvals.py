"""Approval tests (T-12, RN-503)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from click.testing import CliRunner
from trama.approvals import (
    compute_document_hash,
    latest_valid_approval,
    record_approval,
)
from trama.cli import main
from trama.contracts.approval import Approval


def make_doc(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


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


def test_rn203_approval_records_the_normalized_hash(tmp_path):
    make_doc(tmp_path / "plan.md", "content")
    path = record_approval(
        root=tmp_path,
        type="plan",
        document="plan.md",
        approved_by="Dev <dev@email.com>",
        origin="local",
    )
    data = json.loads(path.read_text())
    assert data["sha256"] == hashlib.sha256(b"content\n").hexdigest()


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
    monkeypatch.chdir(tmp_path)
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


def _write_plan_approval(root: Path, name: str, doc: Path, at: object, notes: str):
    """Write an approval file by hand, as two approvals on any day would leave."""
    approvals = root / ".trama" / "approvals"
    approvals.mkdir(parents=True, exist_ok=True)
    data = {
        "version": 1,
        "type": "plan",
        "document": doc.relative_to(root).as_posix(),
        "sha256": compute_document_hash(doc),
        "approved_by": "Dev <dev@email.com>",
        "at": at,
        "origin": "local",
        "notes": notes,
        "task": notes,
        "scope_tasks": [{"id": notes, "files": [f"app/{notes}.py"]}],
    }
    (approvals / f"plan-plan-{name}.json").write_text(json.dumps(data))


def test_rn505_latest_valid_approval_compares_instants_not_strings(tmp_path):
    # 2026-12-22T22:00-03:00 is 2026-12-23T01:00Z: later than 00:30Z,
    # although its string sorts first. The later approval (and its scope,
    # RN-510) must win.
    doc = make_doc(tmp_path / "plan.md", "content")
    _write_plan_approval(tmp_path, "a", doc, "2026-12-23T00:30:00+00:00", "T-001-1")
    _write_plan_approval(tmp_path, "b", doc, "2026-12-22T22:00:00-03:00", "T-001-2")

    latest = latest_valid_approval(tmp_path, "plan", doc)

    assert latest is not None
    assert latest["notes"] == "T-001-2"
    assert latest["scope_tasks"][0]["files"] == ["app/T-001-2.py"]


def test_rn505_latest_valid_approval_unparsable_at_never_wins(tmp_path):
    doc = make_doc(tmp_path / "plan.md", "content")
    _write_plan_approval(tmp_path, "a", doc, "2026-12-22T22:00:00-03:00", "T-001-1")
    _write_plan_approval(tmp_path, "b", doc, "not-a-date", "T-001-2")
    _write_plan_approval(tmp_path, "c", doc, None, "T-001-3")

    latest = latest_valid_approval(tmp_path, "plan", doc)

    assert latest is not None
    assert latest["notes"] == "T-001-1"


def test_rn505_latest_valid_approval_naive_at_read_as_utc(tmp_path):
    # A naive "at" is read as UTC: 02:00 (UTC) beats 22:00-03:00 (01:00Z),
    # and mixing naive and aware values does not raise.
    doc = make_doc(tmp_path / "plan.md", "content")
    _write_plan_approval(tmp_path, "a", doc, "2026-12-22T22:00:00-03:00", "T-001-1")
    _write_plan_approval(tmp_path, "b", doc, "2026-12-23T02:00:00", "T-001-2")
    _write_plan_approval(tmp_path, "c", doc, "2026-12-23T00:00:00Z", "T-001-3")

    latest = latest_valid_approval(tmp_path, "plan", doc)

    assert latest is not None
    assert latest["notes"] == "T-001-2"
