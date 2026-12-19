"""The plan commands read the Markdown plan that `trama plan` writes (T-06 format)."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import main
from trama.contracts.plan import Plan, Task
from trama.plans import write_plan_file


def make_plan() -> Plan:
    return Plan(
        id="001",
        title="plano",
        spec_sha256="a" * 64,
        rn=["RN-001"],
        tasks=[
            Task(
                id="T-001-1",
                title="criar modelo",
                layer="model",
                files=["app/models/user.py", "tests/models/test_user.py"],
                acceptance=["user is saved"],
                tests=["test_user"],
            )
        ],
    )


@pytest.fixture
def plan_md(tmp_path: Path) -> Path:
    return write_plan_file(make_plan(), tmp_path / "docs" / "plans")


def run(args: list[str], cwd: Path):
    return CliRunner().invoke(main, args, catch_exceptions=False, env={"PWD": str(cwd)})


def test_task_show_reads_markdown_plan(plan_md, tmp_path):
    result = run(
        [
            "task",
            "show",
            "T-001-1",
            "--plan",
            str(plan_md),
            "--board",
            str(tmp_path / "none.json"),
        ],
        tmp_path,
    )
    assert result.exit_code == 0, result.output
    assert "[T-001-1] criar modelo" in result.output


def test_task_list_reads_markdown_plan(plan_md, tmp_path):
    result = run(
        [
            "task",
            "list",
            "--plan",
            str(plan_md),
            "--board",
            str(tmp_path / "none.json"),
        ],
        tmp_path,
    )
    assert result.exit_code == 0, result.output
    assert "[T-001-1] criar modelo" in result.output


def test_implement_status_reads_markdown_plan(plan_md, tmp_path):
    result = run(
        [
            "implement",
            "status",
            "--plan",
            str(plan_md),
            "--project-root",
            str(tmp_path),
        ],
        tmp_path,
    )
    assert result.exit_code == 0, result.output
    assert "plano" in result.output
    assert "[T-001-1]" in result.output


def test_implement_task_reads_markdown_plan(plan_md, tmp_path):
    result = run(
        [
            "implement",
            "task",
            "T-001-1",
            "--plan",
            str(plan_md),
            "--project-root",
            str(tmp_path),
        ],
        tmp_path,
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "app" / "models" / "user.py").exists()


def test_json_plan_still_works(tmp_path):
    plan_json = tmp_path / "plan.json"
    plan_json.write_text(make_plan().model_dump_json(), encoding="utf-8")
    result = run(
        [
            "task",
            "list",
            "--plan",
            str(plan_json),
            "--board",
            str(tmp_path / "none.json"),
        ],
        tmp_path,
    )
    assert result.exit_code == 0, result.output
    assert "[T-001-1]" in result.output


def test_invalid_plan_exits_1_without_traceback(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("---\ntitle: sem tarefas\n---\n\ncorpo\n", encoding="utf-8")
    result = CliRunner().invoke(main, ["task", "list", "--plan", str(bad)])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "Invalid plan" in result.output


def test_broken_yaml_exits_1_without_traceback(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("---\ntasks: [unclosed\n---\n", encoding="utf-8")
    result = CliRunner().invoke(main, ["task", "list", "--plan", str(bad)])
    assert result.exit_code == 1
    assert "Invalid plan" in result.output
