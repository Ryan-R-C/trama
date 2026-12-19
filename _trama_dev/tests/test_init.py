"""T-21: init tests."""

from __future__ import annotations

from click.testing import CliRunner
from trama.cli import main
from trama.contracts.board import Board
from trama.init_project import init_project

BRIEFING = "# My App\n\nA test briefing.\n\n## Objectives\n- Build an app\n"


def test_init_project_creates_structure(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")

    dest = tmp_path / "out"
    result = init_project(dest, briefing, "MyApp")

    assert result.board_path.exists()
    board = Board.model_validate_json(result.board_path.read_text())
    assert board.columns[0] == "Ideas"
    assert "app/main.py" in result.files
    assert (dest / "app" / "main.py").exists()


def test_init_copies_briefing_unchanged(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")

    result = init_project(tmp_path / "out", briefing, "MyApp")

    assert result.briefing_path == tmp_path / "out" / "docs" / "spec" / "00-briefing.md"
    assert result.briefing_path.read_text(encoding="utf-8") == BRIEFING


def test_init_invents_no_spec_or_plan(tmp_path):
    """Objectives, rules and plan come from the interview, not from guessing."""
    briefing = tmp_path / "briefing.md"
    briefing.write_text("# App\n\nNo objectives or rules here.\n", encoding="utf-8")

    dest = tmp_path / "out"
    init_project(dest, briefing, "MyApp")

    assert not (dest / "docs" / "spec" / "01-objectives.md").exists()
    assert not (dest / "docs" / "spec" / "02-rules.md").exists()
    assert not (dest / "docs" / "plans").exists()
    written = "".join(
        p.read_text(encoding="utf-8") for p in dest.rglob("*") if p.is_file()
    )
    assert "must work correctly" not in written


def test_init_keeps_existing_briefing(tmp_path):
    dest = tmp_path / "out"
    existing = dest / "docs" / "spec" / "00-briefing.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("interview already started\n", encoding="utf-8")
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")

    init_project(dest, briefing, "MyApp")

    assert existing.read_text(encoding="utf-8") == "interview already started\n"


def test_init_cli_points_to_the_interview(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")
    result = CliRunner().invoke(
        main, ["init", "--briefing", str(briefing), "--dest", str(tmp_path / "out")]
    )
    assert result.exit_code == 0, result.output
    assert "/trama-entrevista" in result.output
