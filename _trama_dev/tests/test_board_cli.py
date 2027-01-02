"""T-13: `trama board` from the command line (RN-603, spec section 2.3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import main

COLUMNS = ["Ideas", "Spec", "Plan", "Approved", "In Progress", "Review", "Done"]


def board(tmp_path: Path, *args: str):
    path = tmp_path / ".trama" / "board.json"
    return CliRunner().invoke(main, ["board", *args, "--path", str(path)])


@pytest.fixture
def card(tmp_path: Path) -> str:
    plan = tmp_path / "docs" / "plans" / "003-login.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("---\n---\n", encoding="utf-8")
    assert board(tmp_path, "init").exit_code == 0
    result = board(tmp_path, "add", "--title", "Login", "--plan", str(plan))
    assert result.exit_code == 0, result.output
    assert "T-003-1 (Ideas)" in result.output
    return "T-003-1"


def move_to(tmp_path: Path, card_id: str, column: str) -> None:
    """Walk the card forward, one column at a time, up to ``column``."""
    for target in COLUMNS[1 : COLUMNS.index(column) + 1]:
        result = board(tmp_path, "move", card_id, target)
        assert result.exit_code == 0, result.output


def test_rn603_board_add_and_show(tmp_path, card):
    result = board(tmp_path, "show")
    assert result.exit_code == 0, result.output
    assert "Ideas (2)" in result.output
    assert f"[{card}] Login" in result.output


def test_rn603_move_forward_one_column(tmp_path, card):
    result = board(tmp_path, "move", card, "Spec")
    assert result.exit_code == 0, result.output
    assert f"{card} → Spec" in result.output


def test_rn603_skip_is_refused_naming_the_requirement(tmp_path, card):
    result = board(tmp_path, "move", card, "Plan")
    assert result.exit_code == 1
    assert "docs/spec/00-briefing.md" in result.output


def test_rn603_review_goes_back_to_in_progress(tmp_path, card):
    """Section 2.3: Review → In Progress after a BLOCKER finding or a change request."""
    move_to(tmp_path, card, "Review")
    result = board(tmp_path, "move", card, "In Progress")
    assert result.exit_code == 0, result.output
    assert f"{card} → In Progress" in result.output
    # ...and it can go back to review once fixed.
    assert board(tmp_path, "move", card, "Review").exit_code == 0


@pytest.mark.parametrize(
    ("start", "target"),
    [
        ("Spec", "Ideas"),
        ("Plan", "Spec"),
        ("Approved", "Plan"),
        ("In Progress", "Approved"),
        ("Review", "Approved"),
        ("Done", "Review"),
        ("Done", "In Progress"),
    ],
)
def test_rn603_no_other_backward_move(tmp_path, card, start, target):
    move_to(tmp_path, card, start)
    result = board(tmp_path, "move", card, target)
    assert result.exit_code == 1
    assert "rejected" in result.output


def test_rn603_done_is_final(tmp_path, card):
    move_to(tmp_path, card, "Done")
    result = board(tmp_path, "move", card, "Done")
    assert result.exit_code == 1
    assert "Done is the last column" in result.output


def test_rn603_unknown_card_and_column(tmp_path, card):
    result = board(tmp_path, "move", "T-999-1", "Spec")
    assert result.exit_code == 1
    assert "not found" in result.output
    result = board(tmp_path, "move", card, "Nope")
    assert result.exit_code == 1
    assert "does not exist" in result.output
