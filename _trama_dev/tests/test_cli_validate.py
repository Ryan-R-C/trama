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
