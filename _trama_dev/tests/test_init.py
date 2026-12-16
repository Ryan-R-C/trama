"""T-21: init tests."""

from __future__ import annotations

from trama.contracts.board import Board
from trama.init_project import init_project


def test_init_project_creates_structure(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(
        "# My App\n\nA test briefing.\n\n## Objectives\n- Build an app\n",
        encoding="utf-8",
    )

    dest = tmp_path / "out"
    result = init_project(dest, briefing, "MyApp")

    assert result.spec.briefing
    assert result.plan_path.exists()
    assert result.board_path.exists()

    board = Board.model_validate_json(result.board_path.read_text())
    assert len(board.columns) >= 1
    assert board.columns[0] == "Ideas"


def test_init_project_result_fields(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text("# App\n\nObjectives:\n- x\n", encoding="utf-8")

    dest = tmp_path / "out"
    result = init_project(dest, briefing, "MyApp")

    assert result.spec.objectives
    assert isinstance(result.files, tuple)
