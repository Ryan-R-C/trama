"""CLI validate tests."""

from __future__ import annotations

from click.testing import CliRunner
from trama.cli import main


def test_validate_plan(tmp_path):
    runner = CliRunner()
    plan_path = tmp_path / "plan.md"
    plan_path.write_text(
        "---\nid: '001'\ntitle: plan\nspec_sha256: " + "a" * 64 + "\ntasks: []\n---\n"
    )
    result = runner.invoke(main, ["validate", "plan", str(plan_path)])
    assert result.exit_code == 0
    assert "valid" in result.output


def test_validate_invalid_plan(tmp_path):
    runner = CliRunner()
    plan_path = tmp_path / "plan.md"
    plan_path.write_text(
        "---\nid: 001\ntitle: plan\nspec_sha256: short\ntasks: []\n---\n"
    )
    result = runner.invoke(main, ["validate", "plan", str(plan_path)])
    assert result.exit_code == 1


def test_approve_output(tmp_path):
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=str(tmp_path)):
        doc_path = tmp_path / "doc.md"
        doc_path.write_text("content")

        result = runner.invoke(
            main,
            [
                "approve",
                "plan",
                str(doc_path),
                "--by",
                "Dev <dev@email.com>",
            ],
        )
        assert result.exit_code == 0
        assert "approval recorded" in result.output


def test_verify_approvals_none(tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, ["verify-approvals", "--root", str(tmp_path)])
    assert result.exit_code == 0


def _validate(doc_type: str, path) -> tuple[int, str]:
    result = CliRunner().invoke(main, ["validate", doc_type, str(path)])
    return result.exit_code, result.output


def test_validate_refuses_a_json_list(tmp_path):
    path = tmp_path / "board.json"
    path.write_text("[]", encoding="utf-8")
    code, output = _validate("board", path)
    assert code == 1
    assert "must hold a mapping" in output
    assert "unexpected error" not in output


def test_validate_refuses_frontmatter_that_is_not_a_mapping(tmp_path):
    path = tmp_path / "plan.md"
    path.write_text("---\n- a\n- b\n---\n\n# Plan\n", encoding="utf-8")
    code, output = _validate("plan", path)
    assert code == 1
    assert "must hold a mapping" in output


def test_validate_markdown_without_frontmatter_names_it(tmp_path):
    path = tmp_path / "plan.md"
    path.write_text("# Plan\n\nNo frontmatter here.\n", encoding="utf-8")
    code, output = _validate("plan", path)
    assert code == 1
    assert "no YAML frontmatter" in output
    assert "Expecting value" not in output


def test_validate_reads_yaml(tmp_path):
    path = tmp_path / "spec.yaml"
    path.write_text(
        "briefing: Build a login\nobjectives:\n  - Users sign in\n", encoding="utf-8"
    )
    code, output = _validate("spec", path)
    assert code == 0, output
    assert "is valid spec" in output


def test_validate_reports_invalid_json(tmp_path):
    path = tmp_path / "spec.json"
    path.write_text("{not json", encoding="utf-8")
    code, output = _validate("spec", path)
    assert code == 1
    assert "not valid JSON" in output
