"""RN-706: invalid input files fail closed with one line and exit code 1.

`trama plan new` and `trama board show|move|add` must not crash with a
Python traceback when the spec or board file is not valid JSON or does not
match its contract.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner, Result
from trama.cli import main

NOT_JSON = "{ this is not json"
# Valid JSON, but the Board contract requires at least one card.
BOARD_NO_CARDS = '{"version": 1, "cards": []}'
# Valid JSON, but the Spec contract requires briefing and objectives.
SPEC_MISSING_FIELDS = '{"version": 1}'


def _assert_fails_closed(result: Result, prefix: str, path: Path) -> None:
    assert result.exit_code == 1, result.output
    assert isinstance(result.exception, SystemExit)
    assert "Traceback" not in result.output
    assert prefix in result.stderr
    assert str(path) in result.stderr


@pytest.mark.parametrize("content", [NOT_JSON, SPEC_MISSING_FIELDS])
def test_rn706_plan_new_invalid_spec_exits_1_with_message(tmp_path, content):
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(content, encoding="utf-8")
    result = CliRunner().invoke(
        main,
        [
            "plan",
            "new",
            "--spec",
            str(spec_path),
            "--plans-dir",
            str(tmp_path / "plans"),
        ],
    )
    _assert_fails_closed(result, "❌ Invalid spec", spec_path)
    assert not (tmp_path / "plans").exists()


@pytest.mark.parametrize("content", [NOT_JSON, BOARD_NO_CARDS])
def test_rn706_board_show_invalid_board_exits_1_with_message(tmp_path, content):
    board_path = tmp_path / "board.json"
    board_path.write_text(content, encoding="utf-8")
    result = CliRunner().invoke(main, ["board", "show", "--path", str(board_path)])
    _assert_fails_closed(result, "❌ Invalid board", board_path)


@pytest.mark.parametrize("content", [NOT_JSON, BOARD_NO_CARDS])
def test_rn706_board_move_invalid_board_exits_1_with_message(tmp_path, content):
    board_path = tmp_path / "board.json"
    board_path.write_text(content, encoding="utf-8")
    result = CliRunner().invoke(
        main, ["board", "move", "T-000-1", "Spec", "--path", str(board_path)]
    )
    _assert_fails_closed(result, "❌ Invalid board", board_path)
    assert board_path.read_text(encoding="utf-8") == content


@pytest.mark.parametrize("content", [NOT_JSON, BOARD_NO_CARDS])
def test_rn706_board_add_invalid_board_exits_1_with_message(tmp_path, content):
    board_path = tmp_path / "board.json"
    board_path.write_text(content, encoding="utf-8")
    plan_path = tmp_path / "plan.md"
    plan_path.write_text("plan", encoding="utf-8")
    result = CliRunner().invoke(
        main,
        [
            "board",
            "add",
            "--title",
            "New card",
            "--plan",
            str(plan_path),
            "--path",
            str(board_path),
        ],
    )
    _assert_fails_closed(result, "❌ Invalid board", board_path)
    assert board_path.read_text(encoding="utf-8") == content
