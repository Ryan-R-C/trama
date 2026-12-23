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
    result = init_project(dest, briefing)

    assert result.board_path.exists()
    board = Board.model_validate_json(result.board_path.read_text())
    assert board.columns[0] == "Ideas"


def test_init_copies_briefing_unchanged(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")

    result = init_project(tmp_path / "out", briefing)

    assert result.briefing_path == tmp_path / "out" / "docs" / "spec" / "00-briefing.md"
    assert result.briefing_path.read_text(encoding="utf-8") == BRIEFING


def test_init_invents_no_spec_or_plan(tmp_path):
    """Objectives, rules and plan come from the interview, not from guessing."""
    briefing = tmp_path / "briefing.md"
    briefing.write_text("# App\n\nNo objectives or rules here.\n", encoding="utf-8")

    dest = tmp_path / "out"
    init_project(dest, briefing)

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

    init_project(dest, briefing)

    assert existing.read_text(encoding="utf-8") == "interview already started\n"


def test_init_cli_points_to_the_interview(tmp_path):
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")
    result = CliRunner().invoke(
        main, ["init", "--briefing", str(briefing), "--dest", str(tmp_path / "out")]
    )
    assert result.exit_code == 0, result.output
    assert "/trama-agent:interview" in result.output


def _written_files(root):
    return [p for p in root.rglob("*") if p.is_file()]


def _assert_no_app_code(dest):
    assert not (dest / "app").exists()
    assert not (dest / "pyproject.toml").exists()
    for path in _written_files(dest):
        assert path.suffix != ".py", path
        assert "fastapi" not in path.read_text(encoding="utf-8").lower(), path


def test_rn904_init_writes_no_app_code(tmp_path):
    """RN-103, RN-904: init never generates application code."""
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")
    dest = tmp_path / "out"

    init_project(dest, briefing)

    _assert_no_app_code(dest)


def test_rn904_init_cli_writes_no_app_code(tmp_path):
    """RN-103, RN-904: the CLI command writes no application code either."""
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")
    dest = tmp_path / "out"

    result = CliRunner().invoke(
        main, ["init", "--briefing", str(briefing), "--dest", str(dest)]
    )

    assert result.exit_code == 0, result.output
    _assert_no_app_code(dest)
    assert "skeleton" not in result.output.lower()
