"""T-22: task status read by the trama-implementar skill."""

from __future__ import annotations

from pathlib import Path

from trama.contracts.plan import Plan, Task
from trama.implementar import show_task_status


def make_plan(tmp_path: Path) -> Plan:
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
        risks=[],
    )


def test_show_task_status_found(tmp_path):
    plan = make_plan(tmp_path)
    status = show_task_status("T-001-1", plan)
    assert status["found"] is True
    assert status["id"] == "T-001-1"
    assert status["title"] == "criar modelo"
    assert status["layer"] == "model"
    assert "app/models/user.py" in status["files"]
    assert status["acceptance"] == ["user is saved"]
    assert status["tests"] == ["test_user"]


def test_show_task_status_not_found(tmp_path):
    plan = make_plan(tmp_path)
    status = show_task_status("T-999-9", plan)
    assert status["found"] is False
    assert "not found" in status["error"]


def test_cli_no_longer_scaffolds_placeholder_code():
    from click.testing import CliRunner
    from trama.cli import main

    result = CliRunner().invoke(main, ["implement", "task", "T-001-1", "--plan", "x"])
    assert result.exit_code != 0
    assert "No such command" in result.output
