"""RN-504: ``trama approve`` writes a new file and never overwrites an old one."""

from __future__ import annotations

import json
from pathlib import Path

from trama.approvals import compute_document_hash, record_approval


def _approve(root: Path, at: str) -> Path:
    return record_approval(
        root=root,
        type="spec",
        document="spec.md",
        approved_by="Owner <owner@example.com>",
        origin="local",
        at=at,
    )


def test_rn504_second_approval_same_day_keeps_the_first_file(tmp_path):
    doc = tmp_path / "spec.md"
    doc.write_text("first version\n", encoding="utf-8")
    first = _approve(tmp_path, "2026-12-23T09:00:00-03:00")
    first_text = first.read_text(encoding="utf-8")

    doc.write_text("second version\n", encoding="utf-8")
    second = _approve(tmp_path, "2026-12-23T15:00:00-03:00")

    assert second != first
    assert first.read_text(encoding="utf-8") == first_text
    assert json.loads(second.read_text(encoding="utf-8"))["sha256"] == (
        compute_document_hash(doc)
    )
    assert len(list((tmp_path / ".trama" / "approvals").glob("*.json"))) == 2


def test_rn504_every_same_day_approval_gets_its_own_file(tmp_path):
    (tmp_path / "spec.md").write_text("text\n", encoding="utf-8")
    paths = [_approve(tmp_path, f"2026-12-23T1{hour}:00:00-03:00") for hour in range(4)]

    assert len(set(paths)) == 4
    assert all(path.exists() for path in paths)
    assert paths[0].name == "spec-spec-2026-12-23.json"
