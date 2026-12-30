"""CLI validate tests."""

from __future__ import annotations

import shlex
from pathlib import Path

import yaml
from click.testing import CliRunner
from trama.cli import main

PRECOMMIT = Path(__file__).resolve().parents[2] / "templates" / "pre-commit-config.yaml"
VALID_PLAN = (
    "---\nid: '001'\ntitle: plan\nspec_sha256: " + "a" * 64 + "\ntasks: []\n---\n"
)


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


def test_approve_output(tmp_path, monkeypatch):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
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


def test_rn202_validate_takes_several_files(tmp_path):
    paths = [tmp_path / "001-first.md", tmp_path / "002-second.md"]
    for path in paths:
        path.write_text(VALID_PLAN, encoding="utf-8")

    result = CliRunner().invoke(main, ["validate", "plan", *map(str, paths)])

    assert result.exit_code == 0, result.output
    for path in paths:
        assert f"✅ {path} is valid plan." in result.stdout


def test_rn202_validate_fails_if_any_file_is_invalid(tmp_path):
    invalid = tmp_path / "001-invalid.md"
    invalid.write_text("# Plan\n", encoding="utf-8")
    valid = tmp_path / "002-valid.md"
    valid.write_text(VALID_PLAN, encoding="utf-8")

    result = CliRunner().invoke(main, ["validate", "plan", str(invalid), str(valid)])

    assert result.exit_code == 1
    assert f"✅ {valid} is valid plan." in result.stdout
    assert f"❌ {invalid} invalid plan" in result.stderr


def test_rn708_scaffold_precommit_hook_refuses_an_invalid_contract(
    tmp_path, monkeypatch
):
    repos = yaml.safe_load(PRECOMMIT.read_text(encoding="utf-8"))["repos"]
    entries = {h["id"]: h["entry"] for r in repos for h in r["hooks"] if "entry" in h}
    monkeypatch.chdir(tmp_path)
    files = {
        "trama-validate-approval": (".trama/approvals/plan-001-x.json", "{}", 1),
        "trama-validate-board": (".trama/board.json", "[]", 1),
        "trama-validate-plan": ("docs/plans/001-first.md", VALID_PLAN, 0),
    }
    for hook_id, (rel, text, expected) in files.items():
        path = Path(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

        args = shlex.split(entries[hook_id])[1:]
        result = CliRunner().invoke(main, [*args, rel])

        assert result.exit_code == expected, result.output
