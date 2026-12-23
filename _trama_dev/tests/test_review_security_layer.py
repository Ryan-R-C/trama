"""T-53: the security review is a required layer of the code review (RN-606, RN-607)."""

from __future__ import annotations

import re
from pathlib import Path

from trama.revisar import security_layer

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "review" / "SKILL.md"
CHECKLIST = ROOT / "skills" / "review" / "checklist.md"
AGENT = ROOT / "agents" / "security-reviewer.md"


def _numbered_items(text: str) -> list[int]:
    return [int(n) for n in re.findall(r"^(\d+)\. ", text, re.MULTILINE)]


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    nxt = text.find("\n## ", start + len(heading))
    return text[start : nxt if nxt != -1 else len(text)]


def test_rn607_checklist_lists_the_ten_security_items() -> None:
    security = _section(CHECKLIST.read_text(encoding="utf-8"), "## Security")
    assert _numbered_items(security) == list(range(1, 11))


def test_rn607_security_reviewer_checks_the_ten_items() -> None:
    what = _section(AGENT.read_text(encoding="utf-8"), "## What to check")
    assert _numbered_items(what) == list(range(1, 11))


def test_rn606_security_reviewer_never_edits() -> None:
    front = AGENT.read_text(encoding="utf-8").split("---")[1]
    assert re.search(r"^disallowedTools:.*\bEdit\b.*\bWrite\b", front, re.MULTILINE)


def test_rn606_review_skill_stops_when_security_reviewer_cannot_run() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    assert "cannot run" in skill
    assert "Do not write an approved report from the architecture review alone" in skill


def test_rn606_skill_example_report_has_the_security_layer() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    example = skill.split("```markdown", 1)[1].split("```", 1)[0]
    example = "\n".join(line.removeprefix("   ") for line in example.splitlines())
    # The example blocks on item 3 on purpose; with it fixed, the layer is complete.
    ok, reason = security_layer(example)
    assert not ok and "item 3" in reason
    fixed = example.replace("| fail | BLOCKER row above |", "| pass | |")
    ok, reason = security_layer(fixed)
    assert ok, reason
