"""RN-812: the rules index of an adoption in place (`trama spec check|sync`)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.approvals import normalize_document
from trama.cli import main
from trama.spec_index import SpecIndexError, check_index, section_text, sync_index

AGENTS = """\
# AGENTS.md

## Layout

- `a.py` - module a

## Rules

- Never push to main.

```bash
# not a heading
```

### Detail

- Keep it short.

## Workflow

- One branch per task.
"""


def _sha(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _index(rows: list[tuple[str, str]]) -> str:
    lines = [
        "# Rules (index for Trama)",
        "",
        "| Source | What | sha256 |",
        "| --- | --- | --- |",
    ]
    lines += [f"| `{source}` | rules | `{digest}` |" for source, digest in rows]
    return "\n".join(lines) + "\n\nChanged a source? Run `trama spec sync`.\n"


def _project(tmp_path: Path, rows: list[tuple[str, str]]) -> Path:
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    (tmp_path / "AGENTS.md").write_text(AGENTS, encoding="utf-8")
    (tmp_path / "docs" / "spec" / "02-rules.md").write_text(
        _index(rows), encoding="utf-8"
    )
    return tmp_path


def _rules_hash() -> str:
    return _sha(normalize_document(section_text(AGENTS, "Rules")))


def test_rn812_section_runs_to_the_next_heading_of_the_same_level() -> None:
    text = section_text(AGENTS, "Rules")
    assert text.startswith("## Rules")
    assert "# not a heading" in text
    assert "### Detail" in text
    assert "Workflow" not in text


def test_rn812_whole_file_hashes_its_bytes_like_sha256sum(tmp_path: Path) -> None:
    root = _project(tmp_path, [("AGENTS.md", _sha(AGENTS))])
    [result] = check_index(root)
    assert result.problem is None
    assert not result.stale


def test_rn812_change_outside_the_section_keeps_the_index_valid(tmp_path: Path) -> None:
    root = _project(tmp_path, [("AGENTS.md#Rules", _rules_hash())])
    text = AGENTS.replace(
        "- `a.py` - module a", "- `a.py` - module a\n- `b.py` - module b"
    )
    (root / "AGENTS.md").write_text(text.replace("One branch", "Two branches"))
    [result] = check_index(root)
    assert not result.stale


def test_rn812_change_inside_the_section_makes_check_fail(tmp_path: Path) -> None:
    root = _project(tmp_path, [("AGENTS.md#Rules", _rules_hash())])
    (root / "AGENTS.md").write_text(AGENTS.replace("Keep it short", "Keep it long"))
    result = CliRunner().invoke(main, ["spec", "check", "--root", str(root)])
    assert result.exit_code == 1
    assert "AGENTS.md#Rules: changed" in result.output


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        ("MISSING.md", "does not exist"),
        ("AGENTS.md#Nope", "no heading 'Nope'"),
        ("../outside.md", "outside the repository"),
    ],
)
def test_rn812_bad_source_fails_check(tmp_path: Path, source: str, reason: str) -> None:
    root = _project(tmp_path / "p", [(source, "0" * 64)])
    [result] = check_index(root)
    assert result.problem is not None
    assert reason in result.problem


def test_rn812_heading_twice_is_ambiguous(tmp_path: Path) -> None:
    root = _project(tmp_path, [("AGENTS.md#Rules", "0" * 64)])
    (root / "AGENTS.md").write_text(AGENTS + "\n## Rules\n\n- again\n")
    [result] = check_index(root)
    assert result.problem is not None
    assert "2 times" in result.problem


def test_rn812_sync_writes_current_hashes_and_keeps_the_rest(tmp_path: Path) -> None:
    root = _project(
        tmp_path, [("AGENTS.md", "0" * 64), ("AGENTS.md#Rules", _rules_hash())]
    )
    before = (root / "docs" / "spec" / "02-rules.md").read_text()
    result = CliRunner().invoke(main, ["spec", "sync", "--root", str(root)])
    assert result.exit_code == 0, result.output
    assert "trama approve spec" in result.output
    after = (root / "docs" / "spec" / "02-rules.md").read_text()
    assert _sha(AGENTS) in after
    assert after.replace(_sha(AGENTS), "0" * 64) == before
    assert all(not r.stale for r in check_index(root))


def test_rn812_sync_writes_nothing_when_a_source_has_a_problem(tmp_path: Path) -> None:
    root = _project(tmp_path, [("AGENTS.md", "0" * 64), ("MISSING.md", "0" * 64)])
    before = (root / "docs" / "spec" / "02-rules.md").read_text()
    results = sync_index(root)
    assert any(r.problem for r in results)
    assert (root / "docs" / "spec" / "02-rules.md").read_text() == before


def test_rn812_index_without_rows_is_refused(tmp_path: Path) -> None:
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    (tmp_path / "docs" / "spec" / "02-rules.md").write_text("# Rules\n\nNo table.\n")
    with pytest.raises(SpecIndexError):
        check_index(tmp_path)
    result = CliRunner().invoke(main, ["spec", "check", "--root", str(tmp_path)])
    assert result.exit_code == 1
