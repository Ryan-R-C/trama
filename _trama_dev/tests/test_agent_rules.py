"""Checks on the root agent instructions that every scaffold copies (T-02)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENTS_MD = ROOT / "AGENTS.md"
CLAUDE_MD = ROOT / "CLAUDE.md"

DEV_POINTER = (
    "If `_trama_dev/` exists, you are in the Trama development repository: "
    "read `_trama_dev/CLAUDE.md` first."
)
MAX_AGENTS_MD_LINES = 150


def test_agents_md_has_at_most_150_lines() -> None:
    lines = AGENTS_MD.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= MAX_AGENTS_MD_LINES


def test_claude_md_keeps_dev_pointer() -> None:
    assert DEV_POINTER in CLAUDE_MD.read_text(encoding="utf-8").splitlines()


def test_agents_md_keeps_dev_pointer() -> None:
    assert DEV_POINTER in AGENTS_MD.read_text(encoding="utf-8").splitlines()


def test_claude_md_imports_agents_md() -> None:
    assert "@AGENTS.md" in CLAUDE_MD.read_text(encoding="utf-8").splitlines()


def test_agents_md_never_section_mentions_approvals_and_env() -> None:
    text = AGENTS_MD.read_text(encoding="utf-8")
    never = text.split("## Never", 1)[1]
    assert ".trama/approvals/" in never
    assert "trama approve" in never
    assert ".env" in never
